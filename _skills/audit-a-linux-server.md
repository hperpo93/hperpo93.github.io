---
title: "Audit a Linux Server, Read-Only"
date: 2026-12-17 16:00:00 +0800
description: "A read-only checklist for finding out the state of one Linux server: resources, services, patching, exposure, access, containers and backups. Every finding comes with its command."
status: "Used on real servers"
---

*Find out what's wrong with a server without touching it.*

This is one of the skills pol has collected over time. In pol, a skill is a procedure that works on any server, with no client details in it. This one wasn't planned. After the first dozen or so audits, the same checks kept coming up, so they were written down. It has been used in about twenty audits since, and improved after several of them.

My AI agent follows it whenever it audits a server, and I follow it when I do it by hand.

**Use it** before taking over a server, after an incident, on a schedule, or when something just feels off.

**Don't use it** to fix anything. It finds problems. Fixing is separate work, done after a person has read the findings.

Commands are for Debian and Ubuntu. On other distributions, use the read-only equivalents and say so in the report.

## Before you start

**Use an account that can only read.** If you're about to hand this to an AI agent, that matters more than anything else on this page. [A prompt is not a permission boundary]({% post_url 2026-12-17-a-prompt-is-not-a-permission-boundary %}): the login is.

In the commands below, `ssh <HOST>` is short for however you log in with that account, for example `ssh -i ~/.ssh/auditor auditor@192.0.2.10`.

**Write down the time, in UTC.** Everything below is a snapshot.

**Check your access first:**

```bash
ssh <HOST> 'hostname; whoami; date -u; sudo -n true && echo sudo-ok'
```

`sudo -n` fails straight away if a password would be needed, instead of hanging. If it fails, carry on without it, and put every step that needs root under **Could not check**. Don't look for another way in.

## The steps

One `ssh` per check, run in order. The first four find most problems.

### 1. Identity, uptime, kernel

```bash
ssh <HOST> 'hostname; head -4 /etc/os-release; uname -r; uptime; date -u'
```

Make sure it's the server you think it is. It's a boring check until the day it isn't.

### 2. Resources

```bash
ssh <HOST> 'nproc; cat /proc/loadavg; free -m; cat /proc/swaps; timeout 20 df -hT -x tmpfs -x devtmpfs; df -i | head -10'
ssh <HOST> 'ps aux --sort=-%mem | head -8'
```

`timeout` is there because `df` hangs forever on a dead network mount, and so would your audit. Check inodes too. A disk can be "full" with plenty of space left.

### 3. Services and recent failures

```bash
ssh <HOST> 'systemctl --failed --no-pager; systemctl list-units --type=service --state=running --no-pager | head -40'
ssh <HOST> 'sudo -n journalctl -p err -b --no-pager | tail -40'
ssh <HOST> 'sudo -n journalctl -k --since "30 days ago" --no-pager | grep -i -E "out of memory|oom-kill" | tail -5'
```

### 4. Patching and reboot

```bash
ssh <HOST> 'ls /var/run/reboot-required; apt list --upgradable 2>/dev/null | tail -n +2 | wc -l'
ssh <HOST> 'apt list --upgradable 2>/dev/null | grep -i security | head -10; uname -r; dpkg -l | grep -E "^ii +linux-image" | tail -3'
```

"No such file" for `reboot-required` is the good answer. If the running kernel is older than the newest one installed, the server is waiting for a reboot that nobody has scheduled.

### 5. Network exposure

```bash
ssh <HOST> 'sudo -n ss -tlnp; sudo -n ss -ulnp'
ssh <HOST> 'sudo -n ufw status verbose; sudo -n iptables -L -n | head -40'
```

Look for anything listening on `0.0.0.0` or `[::]` that shouldn't be: databases, admin pages, the Docker API.

The server's own firewall is only half the picture. Cloud security groups and network firewalls are outside it. Say so in the report and ask for them, rather than assuming.

### 6. SSH and accounts

```bash
ssh <HOST> 'sudo -n sshd -T | grep -E "^(permitrootlogin|passwordauthentication|pubkeyauthentication|allowusers) "'
ssh <HOST> 'getent passwd | cut -d: -f1,3,7 | grep -v -E "nologin|false"; getent group sudo'
ssh <HOST> 'last -n 15; sudo -n lastb -n 10; sudo -n journalctl -u ssh --since "24 hours ago" --no-pager | grep -c "Failed password"'
```

`sshd -T` prints the settings SSH is *actually using*, after every included file has had its say. Reading `sshd_config` alone can miss an override in `sshd_config.d/`.

`permitrootlogin without-password` is the same as `prohibit-password`: root can log in, but only with a key. That's the Debian default. It's worth a mention, but it's not the same finding as `yes`.

The unit is `ssh` on Debian and Ubuntu, and `sshd` elsewhere.

### 7. Time and certificates

```bash
ssh <HOST> 'timedatectl status; chronyc tracking 2>/dev/null'
echo | openssl s_client -connect <DOMAIN>:443 -servername <DOMAIN> 2>/dev/null | openssl x509 -noout -subject -dates
```

If chrony isn't installed, the `System clock synchronized: yes` line from `timedatectl` is enough.

Run the certificate check from your own machine, against the public name. That's the certificate your users actually see.

### 8. Containers, if Docker runs here

```bash
ssh <HOST> "sudo -n docker ps -a --format '{{ "{{" }}.Names}}  {{ "{{" }}.Status}}'; sudo -n docker ps --filter health=unhealthy; sudo -n docker stats --no-stream"
```

Don't put the audit account in the `docker` group to make this work. [The docker group is root]({{ "/notes/the-docker-group-is-root/" | relative_url }}). A sudo rule for these exact commands is safer.

### 9. Storage and hardware

```bash
ssh <HOST> 'lsblk; sudo -n smartctl -H /dev/<DISK>; sudo -n dmesg --level=err,warn | tail -30'
ssh <HOST> 'sudo -n journalctl --disk-usage; sudo -n du -sh /var/log'
```

### 10. Scheduled work and backups

```bash
ssh <HOST> 'ls -la /etc/cron.d; sudo -n crontab -l -u <USER>; systemctl list-timers --all --no-pager | head -20'
ssh <HOST> 'ls -lat <BACKUP_DIR> | head -5'
```

The question isn't "is there a backup job?" It's "when did the newest backup actually land?"

### 11. What the server is for

Last, check the thing the server exists to run, using a checklist for that service: the database, the proxy, the mail server. This list tells you the machine is healthy. Only a service-specific check tells you the service is.

## What counts as a finding

A starting point. Adjust the severity to your own policy.

| Check | Finding when | Severity |
|---|---|---|
| Disk (2) | `/` or a data mount over 95%, or inodes over 90% | **HIGH** |
| Disk (2) | over 85% | **MEDIUM** |
| Memory (2, 3) | a recent OOM kill, or little memory left and swap in use | **HIGH** |
| Failed units (3) | any failed service the server depends on | **MEDIUM**, **HIGH** if it's the main one |
| Patching (4) | security updates pending, or a reboot required for weeks | **HIGH** if exposed, else **MEDIUM** |
| Kernel (4) | running kernel older than the newest installed | **LOW** |
| Exposure (5) | a database, admin page or container API listening on all interfaces | **HIGH** |
| Exposure (5) | no firewall on the host and nothing in front of it | **MEDIUM** |
| SSH (6) | root login or password login enabled | **HIGH** |
| Accounts (6) | an unexpected UID 0, or an unexpected login shell | **HIGH** |
| Logins (6) | a flood of failed passwords | **LOW** if key-only, else **MEDIUM** |
| Time (7) | clock not synchronised | **MEDIUM** |
| Certificates (7) | expires within 7 days / within 21 days | **HIGH** / **MEDIUM** |
| Containers (8) | restarting, exited or unhealthy | **MEDIUM** |
| Storage (9) | SMART not passing, or disk errors from the kernel | **HIGH** |
| Backups (10) | newest backup older than its schedule | **HIGH** |

## Writing it up

Every finding gets four things: what you found, the command, the line of output that shows it, and a severity. [A finding without its command is a rumour]({% post_url 2026-12-17-a-finding-without-its-command-is-a-rumour %}).

Before you call it done:

- Say which parts you **saw** and which you **inferred**. "`df` shows `/` at 94%" is seen. "Log growth is probably the cause" is inferred.
- Run the command for each **HIGH** again, to make sure it wasn't a blip.
- List everything you **couldn't check**, and why: a sudo password, a missing tool, access you don't have.
- Write **Changes made: none**. If that isn't true, it wasn't an audit.

## If something changes anyway

There's nothing to roll back, because nothing was changed. If a command seems to have changed something anyway (a service restarted, a file appeared), stop. Write down what happened and when, and hand it to whoever is fixing things.

## Gotchas

- **Root can read secrets, so read narrowly.** No recursive `grep` across config folders, and no `cat` of files that hold passwords. Name the file and the one setting you need. If a secret turns up in a log, that's a finding: report the file and the count, never the value.
- **`docker inspect` prints environment variables**, which often hold passwords. Use `--format` for the one field you need. `docker logs` can leak the same way.
- **`ss -p` and `lsof` only show process names with root.** Without it, you'll see the ports but not who owns them.
- **Never dump a whole journal.** Use `--since`, `tail` and `grep -c`.
- **Times on the server are local. Your report should be in UTC.** Mixing the two is how a timeline ends up with an effect before its cause.
