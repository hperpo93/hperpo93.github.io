---
title: "Rebuild Your Monitoring From Git"
date: 2026-12-17 15:55:00 +0800
description: "Your monitoring probably runs on the cluster it watches. When that cluster has a bad day, here's how to bring it back from files, and what you'll lose no matter what."
status: "Written, not rehearsed"
---

*The monitoring usually lives on the thing it monitors. Plan for that.*

The monitoring in [When a Monitoring Alert Fires]({{ "/skills/when-a-monitoring-alert-fires/" | relative_url }}) runs in one container: Prometheus, Alertmanager, Grafana and a couple of exporters under Docker Compose. That container lives on the Proxmox cluster it watches, and that cluster had no backup jobs. So if the node under it died, the monitoring died with it, at exactly the moment you'd want it most.

This skill is the way back. To be honest about it: **it has never been rehearsed end to end.** Every step was run when the stack was first built, but never all together as a recovery. That's written at the top of the private version too, because a rebuild plan you've never tried is a hope with headings.

## The idea: everything that matters is in Git

The whole stack (Compose file, Prometheus config, alert rules, probe targets, dashboards) lives in the same Git repository as my notes. The server just runs a copy. Rebuilding means making a new container and putting the copy back.

What isn't in Git is the secrets. They're in a password manager, and the files only name them.

## What comes back, and what doesn't

Know this before you need it, so nobody's surprised afterwards.

| | After a rebuild |
|---|---|
| Configuration, alert rules, targets, dashboards | **Back**, from Git |
| Passwords and API tokens | **Back**, from the password manager |
| The Proxmox API user the exporter uses | **Still there.** It lives in the cluster's own configuration, not in the container |
| Prometheus history | **Lost.** Dashboards start empty and fill up again |
| Grafana's own database: users, anything edited in the web UI | **Lost.** Anything only changed in the UI was never in Git |
| Alertmanager silences | **Lost** |
| Exporters on the other servers | **Untouched.** They're separate. At most, they need to be told the monitor's new address |

The Grafana row is the lesson: **if you edit a dashboard in the web UI and don't export it to Git, it's gone the day you rebuild.**

## Before you start

- **Check the cluster first.** Is it quorate? Which node will the new container go on? Never guess a container ID: ask the cluster for the next free one (`pvesh get /cluster/nextid`).
- **Check every secret the stack needs is in your password manager.** Names only. Don't print the values to check them.
- **Write down what changes if the container lands on a different node.** Mine had three:
  - The monitor's outgoing public address is the node's, and some servers only allow that address to read their metrics.
  - The Proxmox exporter read the whole cluster through one node. If that's the node that died, point it at a survivor.
  - The container gets a new address from DHCP, and anything that names the old one needs updating.

## The steps

**1. Create the container.** Unprivileged, with nesting turned on so Docker runs inside it. If your private network is a VXLAN overlay, set the MTU (I needed `mtu=1450`).

```bash
pct create <NEW_ID> local:vztmpl/<UBUNTU_TEMPLATE> \
  --hostname monitoring --unprivileged 1 --features nesting=1 \
  --cores 2 --memory 2048 --swap 512 --rootfs local:20 \
  --net0 name=eth0,bridge=<BRIDGE>,ip=dhcp,mtu=1450 --onboot 1 --start 1
```

**2. Install Docker** inside it. Containers run fine in an unprivileged LXC container with nesting.

**3. Get a new Proxmox API token, if the old one is lost.** The token's secret is shown **once**. Pipe it straight into your password manager, never onto the screen and never into a log.

**4. Put the stack back from Git**, then write the `.env` file (mode 600) from the password manager, with the values travelling on a pipe, never on a command line.

**5. Validate before you start anything:**

```bash
docker compose config -q
docker run --rm --entrypoint promtool -v /opt/monitoring/prometheus:/etc/prometheus:ro \
  prom/prometheus:<VERSION> check config /etc/prometheus/prometheus.yml
docker run --rm --entrypoint /bin/blackbox_exporter -v /opt/monitoring/blackbox:/etc/blackbox:ro \
  prom/blackbox-exporter:<VERSION> --config.file=/etc/blackbox/blackbox.yml --config.check
docker compose up -d && docker compose ps
```

Running the checkers through the same images you deploy means you check with exactly the version that will run.

**6. Monitor the monitor.** Install node_exporter on the new container, and bind it to the container's own address. Write that setting **before** installing the package, so it never listens on every address, not even for a second.

**7. Re-create the Grafana users** that lived only in its database. Reuse the passwords from the password manager rather than making new ones, so nobody has to be told.

**8. Update your notes**: the new container ID and address, and a line saying when and why it was rebuilt.

## Check it worked

```bash
curl -s localhost:9090/api/v1/targets | grep -c '"health":"down"'     # expect 0
curl -s localhost:9090/api/v1/alerts                                  # only alerts that are really true
```

Compare the number of targets and rules with the last numbers you wrote down. If you never wrote them down, write them down now, for next time.

Give it time. Checks that run every 15 minutes will be the last to show up, and that's not a failure.

## If the old one comes back

Stop one of the two. Two monitors scrape the same targets, send every alert twice, and can fight over whatever allow-lists only accept one address.

## Gotchas

- **The real fix is a backup.** A scheduled `vzdump` of the monitoring container to storage on *another* node, or to a Proxmox Backup Server. I've written that down as recommended and not yet done, which is exactly the kind of sentence this page exists to make uncomfortable.
- **Secret files and container users.** The Prometheus container runs as uid 65534. Password files it reads need to be owned by that uid with mode 0400.
- **A read-only mount inside another read-only mount fails.** Mount secrets somewhere of their own (I used `/etc/prom-secrets`), not under `/etc/prometheus`.
- **Pin your image versions.** A rebuild pulls everything again. You want the versions you tested, not whatever is newest that day.
- **The clock matters.** A container inherits the node's time. A wrong clock breaks TLS checks, logins and alert timing.
