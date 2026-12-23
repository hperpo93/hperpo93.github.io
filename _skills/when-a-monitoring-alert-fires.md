---
title: "When a Monitoring Alert Fires"
date: 2026-12-17 15:50:00 +0800
description: "Is it real, how bad is it, what's the first safe thing to do, and who owns it? How I write alert responses for a Prometheus setup on Proxmox, with the entries that taught me something."
status: "Used on real servers"
---

*Is it real, how bad, what's the first safe thing to do, and who owns it?*

This skill grew alongside the monitoring for a small Proxmox cluster: Prometheus, Alertmanager and Grafana, watching hosts, containers, PostgreSQL, backups, mail servers and the network. It started with forty alerts and has grown well past that. Each one has an entry that answers the four questions above, so whoever is on call, me or my AI agent, doesn't have to work it out at 3 a.m.

Several groups of alerts here weren't planned. They were added **after something went wrong without an alert**: a host cut off from the cluster for almost twelve hours, a disk wearing out for days, a container scanning the internet that we only heard about from the hosting provider. That's the honest way most monitoring gets built.

This is the general version. I've kept the method and the entries that taught me something, and left out the client's hosts and names.

## Before you touch anything

Read the alert's labels first: which host, which service, which instance. Then five questions:

1. **Is it real?** Confirm from a second angle: the dashboard, a direct check from the monitoring server, or on the host itself. A probe failing from one place isn't an outage until you've checked from another.
2. **How wide?** One host, one node, one domain or everything? Several alerts at once usually share a cause. A node down explains every container on it. A DNS change explains every domain check.
3. **Did something just change?** Read the handoff notes and recent plans. Someone may have just installed or moved something.
4. **What can't the monitoring see?** Know your blind spots. Mine: the monitor reaches the private network through one subnet router, so if that path breaks, it mutes the per-host alerts and raises one big one instead. And there's no dead-man's switch yet, so if the monitor itself dies, nothing tells you.
5. **Smallest thing first.** Say what a change could break and how you'd undo it before you make it. Prefer a read-only look.

## How each entry is written

Every alert gets the same four parts:

- **Means:** what the condition is, in a sentence.
- **Confirm:** how to check it's real, with the command.
- **First action:** the first safe thing to do.
- **Don't:** the tempting thing that makes it worse.

The "don't" line is the one that earns its place. Here's a selection.

## Hosts and guests

**TargetDown.** The exporter on a host or container doesn't answer.
- *Confirm:* is the container running? Is the exporter listening (`ss -ltn | grep 9100`)?
- *First action:* if the container is up but the target is down, check its address. Containers on DHCP leases change addresses, and the monitoring is still scraping the old one. Fix the target list in Git and deploy.

**FilesystemAlmostFull** (over 85%) and **FilesystemFillingFast** (predicted full within 24 hours).
- *Confirm:* `df -h`, then `du -xh --max-depth=2 / | sort -rh | head`.
- *First action:* find what grows: build directories, Docker, logs nobody rotates. On a Proxmox container, `pct resize <CT_ID> rootfs +8G` grows it online.
- *Don't:* delete anything you haven't identified, and know that a container disk can be grown but **never shrunk**.

**MemoryLow** and **CPUHigh.**
- *First action:* identify the process before restarting it. Look for a runaway job or a log flood.
- *Gotcha:* CPU counters inside an unprivileged LXC container can't be trusted. Idle can read as zero, which looks like 99% busy. Use the hypervisor's figure for containers.

## Proxmox

**PVENodeDown.** A node doesn't answer through the Proxmox API.
- *Confirm:* from a **different** node, `pvecm status` and `pvecm nodes`. Ping its private and public addresses. Check the provider's console.
- *First action:* check quorum before anything else. Know what else lives on that node: if it also runs your DHCP or DNS, those are down too.
- *Don't:* reboot a node before its guests are moved or stopped, and don't force votes (`pvecm expected 1`) without the people who own the cluster agreeing.

**PVEGuestNotRunning.** A container or VM has been stopped for five minutes.
- *First action:* find out why it stopped before starting it.
- *Don't:* silence it if it's stopped on purpose. Add it to the rule's exclusion list instead. A silence expires and fires again. An exclusion is a decision, written down.

## PostgreSQL and Patroni

**PatroniPrimaryCountWrong.** Not exactly one primary for two minutes. The two cases are very different:
- *Zero:* a failover in progress or a lost leader lock. Check etcd. Wait one failover cycle.
- *Two:* a possible split brain. Escalate at once, and stop writes to the wrong one before anything else.

**PatroniFailover.** The primary changed in the last ten minutes. It's informational, and you should never ignore it. Was it planned? Check `patronictl history`, check the load balancer now sends writes to the new primary, and check the old one came back as a replica.

**PostgresReplicationSlotInactive.** A replication slot has been inactive for ten minutes. The primary keeps every bit of WAL that slot needs, so `pg_wal` grows until the disk is full.
- *Confirm:* `select slot_name, active, pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) from pg_replication_slots;`
- *Don't:* drop a slot that Patroni manages by hand. If the replica is gone for good, remove it from Patroni, and Patroni drops the slot.

**PostgresWalArchiveFailing.** WAL can't reach the backup repository, so point-in-time recovery has a gap.
- *Confirm:* `select * from pg_stat_archiver;` and `pgbackrest --stanza=<STANZA> check`.
- *Don't:* ever delete files from `pg_wal` by hand.
- *Note:* there's deliberately **no "archive is stale" alert**. `archive_timeout` only switches WAL when something was written, so on a quiet database the last archive can be hours old with nothing wrong. That alert would cry wolf every night.

**PostgresLongTransaction.** A transaction has been open for over ten minutes. It holds back vacuum and can block schema changes.
- *First action:* ask its owner. `pg_cancel_backend(pid)` comes before `pg_terminate_backend(pid)`, and both only with the DBA's agreement.

## Backups

**PgBackRestBackupStale.** The newest backup is over 26 hours old.
- *Confirm:* `pgbackrest --stanza=<STANZA> info`, and the backup log **on the leader**.
- *The trap:* the scheduled job runs on both nodes but only backs up where Patroni says it's the primary. After a failover, the new leader's cron job or its SSH key to the repository may be broken, and backups stop without any error on the old node.
- *First action, after fixing the cause:* run one backup by hand on the leader and confirm it shows up in `info`.

## Disks and RAID

These were added after a host disk wore out for days and nothing said a word.

**RaidArrayDegraded.** An array lost a member.
- *Know the layout first.* RAID 1 survives one disk. **RAID 0 doesn't**: one disk lost means the array and its data are gone.
- *First action on RAID 1:* don't reboot, don't start heavy jobs like backups or scrubs, check the last backup of the guests on that host, and ask the provider for a replacement. Give them the model and serial from SMART.
- *Don't:* re-add a member that dropped out by itself until SMART says it's healthy.

**DiskSectorsReallocating.** The drive swapped out more bad sectors in the last day. A few now and then is normal. A count that keeps rising is a drive wearing out. Watch the rate, not the number.

**DiskCableErrors.** New CRC errors: that's the cable, backplane or port, not the disk itself. Old counts don't fire, only new ones.

## The network

These were added after a host was cut off from the cluster for almost twelve hours, with its shared gateway address in a failed state on every host, and no alert.

**GatewayVIPMissing.** No host holds the shared gateway address, so every guest routing through it has lost the internet: package updates, outbound mail, API calls.
- *Don't:* restart keepalived on every host at once.

**GatewayVIPOnSeveralHosts.** Split brain: the hosts can't hear each other's VRRP adverts. Usually the same network problem that breaks the cluster link, so check that first.

**A NIC that hangs.** One host's Intel network card (`e1000e` driver) would hang, and because the cluster link and the private network both rode on it, the host fell out of the cluster. Each host with that card now runs a small watchdog that resets the link only when hang messages repeat *and* the gateway is unreachable, at most once every 15 minutes. It never reboots. In a live test, the reset took the host off the network for about 9 seconds, and the cluster kept quorum.

## Containers

**ContainerCrashLooping.** More than three restarts in 15 minutes. The cause is in `docker logs` just before each exit.

**ContainerUnhealthy** is muted while the same container is crash-looping, so a crash loop sends one critical alert, not two.

**ContainerStopped.** A container that was running is now stopped. Docker restarts crashed containers by itself, so a stop that *stays* usually means a person or a deploy did it. Confirm it was meant.

**ContainerOOMKilled.** The kernel killed it for going over its memory limit. Compare `docker stats --no-stream` with its limit, and with the memory of the container it runs in.

## Mail

**MailQueueBacklog** and **MailDeferredOld.**
- *Confirm:* `postqueue -p`, and the `status=deferred (...)` reason in the mail log.
- *First action:* fix the cause first (remote throttling, DNS, TLS, a blocklist, a full disk). Only then `postqueue -f`.
- *Don't:* ever run `postsuper -d ALL`. And don't relax TLS to make the queue go away.

**MailAuthFailureSurge.** A wave of failed logins on SMTP or IMAP. The key question isn't how many failed. It's **did any succeed from the same source?**
- If none did, it's not an emergency. Decide on a block or fail2ban.
- If one did, treat that account as compromised: reset it, check the queue for spam, escalate.

**DomainCertExpiresSoon** (under 21 days). Let's Encrypt clients renew at 30 days left, so under 21 means **renewal has been failing for over a week**. Don't just renew by hand. Find out why it stopped. I have [a whole skill]({{ "/skills/recover-acme-renewal/" | relative_url }}) for the most common reason.

## Outbound scanning

These were added after a container on one of our servers spent about a day scanning the internet, and we heard about it from the hosting provider's abuse report rather than from our own monitoring. Providers can cut off the address if it continues, so treat these as an incident until proven otherwise.

**OutboundScanSuspected** (lots of unanswered connection attempts) and **OutboundConnectionFlood** (a flood of new outbound connections).
- *Confirm:* `ss -tn state syn-sent` and count the destination ports. One port across many random addresses is a scan. Many ports on one address is a misbehaving client.
- *First action:* stop the scan, keep the evidence. Copy the `ss` output and the process tree, then `docker pause` the container.
- *Don't:* restart or rebuild a compromised container before rotating every secret it held. Rebuilding destroys the evidence and keeps the stolen keys valid.

**ConntrackSurge.** Containers have their own network namespace, so their connection attempts **don't show up** in the host's TCP counters, only in its connection-tracking table. Raw-socket scanners show up only there too. `conntrack -L -p tcp --state SYN_SENT` names the inside address that's sending.

## Pausing an alert

Every alert email has **Pause 4h / 8h / 12h / 1d** buttons. Each opens a confirmation page on the monitor's private address, and only the button on that page creates the silence.

Opening the link alone changes nothing, and that's on purpose: mail scanners open every link in an email, and you don't want a virus scanner silencing your alerts. Pauses expire by themselves, and there's a page listing them with an **Unpause now** button.

A paused alert still shows in Prometheus. Only the emails stop.

## When it's fixed

Check from the **monitoring side**, not from the host. The alert should be gone from `/api/v1/alerts`, and the alert's expression should no longer return anything. Then write down what happened, and if the cause was new, add it to the gotchas below.

## Gotchas

- **Slow checks lag.** Certificate checks run every 15 minutes, so an alert can take that long to clear after a fix. The first scrape after a deploy is staggered the same way.
- **Thresholds come from real baselines.** Look at what normal is before choosing a number. If an alert is too noisy, change the threshold in Git. Don't train yourself to silence it.
- **Counters from log files start at the totals.** Use `increase()` over a day on dashboards, and expect them to fill in over the first day.
- **Some clouds block outbound port 25.** A mail-port probe from a monitor hosted there fails for reasons that have nothing to do with the mail server. Probe submission (587) instead.
- **Dovecot's log has no year in its timestamps.** On a log that spans more than a year, a date filter mixes years. Use `tail`.
- **Quote your heredocs** (`<<'EOF'`) when writing PromQL or templates in shell, or `$labels` gets expanded into nothing.
