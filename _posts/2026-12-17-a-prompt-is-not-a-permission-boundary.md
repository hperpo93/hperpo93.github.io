---
layout: post
series: pol
part: 4
title: "A Prompt Is Not a Permission Boundary"
date: 2026-12-17 10:33:21 +0800
description: "Telling an AI agent to be careful isn't security. What actually stops it is the login you give it."
image:
  path: /assets/social/a-prompt-is-not-a-permission-boundary.png
  width: 1200
  height: 630
  alt: "A Prompt Is Not a Permission Boundary"
---

*Why telling an AI agent to be careful isn't security.*

I recently asked an agent to run a read-only audit on a few servers. Look at everything, change nothing, write me a report.

It did a good job. It changed nothing, and it came back with a neat table of findings. One of them was about itself:

> Audit access is not read-only: every check ran as root.

It was right. I had told it not to touch anything, and then I'd handed it the key that can touch everything.

Nothing went wrong that day. But the only thing between "read-only audit" and "whoops" was a sentence I had typed.

In [Never Guess a Host]({% post_url 2026-12-17-never-guess-a-host %}) I said that "stop and ask" is a rule, not a lock, and that what limits the damage is access. This is the rest of that thought.

## A prompt is a request

I write rules for my agents all the time. Don't restart anything. Don't print passwords. Ask before you change something. They help, and most of the time they're followed.

But "most of the time" is a strange thing to say about security. There are three ordinary ways it fails, and none of them needs an evil AI:

- **It misunderstands.** You say "clean up the old logs" and it has a different idea of old.
- **It tries to be helpful.** You ask why a service is down. Restarting it would fix it, so why not?
- **It reads something it shouldn't trust.** Agents read logs, and strangers can write to logs. Type a sentence as the username in a failed login, and that sentence may end up in front of the agent. If it looks like an instruction, you're hoping the agent knows the difference.

A better prompt makes each of these less likely. It can't make any of them impossible, because the agent still has the power to do it.

## What actually stops what

In [pol]({% post_url 2026-12-16-why-i-built-pol %}), my own setup for working with agents, there are several layers. I made myself write down where each one stops working:

| Layer | What it does | Where it stops |
| --- | --- | --- |
| The prompt | Asks the agent to only look | It's a request |
| No editing tools | Takes away the file editor | It still has a shell |
| My approval | I see a command before it runs | I get tired |
| A list of allowed commands | Refuses anything it doesn't know is safe | Only works where it's checked, and it can have holes |
| **The login** | The server itself says no | Only as good as the permissions I gave it |

They're all worth having. But look at the approval row for a second. That audit recorded 46 commands. I'd love to tell you I'd read number 46 as carefully as number one.

The last row is different from the rest. It doesn't care what the agent was told, what it understood, or how tired I am.

## Some locks only look like locks

Even when you do use permissions, some of them are weaker than they look.

**The harmless sudo rule.** We once had an automated deploy user that was allowed to run exactly one program as root: `/usr/bin/env`. One small program that prints environment variables. How bad can it be?

```bash
sudo env id -un     # root
```

`env` also runs other programs, so permission to run `env` as root is permission to run anything as root. In fairness, we knew. It was written down as an accepted risk, and we removed it a week later. But if you saw that line in a config file on a busy day, would you stop at it?

The same goes for the `docker` group. It doesn't say "root" anywhere, but anyone in it can start a container with the whole disk mounted.

**The read-only setting.** PostgreSQL lets you make a user read-only by default:

```sql
ALTER ROLE app SET default_transaction_read_only = on;
```

I tried this on a test database, with a user that also had permission to delete rows. The first delete was refused. Lovely. Then, as the same user:

```sql
SET default_transaction_read_only = off;
DELETE FROM customers;
-- DELETE 1
```

It's a default, and the user can change it. It's good protection against accidents. What really stops a delete is never granting `DELETE` in the first place.

So now I ask one question about every lock: **can the one being locked in open it?**

## What an agent that only looks should get

For PostgreSQL, a separate user with the built-in monitoring role:

```sql
CREATE ROLE auditor LOGIN;
GRANT pg_monitor TO auditor;
```

It can see connections, locks, settings and replication. When I asked it for a customer table, the answer was `permission denied for table customers`. I didn't have to ask nicely.

For Linux, a normal user, plus a short list of exact commands it may run as root:

```
auditor ALL=(root) NOPASSWD: /usr/sbin/iptables -S, /usr/sbin/sshd -T
```

Exact commands, with their arguments and no wildcards. Anything else asks for a password the agent doesn't have.

Most platforms have something ready-made. Proxmox has a role called `PVEAuditor`. Kubernetes has `view`, which leaves out Secrets. The big clouds all have a viewer role of some kind.

Then comes the step that's easy to skip: **try to break it.** Log in as that user and change something.

```bash
ssh auditor@server 'touch /etc/write-test'
# touch: cannot touch '/etc/write-test': Permission denied
```

That error message is the most reassuring thing you'll read all day. If you haven't seen it, you don't have a read-only user. You have a user you believe is read-only.

## What about passwords?

pol's notes only hold the name of a credential. The value is fetched inside the command that needs it, so it doesn't get pasted into the chat or saved in the notes. Where pol writes output into a report, it also masks anything that looks like a password.

That's worth doing, and it has the same kind of limit. Masking only catches the shapes it knows. And an agent that can use a key has the power of that key, whether or not it ever sees the value. Hiding the root password from an agent that's logged in as root doesn't achieve very much.

So the question that matters is what the key can open.

## The room the agent works in

A read-only login limits what the agent can do on the server. It says nothing about the machine the agent is running on.

If that's your laptop, the agent may be sitting next to your SSH keys, your cloud logins and a Docker socket. You gave it the read-only key, but the root key is in the same folder.

So there are two separate questions:

| | Question | Example |
| --- | --- | --- |
| **The login** | What can this key open? | A database user that can't write |
| **The room** | What else is within reach? | A container with only that one key, no Docker socket, and network access to only the servers it needs |

You want both. A good login in a messy room can be walked around, and a tidy room doesn't help much if the one key in it is root.

pol only helps with the first one. It isn't a sandbox, and my agent still works in the messy room.

## My own homework

You may have noticed I haven't said I fixed the audit user on those servers. As I write this, it's still an open item in the report, with a priority and everything.

I knew the principle. It's even in [The Tao of pol]({% post_url 2026-12-16-the-tao-of-pol %}): put the lock where the power is. I wrote it down, and then used the root key because it was there and it worked.

That's how it usually goes, I think. Nobody decides to give an AI agent root. It's just the key that was already on the laptop.

## Try it

Pick one server your agent already works on and do these in order:

1. Check who it logs in as. `whoami` is enough.
2. If the answer is `root`, make a second user that can only read.
3. Try to change something as that user, and make sure it fails.
4. Use that user for anything that's only looking. Keep the powerful one for changes you approve yourself.

Keep writing good prompts too. They're how you tell the agent what you want.

Just don't count on them for the things that must never happen.
