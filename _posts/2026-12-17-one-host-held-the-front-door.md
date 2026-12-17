---
layout: post
title: "One Host Held the Front Door"
date: 2026-12-17 21:23:31 +0800
description: "Three Proxmox hosts, a Docker Swarm across them, and every public address on just one of them. How we gave the apps three doors and one address inside, what we measured, and what we chose not to fix."
image:
  path: /assets/social/one-host-held-the-front-door.png
  width: 1200
  height: 630
  alt: "One Host Held the Front Door"
---

*A three-node cluster that wasn't as redundant as it looked.*

We run a small Proxmox cluster: three physical hosts in a rented data centre. On top of it there's a Docker Swarm, one VM per host, so any app on the swarm can lose a host and keep running.

That was the theory. Then I drew where the traffic actually came in.

## The problem

Every public address our apps used was routed to **one** of the three hosts.

That's not because anyone chose it. It's how the extra addresses came from the provider: each block is attached to one server. You can't move it to another server when that one dies. It belongs to that machine.

So the picture was this:

```mermaid
flowchart LR
  I([Internet]) --> C["host C<br/>owns every public app address"]
  C --> APPS["apps on the swarm"]
  A["host A<br/>private only"] -.- APPS
  B["host B<br/>private only"] -.- APPS
  style C stroke:#d1453b,stroke-width:3px
```

Three hosts, a swarm spread across all of them, and one door. If host C went down, every app went down with it, and the two healthy hosts couldn't do anything about it. The redundancy was real, but it was all behind a single door.

## What we wanted

Written down before anything was built:

- Lose any one host, or any one swarm VM, and the apps stay reachable.
- Every app runs at least two copies, on different hosts.
- The app still sees the real visitor's address, for logs and rate limits.
- Only port 443 is open to the public.
- Every change has its way back written down first.

And just as important, what we didn't try to do: zero failed requests during a host loss, for clients that never retry. That's a much more expensive problem, and we didn't have it.

## Three doors, one address inside

Each host does have **one** public address that is truly its own. So instead of one door, we used three:

```mermaid
flowchart TB
  I([Internet]) -->|"443"| A["host A<br/>HAProxy, TCP only"]
  I -->|"443"| B["host B<br/>HAProxy, TCP only"]
  I -->|"443"| C["host C<br/>HAProxy, TCP only"]
  A -->|"444 + PROXY header"| V(("one shared<br/>private address"))
  B -->|"444 + PROXY header"| V
  C -->|"444 + PROXY header"| V
  V --> E1["swarm VM 1<br/>holds it now<br/>edge: TLS, routing"]
  V -.->|"moves if VM 1 fails"| E2["swarm VM 2<br/>edge"]
  V -.-> E3["swarm VM 3<br/>edge"]
  E1 --> R["app replicas<br/>spread over all three VMs"]
  style V stroke:#1d5fd1,stroke-width:3px
```

Three parts, each with one job:

**1. A shared address inside the swarm.** One private address, held by one swarm VM at a time, using keepalived. The important part is the condition: a VM only holds it while its *own* edge proxy answers. If the edge dies but the VM doesn't, the address still moves.

```
global_defs {
    enable_script_security
    script_user nobody
}

vrrp_script edge_answers {
    script "/usr/bin/curl -sk -o /dev/null --max-time 2 https://127.0.0.1/health"
    interval 2
    fall 2
    rise 2
}

vrrp_instance EDGE {
    state BACKUP
    interface eth0
    virtual_router_id 70
    priority 110          # 100 and 90 on the other two
    nopreempt
    unicast_peer {
        172.16.0.59
        172.16.0.60
    }
    virtual_ipaddress {
        172.16.0.170/24
    }
    track_script {
        edge_answers
    }
}
```

`nopreempt` matters: when a failed VM comes back, it doesn't grab the address back and cause a second blip.

**2. A small forwarder on each host.** Each host runs HAProxy in TCP mode, on its own public address, port 443 only. It forwards to the shared address and never opens the encrypted traffic. The one thing it adds is a PROXY protocol header, which carries the visitor's real address:

```
frontend public_443
    mode tcp
    bind 203.0.113.10:443
    timeout client 1m
    default_backend swarm_edge

backend swarm_edge
    mode tcp
    timeout connect 5s
    timeout server 1m
    server vip 172.16.0.170:444 send-proxy-v2 check
```

The edge listens for it on a separate port, 444, which isn't open to the public, and it only believes the header when it comes from the three hosts:

```
listen 444 ssl proxy_protocol;
set_real_ip_from 203.0.113.10;
set_real_ip_from 203.0.113.20;
set_real_ip_from 203.0.113.30;
real_ip_header proxy_protocol;
```

**3. DNS lists all three host addresses.** If one host dies, the other two still answer. This is the last step, and the only one visitors would notice, so it's a separate decision with its own way back. Parts 1 and 2 were built and tested first, by connecting to each host's address directly. When I last checked my notes, the public name still pointed at the old server, and the switch was still waiting for its turn.

*(All addresses here are examples.)*

## Behind the door: the apps

The doors only matter if what's behind them can lose a host too. So every app on the swarm follows the same few rules. Some of them run today. Others, like splitting dev and production, were designed alongside the doors and get built as production arrives. I'll say which is which.

**One shared edge owns the doors.** A single edge stack holds the public ports and the certificates, and sends each request on by hostname and path. App stacks never publish a port of their own. Adding an app means adding a route, not opening another door.

**At least two copies, on different hosts.** Every app runs as a swarm service with two or more replicas, spread across the hosts. A stack file looks something like this:

```yaml
services:
  api:
    image: ghcr.io/example/shop-api@sha256:...   # pinned, not :latest
    networks: [backend, edge]
    deploy:
      replicas: 2
      placement:
        preferences:
          - spread: node.labels.host
      update_config:
        order: start-first
        parallelism: 1
      resources:
        limits: {memory: 512M}
        reservations: {memory: 256M}

networks:
  backend: {}
  edge:
    external: true
    name: edge
```

`spread` keeps the replicas on different machines. We have one swarm VM per host, so spreading across VMs is spreading across hosts. If you ever run two swarm VMs on the same host, give each one a label naming its host and spread on that instead, or both copies can end up on one physical machine. `start-first` brings the new copy up before the old one stops. The memory limits matter more than they look once dev and production share the same nodes: a runaway dev service shouldn't be able to starve production.

**State doesn't live on a node's disk.** A replica that can be killed and started somewhere else can't keep anything it can't lose. Data goes in the database cluster, object storage or a replicated volume. Anything that can't follow that rule yet is pinned to one VM and written down as an exception, and it's the first thing listed under "what it costs".

**Schema changes run once.** A migration is its own step before the rollout, never something each replica does when it starts. Two replicas starting at the same time shouldn't both try to change the same table.

**Each environment is its own stack.** *(Designed; dev is the one running today.)* Dev and production each get their own networks, secrets, volumes and database logins. The only things they share are the edge and the nodes. The edge reaches them by full names like `shop-prod_api`, never a short name like `api`, because the short name can exist in both. A request for production quietly answered by dev is the kind of bug you find much too late. How Swarm resolves a short name across networks is something we decided to prove in a test, not assume.

**Deploys only go through CI.** Nobody runs `docker stack deploy` by hand. The GitHub runners live outside the swarm, without Docker access, because [being in the `docker` group is the same as being root]({{ "/notes/the-docker-group-is-root/" | relative_url }}). A runner deploys by connecting to a small gateway on the managers, with a key that only allows its own app. The gateway checks the bundle, deploys it and keeps a log. Images are pinned by digest, and secrets come from the CI environment, not from files on a node.

**The internal name we built, then deleted.** At first internal users had their own name pointing at the shared address. It worked, but the public certificate can't cover an internal `.local` name, so they got certificate warnings. Fixing that properly meant a private CA and two certificates on the edge. We built it, tested it, and then asked whether anyone actually needed the internal name. Nobody did. Internal users use the public name now, and the extra certificate never went live. Sometimes the best fix is deleting the thing that needs fixing.

## What we didn't do, and why

This is the part I wanted to write down most, because each one looked right at first.

| Idea | Why not |
|---|---|
| One public address that moves between hosts | Our addresses are attached to their own servers. That's the original problem, not a fix. |
| Three DNS records pointing straight at the swarm VMs | DNS has no health check. We tested it: with one VM stopped, its address answered nothing for the whole outage. The floating address only ever sits on a VM that answers. |
| Port forwarding (DNAT) on each host | Replies have to go back out through the same host, and the private network's gateway can sit on a different one. Making that work means rewriting the source, and then the app never sees the visitor's address. |
| Accepting the PROXY header on the public port | Anyone could send one and write whatever address they liked into our logs and rate limits. |
| Allowing only our own addresses to reach 443 | My own connection leaves from a rotating set of addresses. The allow-list locked out the one person it was meant to let in: me. |

## What we measured

A probe every 0.3 seconds, against the shared address, while we broke things:

| What we broke | What visitors saw |
|---|---|
| Hard stop of the VM holding the address | 2.9 seconds of failed requests, then the next VM had it |
| The same VM, stopped gracefully | 1 failed probe out of 1,294 |
| One swarm VM down for about five minutes | Nothing. Not one failed probe |
| Two copies of a service | 25 and 25 requests out of 50: an even split |

## What it costs

Nothing is free, so here's the bill, as we wrote it down at the time:

- **DNS still has no health check.** If a whole host dies, its address stays in DNS until someone removes it. Browsers quietly try the next address. Other clients may fail on about one request in three until then. We decided that was acceptable for now, and wrote it down as a decision rather than leaving it as a surprise.
- **A whole-host failure wasn't tested at the time.** We tested VMs and services, not pulling a host out. That's the next test, and it's the one the design is for.
- **The forwarder runs on the hypervisors.** A package and a public listener on machines that run everything else. Small, but real.
- **Apps that keep local data are still pinned to one VM.** Two copies of a stateless service is easy. Two copies of a database is a different project.

## The part that came later

Two weeks after this was built, one host lost its link to the other two for almost twelve hours. This time the trouble wasn't in the new design. It was in something older, right next to it.

The private network's gateway is also a floating address shared by the three hosts, and each host only kept it while a health check passed. That check pinged one outside address. When it failed, it failed on all three hosts within the same second. Each one stepped back, and nobody held the gateway.

Three hosts, three copies, and one assumption they all shared.

Redundancy isn't three of something. It's three of something that can't all fail for the same reason. A single public network card carrying both the cluster and the private network, or a single address that every health check pings, is one door again, just harder to see.

We fixed the check: it now asks several outside addresses and lowers a host's priority instead of giving up. The second network link is still on the list. Most of the redundancy work turned out to be finding these hidden single doors, one at a time.

## Lessons learned

1. **Draw where the traffic comes in, not just where the servers are.** The diagram of three hosts and a swarm looked redundant. The diagram of the front door showed one host. Draw the path a request takes from the internet to the app, and count the doors on it.

2. **Redundancy is three things that can't fail for the same reason.** Three hosts sharing one network card's worth of fate, or three health checks pinging the same address, are one thing that happens to have three copies. For every shared part, ask: what takes all three down at once?

3. **A health check should check the thing it protects.** The shared address follows the VM whose edge *answers*, not the VM that's merely up. A VM can be alive and useless. And a check that depends on one outside thing will fail everywhere when that thing does.

4. **Test the obvious option before you reject it, or before you trust it.** Three DNS records pointing at the swarm VMs sounded fine. Stopping one VM and watching its address answer nothing for the whole outage settled it in minutes, without an argument.

5. **"It fails over" isn't a result. A number is.** A probe every 0.3 seconds turned "keepalived handles it" into "2.9 seconds on a hard stop, one probe on a graceful one". Now there's something to compare the next change against.

6. **Write down what you won't solve, and what it costs.** Not adding a DNS health check was a choice, with its price written next to it: about one request in three for some clients during a host loss. A cost you chose is a decision. A cost you find out about later is an incident.

7. **The deploy path is part of the design.** Two replicas don't help if one person's laptop is the only way to ship a fix, or if the deploy runner can reach every stack. Where deploys come from, and what they're allowed to touch, belongs in the same diagram as the doors.

8. **Before fixing something, ask whether it needs to exist.** The internal name cost a certificate problem, a private CA and a second certificate. Removing the name cost one DNS record.

9. **Keep the way back, and make it boring.** Every step had its rollback written first, and the old server was never touched. The public switch is one record changed, and undoing it is the same record changed back.

10. **Security rules apply to you too.** The allow-list was a good idea right up to the moment it locked me out. Check how *you* connect before you write a rule about who may.
