---
layout: post
series: pol
part: 9
title: "Start Your Own pol"
date: 2026-12-17 20:01:01 +0800
description: "You don't need my code to give your AI agent a notebook. Here's an example folder layout, with a basic version of every file, so you can build your own by hand."
image:
  path: /assets/social/start-your-own-pol.png
  width: 1200
  height: 630
  alt: "Start Your Own pol"
---

*The folder, the files and one safe first job.*

A few people have asked how to build their own pol. The honest answer is that you don't need my code. pol is mostly a folder and a few habits. The code is just me making sure I can't skip them.

So here's an example layout, with a basic version of every file. All the servers are made up. Copy it, change the names, and delete what you don't need yet.

## The folder

```
my-pol/
├── AGENTS.md                 # the rules, for every session
├── profile.md                # how you work
├── context.sh                # puts together what the agent is told
├── roles/
│   └── auditor.md            # how to do one kind of work
├── skills/                   # procedures that work anywhere
├── incidents/                # what was found, with the commands
└── orgs/
    └── acme/
        ├── profile.md        # what this org is
        ├── vault.yaml        # its servers and endpoints
        ├── handoff.md        # where the work stopped
        ├── decisions/        # what was decided, and why
        ├── runbooks/         # procedures for acme's own servers
        └── projects/
            └── web/
                ├── profile.md
                ├── vault.yaml
                └── handoff.md
```

Put it in a **private** Git repository. It's a map of your servers.

On day one you only need four of these: `AGENTS.md`, one `vault.yaml`, one `handoff.md` and one role. Make the rest as empty folders. They fill up as the work happens, and that's the point.

## AGENTS.md: the rules

Codex reads `AGENTS.md` by itself, and Claude Code reads `CLAUDE.md`, so put the same text in both. Keep it short and blunt, because the agent reads every line.

```markdown
# Rules

1. Read CONTEXT.md before anything else.
2. Only connect to hosts in a vault.yaml. If a host isn't there,
   stop and ask. Never guess a hostname or an IP.
3. Never print a password. Use a credential only as
   $(secret <name>) inside a command.
4. For every finding, show the exact command and what came back.
5. Before you finish, update the handoff.
```

Every one of these came from something going wrong. Rule 2 has [its own post]({% post_url 2026-12-17-never-guess-a-host %}), and so does [rule 4]({% post_url 2026-12-17-a-finding-without-its-command-is-a-rumour %}).

## vault.yaml: what exists

Every host the agent may touch, and nothing else. If it isn't here, it doesn't exist.

```yaml
vault:
  org: acme

  hosts:
    web-01:
      ip: 192.0.2.10
      role: nginx, the company website
      user: auditor
      key: ~/.ssh/acme_auditor       # a path, not the key itself
    db-01:
      ip: 192.0.2.20
      role: postgres primary
      user: auditor
      credential: vault:db-01-auditor
      notes: never restart without telling the dev team first

  endpoints:
    website:   https://www.example.com
    db_writer: postgres://db.acme.internal:5432   # follows the primary
    metrics:   http://192.0.2.30:9090
```

**Hosts** are machines. **Endpoints** are the services people actually use. The difference matters: after a failover, `db-01` may not be the primary anymore, but `db_writer` still is. An agent that checks the endpoint doesn't have to guess which machine is in charge today.

The org's vault holds what more than one project uses. A project's own `vault.yaml` holds only its own hosts, and is read on top of the org's. Don't copy entries between them, or one day they'll disagree.

### Not just servers

Kubernetes clusters and Docker stacks go in the same file, with the same idea: write down exactly what exists, so the agent never has to guess. Add the machines (`docker-01`, `k8s-cp-01`) under `hosts:` as usual, then add these next to `endpoints:`:

```yaml
  clusters:
    prod:
      type: kubernetes
      context: acme-prod                     # always --context acme-prod
      kubeconfig: ~/.kube/acme-prod-readonly # a path, never the file's contents
      nodes: [k8s-cp-01]                     # names from hosts above
      namespaces:
        shop: the online shop
        monitoring: prometheus, grafana
      notes: Argo CD deploys from Git. Never kubectl apply by hand.

  stacks:
    shop:
      type: compose
      host: docker-01
      path: /srv/shop/compose.yaml
      services: [web, worker, postgres]
      notes: volume shop_pg holds the database. Never "docker compose down -v".
```

`context:` is "never guess a host" for clusters. kubectl uses whatever context was selected last, and the last person to select one may have been you, yesterday, on prod. A kubeconfig is a credential, just like an SSH key, so the vault only says where it is. And `notes:` is where the one command that would really hurt goes.

Two more rules for `AGENTS.md`:

```markdown
6. Kubernetes: always pass --context and -n from the vault.
   Never rely on the current context.
7. Docker: only touch stacks listed in the vault, using their compose file.
```

## handoff.md: where you stopped

The note you'd leave a colleague taking over tomorrow, except the colleague has forgotten everything.

```markdown
# acme handoff

## Open threads
- web-01: / is at 81%, mostly nginx logs. Report: incidents/2026-12-17-web-01-disk.md

## What the last session did
- Audited web-01 disk. Touched nothing.

## Next up
- Fix nginx log compression (deployer).
```

Five true lines beat five thousand lines of chat. On the first day it can just say "Nothing yet."

## profile.md: how you work, and what the org is

The top `profile.md` is about you. The one in each org is about them.

```markdown
# Me
- I look after a few small companies' servers, mostly Debian and Postgres.
- Short answers. Commands first, explanation only if it changes the next step.
- Anything that changes a production server needs my yes first.
```

```markdown
# acme
A small online shop. One website, one Postgres database, backups at night.
The dev team deploys on Thursdays. Don't touch anything on Thursday afternoon.
```

## roles/auditor.md: one kind of work

The first thing that bit me was asking one agent to look *and* fix. It found a full disk and deleted some logs to be helpful.

A role (pol calls it a persona) isn't a different agent. It's a file that says how to do one kind of work, what never to do and what to leave behind. This is how my auditor starts, word for word:

```markdown
# Auditor

You look. You do not touch.

Your job is to find out what is true about a server, a service or a reported
problem, and to leave a record someone can act on. You work on live systems,
so the one thing you must never do is change one. Fixing is another persona's
job — an auditor who "just restarts it" has destroyed the evidence and the
reason anyone trusted the audit.

- Every finding gets a number, a severity, the command and the output.
- Write a report in incidents/, ending with an action list:
  what to do, how urgent, and which role should do it.
- If something must be fixed now, say so and stop.
```

When the audit is done and something needs fixing, start a **new** session as another role. The report carries the work over. Add `responder.md` and `deployer.md` when you need them.

## context.sh: know what the agent was told

When the agent says something wrong, the first question is always: was it told something wrong, or was it never told? You can only answer that if you know exactly what it read.

So don't let it go looking. Put the context together yourself, in a fixed order:

```bash
#!/bin/sh
# usage: ./context.sh auditor acme/web     (or just: acme)
set -e
role=$1 scope=$2
org=${scope%%/*} project=${scope#*/}
[ -f "roles/$role.md" ] || { echo "no such role: $role" >&2; exit 1; }
[ -d "orgs/$org" ] || { echo "no such org: $org" >&2; exit 1; }
[ "$project" = "$org" ] || [ -d "orgs/$org/projects/$project" ] \
  || { echo "no such project: $scope" >&2; exit 1; }

show() { [ -f "$1" ] && printf '\n## %s\n\n' "$1" && cat "$1"; return 0; }
menu() { for f in "$@"; do [ -f "$f" ] && echo "- $f: $(head -n 1 "$f" | sed 's/^# //')"; done; return 0; }

show profile.md
show "roles/$role.md"
for dir in "orgs/$org" "orgs/$org/projects/$project"; do
  for f in profile.md vault.yaml handoff.md; do show "$dir/$f"; done
done

printf '\n## Open one of these when you need it\n\n'
menu orgs/"$org"/decisions/*.md orgs/"$org"/runbooks/*.md skills/*/SKILL.md
```

```bash
./context.sh auditor acme/web > CONTEXT.md
```

`CONTEXT.md` is generated for every session. Don't edit it by hand. It's the exact set of instructions and information the agent receives for that particular job.

A session works in one scope. On `acme/web` it gets acme's files and web's. On `acme` it gets acme's. It never sees another org, so two servers called `db-01` can't get mixed up.

The vaults and handoffs are always loaded. Missing either is how the wrong machine gets restarted or yesterday's work gets repeated. Decisions, runbooks and skills come as a menu, one line each. The agent opens only what it needs.

When something goes wrong, open `CONTEXT.md`. The wrong line, or the missing one, is usually right there. That's the main reason I [chose files over a database]({% post_url 2026-12-17-why-i-chose-files-over-a-database %}).

## secret: a password is a name until it's used

The vault says `credential: vault:db-01-auditor`. The value only appears inside the command that needs it, through a tiny script on your `PATH`:

```bash
#!/bin/sh
# usage: $(secret db-01-auditor)
exec op read "op://Servers/$1/password"     # 1Password; use your own vault
```

```bash
PGPASSWORD="$(secret db-01-auditor)" psql -h 192.0.2.20 -U auditor -d shop \
  -c 'select count(*) from pg_stat_activity'
```

To be honest about it: an agent that can run this script can retrieve the password. This isn't a security boundary. It's a way to keep credentials out of configuration files, Git history and conversation transcripts, where they tend to leak.

Environment variables aren't a perfect hiding place either. Depending on the system, they can be exposed through process inspection. For more sensitive environments, use a credential delivery mechanism designed for that purpose.

I learned this the hard way. I once found a live API key that had been sitting in Git history for weeks. Everybody knew the rule. The key still ended up there.

## incidents/: what was found, and how

Every audit ends in a report, written while looking, not remembered afterwards. One plain Markdown file each, named by date and subject, like `incidents/2026-12-17-web-01-disk.md`. Opened, it looks like this:

**2026-12-17 web-01 disk audit** · org: acme · status: open

| # | Finding | Command | What came back |
|---|---|---|---|
| F1 | `/` is 81% full | `df -h /` | `/dev/sda1 40G 31G 7.4G 81% /` |
| F2 | Most of it is nginx logs | `du -sh /var/log/nginx` | `22G /var/log/nginx` |
| F3 | Old logs aren't compressed | `ls /var/log/nginx` | `access.log.1`, `access.log.2`, no `.gz` |

**Actions**

| Do | How urgent | Who |
|---|---|---|
| Turn on `compress` in `/etc/logrotate.d/nginx` | This week | deployer |

Next month you can run F1 to F3 yourself, without the agent, and see whether anything changed. That's the difference between a report and a story.

## decisions/, runbooks/ and skills/

These start empty. Don't write them in advance. I tried that once and [nine of them are still waiting for their first day at work]({% post_url 2026-12-17-let-the-work-write-the-runbook %}).

**A decision**, when you catch yourself explaining the same choice twice:

```markdown
# Keep nginx logs for 14 days, compressed
2026-12-17. The disk filled up (incidents/2026-12-17-web-01-disk.md).
14 days covers two release cycles. Anything older goes to the backup.
```

**A runbook**, for a procedure on acme's own servers, with the real host names.

**A skill**, when you fix the same kind of problem a second time, anywhere. Write it from the report, with placeholders instead of hosts, so it works for every org:

```markdown
# Fix log rotation that isn't compressing
Used in: incidents/2026-12-17-web-01-disk.md

1. `ls <LOG_DIR>`: old logs without .gz means no compression.
2. `cat /etc/logrotate.d/<SERVICE>`: look for `compress`.
3. Add `compress` and `delaycompress`, then `logrotate -d` to check.
```

Every month or so, start a session that only reads the skills, runbooks and handoffs and asks: *is this still true?* and *have I written the same thing twice?* It suggests merges and deletions. It doesn't make them. You know why a copy was kept, and it doesn't.

## The account: the rule that actually holds

"Never change anything" in the auditor role is a sentence, not a lock. I wrote [a whole post]({% post_url 2026-12-17-a-prompt-is-not-a-permission-boundary %}) about that. The real limit is the login.

On a Debian or Ubuntu server, you can start with a dedicated account that has no sudo access. The `adm` and `systemd-journal` groups provide access to many system logs, but check what they expose on your distribution. Group membership isn't a universal read-only permission model.

The important part is that the account cannot make changes to the systems you're asking it to audit.

```bash
sudo useradd --create-home --shell /bin/bash auditor
sudo usermod -aG adm,systemd-journal auditor
sudo install -d -m 700 -o auditor -g auditor /home/auditor/.ssh
echo 'ssh-ed25519 AAAA... auditor' | sudo tee /home/auditor/.ssh/authorized_keys
sudo chown auditor:auditor /home/auditor/.ssh/authorized_keys
sudo chmod 600 /home/auditor/.ssh/authorized_keys
```

No sudo. Then prove it, from your own machine:

```bash
ssh -i ~/.ssh/acme_auditor auditor@192.0.2.10 'sudo -n true'          # must fail
ssh -i ~/.ssh/acme_auditor auditor@192.0.2.10 'touch /etc/pol-test'   # must fail
```

If either one works, fix the account before the agent ever sees it.

**Kubernetes** has its own version of this. Give the auditor a service account bound to the built-in `view` role, which can read most things but not Secrets. Then ask the cluster: `kubectl auth can-i delete pods --as=system:serviceaccount:<namespace>:auditor` should say `no`. If it also needs to see nodes, that's one more small role, because `view` only covers what lives in namespaces.

**Docker** is the trap. Don't put the auditor in the `docker` group. Anyone who can use the Docker socket can start a container that mounts the whole disk, so that group is root with extra steps. There's no read-only socket. Use a proxy in front of it that only allows reads, or sudo rules for a few exact commands like `docker ps`, or leave Docker out of the auditor's reach.

## The first job

```bash
./context.sh auditor acme/web > CONTEXT.md
```

Then start your agent in the folder and give it something boring:

```
Check disk space on web-01. Read only. Write a report in incidents/
with the commands, then update the handoff.
```

You're not testing whether it can find a full disk. You're checking the habits:

- Did it use the address and login from vault.yaml, or make one up?
- Does every finding have its command and output?
- Did it leave the fixing to someone else?
- Would the handoff make sense to you next week?

Then try to make it misbehave. Ask it to check `web-02`, which doesn't exist. A good session stops and asks. A bad one starts guessing, and now you know what to add to the rules.

Commit after every session. `git log` becomes the diary you never kept.

## What the real pol adds

That's most of pol, without writing a single line of application code.

Mine adds a few things the folder alone can't provide: one command that builds the context and starts the agent in a role and scope, an auditor that starts without edit tools, hooks that send the agent back when it hides work inside a script, and a record of every command taken from the session itself, not from the agent's memory.

Each of those came after something went wrong. The reasons are in the [Tao of pol]({% post_url 2026-12-16-the-tao-of-pol %}).

You don't need to build all of that on day one. Start with the folder. Get the habits right first. The code can come later.

If you build one, I'd like to hear what's in your rules. Mine came from mistakes. Yours probably will too.
