---
layout: post
series: pol
part: 8
title: "Don't Draw the Folders First"
date: 2026-12-17 14:38:05 +0800
description: "Most notes systems start with a tree of folders, drawn on the day you know least. Here's the other way round: do the work first, and let the categories come from what you wrote."
image:
  path: /assets/social/dont-draw-the-folders-first.png
  width: 1200
  height: 630
  alt: "Don't Draw the Folders First"
---

*Why my notes have a curator called anti-holmes.*

Every notes system I've ever started began the same way. A fresh folder, a cup of coffee, and a tree:

```
notes/
├── linux/
├── databases/
├── network/
├── security/
└── misc/
```

Six months later, `misc/` is the biggest folder. Half of `linux/` is really about databases. And there's a note about a certificate that expired on a mail server, which belongs in four folders, so I put it in none of them and it sits on my desktop.

The tree was wrong, and it wasn't anybody's fault. I drew it on the day I knew least about what I'd be writing.

## It's guessing again

[I don't let my AI agent guess a hostname]({% post_url 2026-12-17-never-guess-a-host %}). If a server isn't in the notes, it stops and asks. A plausible guess is how the wrong machine gets restarted.

Drawing the folders first is the same mistake, made about your own knowledge. It's a guess about what you'll learn, made before you've learned it. Then you spend your days forcing things into it.

Sherlock Holmes worked from the theory down to the evidence. He was very good at it, and also fictional. With notes, I'd rather go the other way: start from what was actually written, and work up to the categories.

So that's the name of the part of pol that does it: **anti-holmes**.

## Write it where it happened

The first half is just a habit. When a piece of work goes well enough to repeat, the steps become a skill, in a flat folder, one per procedure:

```
skills/
├── audit-linux-server/SKILL.md
├── pg-failover/SKILL.md
├── zfs-disk-replace/SKILL.md
└── ...
```

No groups. No `databases/`. Just the thing, named for what it does, written [from a real job]({% post_url 2026-12-17-let-the-work-write-the-runbook %}) rather than in advance.

Each skill says what it is in a couple of lines at the top:

```yaml
name: mssql-ag-ha-stack
genus: database
species: mssql
also_in: [infrastructure]
```

`genus` is the broad kind, `species` the narrower one, and `also_in` admits that some things honestly belong in two places. The certificate note gets to live in one file and still show up under both mail and security.

Nothing stores the tree. pol reads those lines and prints it when I ask:

```
audit/
  linux/
    audit-linux-server
      used in 2026-12-16-...
database/
  postgresql/
    pg-failover
    patroni-password-mismatch
```

Because the tree is built from the files every time, it can't drift away from them. I had a stored index once. It drifted. It always does.

## Then, now and then, look at what gathered

The second half is a session whose only job is to read every skill and ask: *what is this really, and where else have I written it?*

That's anti-holmes. It does a few things nobody else does:

| It | Because |
| --- | --- |
| **Reads every client's notes**, the only role that does | A procedure rewritten for three companies is invisible from inside any one of them |
| **Names groups from the content** | Names that come from the content still fit when the content grows |
| **Turns copies into one skill with placeholders** | Three runbooks drift apart. One skill doesn't |
| **Looks for contradictions** | Two clients doing it differently is normal. Doing it differently *for the same reason* means one is wrong |
| **Points at what fits nowhere** | It's either badly written or the first of something new. Both are worth knowing |
| **Proposes, never deletes** | It sees patterns, not why a copy was kept. I know that |

It also never touches a server. Reading everything is already a lot of reach. It doesn't get to act as well.

## What it found in mine

I have 34 skills. Grouped from what they say about themselves, they come to 8 broad kinds and 24 narrower ones. Four sit in two groups at once. None of that was planned.

When it last went through them, in October, there were 24. It flagged none as stale or broken. Three cloud audits and two database skills looked like copies, but they overlap without repeating each other. Merging them would be my decision, not a cleanup.

I was slightly disappointed. I'd hoped for a dramatic purge. But a curator that reads everything and says "this is mostly fine, and here's why" is doing its job. The alternative is one that deletes things to look busy.

Reading the tree myself, I still found a smell: two skills have a client's name in their title. A skill is supposed to work anywhere. Those two are really runbooks wearing a skill's clothes, and they're next.

## The time I nearly threw it away

Once, tidying up pol, I went through its parts by how often each had been used. anti-holmes had been started three times in two and a half months, so out it went.

That was wrong. A curator is *meant* to be needed rarely, like a dentist. How often a thing is used doesn't tell you what it's for. It came back, and the lesson went into pol's rules: before removing something, find out why it was made.

## Try it without any of my code

You don't need pol for this. You need a flat folder of procedures, a line at the top of each saying what kind of thing it is, and this, once a month:

```
Read every file in skills/. Group them by what they actually do,
not by their names. Tell me:
- which ones are the same procedure written twice
- which ones contradict each other, and whether for the same reason
- which ones fit nowhere
Propose changes. Don't change anything.
```

Give that session no server access and no passwords. It's there to read.

And if you already have a `misc/` folder, don't feel bad. It's not a failure of tidiness. It's the honest part of the tree, the bit that admits you didn't know yet.
