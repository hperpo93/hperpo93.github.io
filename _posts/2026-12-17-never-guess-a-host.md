---
layout: post
series: pol
part: 3
title: "Never Guess a Host"
date: 2026-12-17 10:11:08 +0800
description: "Why an AI agent needs one place that says which servers exist, and what it should do when a name isn't there."
image:
  path: /assets/social/never-guess-a-host.png
  width: 1200
  height: 630
  alt: "Never Guess a Host"
---

*Why my AI agent has to stop and ask when it doesn't know a server.*

Say you have two hypervisors, `node01` and `node02`. What is the third one called?

You said `node03`. So would any AI agent, and so would I.

I look after a cluster where that's the wrong answer. I've changed the names here, but the third machine is called something like `nod03`. One letter is missing. As far as I know nobody planned it, and it will probably outlive us all.

A person gets caught by that once, swears, and remembers. An agent starts fresh every morning, so it can get caught every day.

In this case you'd be lucky, because `node03` doesn't exist and the command just fails. The bad day is when the guess does exist.

## Why agents guess

I don't think the agent is being careless. Filling in what's likely is how it works, and most of the time that's why it's useful. If I forget a flag, it knows the flag.

But flags are public knowledge. My server names aren't. No amount of training can tell a model what somebody typed into an installer three years ago.

What makes it hard to catch is that a guessed hostname looks exactly like a real one. It doesn't come with a question mark. It's sitting there in a perfectly good command, waiting for me to press Enter.

## The address book

So in [pol]({% post_url 2026-12-16-why-i-built-pol %}), my own setup for working with agents, every host lives in a plain text file I call the vault. It looks like this:

```yaml
hosts:
  db-01:
    ip: 10.20.0.21
    user: postgres
    role: postgres-primary
    credential: vault:db-prod-key
    notes: primary as of last check, always verify before writes

  db-02:
    ip: 10.20.0.22
    user: postgres
    role: postgres-replica
```

The credential is only a name. The password is never in the file.

The agent gets this before it starts working, together with three rules:

1. **Use the hosts in the file.** Look in the project's list first, then the company's.
2. **If a host isn't there, stop and ask.** Don't work it out from the pattern. `-01` existing doesn't mean `-02` does.
3. **Never touch another company's hosts.** A normal session only gets the list for the company I'm working on.

The third one matters because everybody names things the same way. I'm fairly sure every company on earth has a `db-01`. If an agent has two of them in its head, sooner or later it'll pick the wrong one.

## What stopping looks like

Here's a made-up example. I type:

> Check replication lag on db-03.

There's no `db-03` in the file. What I don't want is for the agent to notice that `db-01` ends in `.21` and `db-02` ends in `.22`, and go knocking on `.23`. What I want is this:

> `db-03` isn't in the vault. I can see `db-01` and `db-02`. Is it a new server, or did you mean one of those?

Now I have three possible answers:

| What happened | What I do |
| --- | --- |
| I made a typo | Correct it and carry on |
| It's a new server | Add it to the file first, then carry on |
| It was removed months ago | Find out why I still think it exists |

The question costs me ten seconds. It's also how the file stays up to date, because every "that's not in the vault" is either my mistake or a missing line.

## The address book can be wrong too

I'd love to end there, but my own notes have let me down as well.

**A typo.** During an audit of a mail server, the agent pointed out that the domain in my file was one letter short. The real one ended in an "s". Mine had no DNS records at all. So the file that exists to prevent wrong names had a wrong name in it. My file, my problem.

**Two machines, one address.** Another audit found a production database and a throwaway test container using the same IP. The database had a fixed address inside the range that DHCP was handing out, and it looks like DHCP eventually did. Even with the right address written down, you couldn't be sure which one would answer.

**A role that moved.** My file says `db-01` is the primary. After a failover, it isn't. That's why the note says "as of last check".

So the file tells the agent which machines exist. It can't promise what they're doing right now. Before anything that changes a server, I want the agent to ask the machine itself:

```bash
hostname
ip -4 addr
psql -c "select pg_is_in_recovery();"   # f = primary, t = replica
```

And if you use SSH aliases, check where the alias really goes. This prints the address without connecting:

```bash
ssh -G db-01 | grep '^hostname '
```

## This is a rule, not a lock

I should be honest about what this does and doesn't do.

"Stop and ask" is an instruction. The agent reads it and normally follows it, but nothing in pol physically blocks a command because the hostname isn't in the file. It makes a wrong guess much less likely. It doesn't make it impossible.

What limits the damage is access. If the agent's login can only read, a wrong guess means it read the wrong log. That's embarrassing, and I can live with it. If the login is root everywhere, then a polite sentence in a text file is all that stands between a guess and a restart.

That deserves its own post, so I wrote one: [A Prompt Is Not a Permission Boundary]({% post_url 2026-12-17-a-prompt-is-not-a-permission-boundary %}).

## Try it

You don't need my tool for this. Make a `hosts.yaml` with the servers you touch most: name, address, user, what it's for. No passwords. Then put this in whatever instructions your agent reads:

> Only use hosts listed in `hosts.yaml`. If a host isn't there, stop and ask me. Never guess a name, a number or an address from a pattern. Before changing anything, confirm you're on the right machine.

Then test it. Ask about a server that doesn't exist and see what happens.

If it asks you a question, good. If it starts checking the replication lag on a machine you just invented, you've learned something too.
