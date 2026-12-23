---
title: "Test GlusterFS Replica 3 on Throwaway Proxmox VMs"
date: 2026-12-23 00:05:00 +0800
description: "Three cloud-init VMs, one replicated volume, and five failure tests: one node down, two down, reboots. What actually happened, and the gotchas that bit along the way."
status: "Tested in a lab"
---

*Before you trust shared storage, break it on purpose.*

I wanted shared storage for containers that move between nodes, and GlusterFS was on the list. Before putting it near anything real, I built three throwaway VMs and tried to break it. This skill is that test, written down while it ran. Tested in December 2026 with GlusterFS 11.1 from the Ubuntu 24.04 packages, on Proxmox VE.

**This one creates and destroys VMs.** Everything happens inside three new VMs, and the rollback deletes them. Nothing else is touched, but read the rollback first anyway.

**Not for databases.** Don't put PostgreSQL, Redis or SQL Server data files on Gluster. This is for app files, uploads and config.

## What you need

| Placeholder | What |
| --- | --- |
| `<PVE_NODE>` | The Proxmox node that will host all three VMs. Pick one with free disk |
| `<TEMPLATE_ID>` | An Ubuntu 24.04 cloud-init template **on that node** |
| `<ID1>` `<ID2>` `<ID3>` | Three free VM ids |
| `<IP1>` `<IP2>` `<IP3>` | Three free static addresses. Not DHCP: peers must keep their address |
| `<GATEWAY>` `<DNS1>` `<DNS2>` `<SEARCH_DOMAIN>` | Your private network settings |
| `<STORAGE>` | VM disk storage on `<PVE_NODE>` |

Don't guess an id or an address. Check that it's free.

## Rollback (read this first)

This deletes the three VMs and their disks, and nothing else. It can't be undone, which is the point:

```bash
for ID in <ID1> <ID2> <ID3>; do qm stop $ID; qm destroy $ID --purge; done
rm -f /root/gluster-test /root/gluster-test.pub      # the throwaway SSH key
```

## Before you start

```bash
pvecm status | grep -E 'Quorate|Nodes'               # the cluster is quorate
pvesm status                                         # room for 3 x (40G root + 20G brick)
free -g                                              # 3 x 2 GB RAM
for ip in <IP1> <IP2> <IP3>; do ping -c1 -W1 $ip >/dev/null && echo "$ip IN USE" || echo "$ip free"; done
```

## 1. Create the VMs (on the Proxmox node)

```bash
ssh-keygen -q -t ed25519 -N '' -f /root/gluster-test -C gluster-test     # throwaway key, stays on the node
n=1
for ID in <ID1> <ID2> <ID3>; do
  case $n in 1) IP=<IP1>;; 2) IP=<IP2>;; 3) IP=<IP3>;; esac
  qm clone <TEMPLATE_ID> $ID --name gluster-test-$n --full 1 --storage <STORAGE>
  qm set $ID --cores 2 --memory 2048 --agent enabled=1 \
    --ipconfig0 ip=$IP/24,gw=<GATEWAY> --nameserver "<DNS1> <DNS2>" --searchdomain <SEARCH_DOMAIN> \
    --ciuser ubuntu --sshkeys /root/gluster-test.pub --tags gluster-test,throwaway --onboot 0
  qm set $ID --scsi1 <STORAGE>:20,discard=on,iothread=1                   # the brick disk
  qm start $ID
  n=$((n+1))
done
```

**Check:** `ssh -i /root/gluster-test ubuntu@<IP1> 'hostname; lsblk -dno NAME,SIZE'` shows `sdb 20G` on each.

## 2. On all three: names, packages, brick

```bash
sudo -i
cloud-init status --wait                    # first boot runs apt; without this, apt fails on the lock

# cloud-init rewrites /etc/hosts at every boot, so put the peers in both files
for f in /etc/cloud/templates/hosts.debian.tmpl /etc/hosts; do
  grep -q 'gluster-test-1$' $f || printf '<IP1> gluster-test-1\n<IP2> gluster-test-2\n<IP3> gluster-test-3\n' >> $f
done

export DEBIAN_FRONTEND=noninteractive
apt-get -o Acquire::ForceIPv4=true -o DPkg::Lock::Timeout=300 update
apt-get -o Acquire::ForceIPv4=true -o DPkg::Lock::Timeout=300 install -y glusterfs-server xfsprogs qemu-guest-agent
systemctl enable --now glusterd
systemctl start qemu-guest-agent

mkfs.xfs -i size=512 -L brick1 /dev/sdb     # check lsblk first: this must be the empty 20G disk
mkdir -p /data/glusterfs/brick1
echo 'LABEL=brick1 /data/glusterfs/brick1 xfs defaults,noatime 0 2' >> /etc/fstab
systemctl daemon-reload && mount -a
mkdir -p /data/glusterfs/brick1/gv0         # a sub-directory: if the disk isn't mounted, this fails loudly instead of filling /
sync                                        # see "A hard stop loses config" below
```

**Check:** `gluster --version` is the same on all three, and `getent hosts gluster-test-2` resolves on every node.

## 3. On the first node: peers and volume

```bash
gluster peer probe gluster-test-2
gluster peer probe gluster-test-3
# then on gluster-test-2, so node 1 is known by name and not only by address:
#   gluster peer probe gluster-test-1
gluster peer status                         # 2 peers, "Peer in Cluster (Connected)"

gluster volume create gv0 replica 3 \
  gluster-test-1:/data/glusterfs/brick1/gv0 \
  gluster-test-2:/data/glusterfs/brick1/gv0 \
  gluster-test-3:/data/glusterfs/brick1/gv0
gluster volume start gv0
gluster volume info gv0                     # Type: Replicate, 1 x 3 = 3
gluster volume status gv0 detail | grep -E '^Brick |^Online'    # Online: Y, three times
gluster volume get gv0 cluster.quorum-type  # auto: writes need 2 of 3 bricks
```

## 4. On all three: mount it as an automount

```bash
mkdir -p /mnt/gv0
echo 'gluster-test-1:/gv0 /mnt/gv0 glusterfs defaults,_netdev,noauto,x-systemd.automount,x-systemd.mount-timeout=30,x-systemd.requires=glusterd.service,x-systemd.after=glusterd.service,backup-volfile-servers=gluster-test-2:gluster-test-3 0 0' >> /etc/fstab
sync
systemctl daemon-reload && systemctl restart mnt-gv0.automount
ls /mnt/gv0 && findmnt /mnt/gv0             # autofs first, then fuse.glusterfs after the first access
```

Why an automount: a plain `_netdev` mount failed **once** at boot when two nodes started together and fewer than two bricks were up yet. systemd never tried again. The log said `Transport endpoint is not connected` and `mnt-gv0.mount: Failed`. An automount mounts on first access instead, and tries again on the next one.

`x-systemd.requires=glusterd.service` only makes sense when the clients are also the servers, as here. Drop it on a client that isn't a Gluster node.

## The tests, and what actually happened

The `qm` lines run on the Proxmox node, the rest inside the VMs.

| Test | Do | What I saw |
| --- | --- | --- |
| Replication | `echo hello > /mnt/gv0/t1` on node 1, then `cat` it on nodes 2 and 3, and on each brick | The same content in the mount and on every brick |
| One node down | `qm stop <ID2>`, write 20 files on node 1, `gluster volume heal gv0 info`, then `qm start <ID2>` | Writes kept working. Heal info listed the pending files on bricks 1 and 3. Pending reached 0 about 30 seconds after node 2 came back |
| Two nodes down | `qm stop <ID2>; qm stop <ID3>`, then write and read on node 1 | The mount answered `Transport endpoint is not connected`, and the write was **not** stored. That's quorum protecting against split-brain. After both started, heal was 0 and `heal gv0 info split-brain` showed 0 |
| A clean reboot | `qm reboot <ID3>` | `/mnt/gv0` served data again about 30 seconds later, without anyone touching it |
| Two reboots at once | `qm reboot <ID2> & qm reboot <ID3> & wait` | Both mounts served data about 20 seconds later. All three bricks online, heal 0 |

The two-nodes-down result is the one to understand. A replica 3 volume with one node left refuses writes on purpose. If that's not what your app expects, find out now, not during an outage.

## Gotchas

- **A hard stop loses config.** The Ubuntu cloud image mounts `/` with `commit=30`, and `qm stop` is a power cut. An fstab line and a directory written less than 30 seconds earlier were gone after the restart. Run `sync` after changing config, and use `qm shutdown` or `qm reboot` unless you're testing a crash. The Gluster data on the XFS brick was fine: self-heal covered it.
- **cloud-init holds apt on first boot.** Run `cloud-init status --wait` first, or give apt a lock timeout.
- **cloud-init rewrites /etc/hosts.** Edit its template too, as in step 2. Each node resolves its own name to `127.0.1.1`, and Gluster accepts that for its own bricks.
- **Server quorum is off by default.** What blocked writes in the two-nodes-down test was client quorum (`auto`). For anything real, also look at `gluster volume set gv0 cluster.server-quorum-type server`.
- **Firewall ports**, if the guests have one: TCP 24007-24008 and 49152-60999 between the nodes.
- **apt may prefer IPv6.** The mirrors resolved to IPv6 addresses, and the private network had no IPv6 route, so apt stalled. `Acquire::ForceIPv4=true` fixed it.

## Before anything like this goes near production

- **Write down the decision**, and what you compared it with. Upstream activity has slowed since Red Hat ended its Gluster product, so check where the project stands when you decide.
- **Give bricks their own disks**, sized for the smallest node. With replica 3, the usable space is one brick.
- **Monitor it:** the pending heal count, whether each brick is online, and brick disk usage.
- **Back it up.** Replication isn't a backup. Delete a file on one node and it's gone on all three.
