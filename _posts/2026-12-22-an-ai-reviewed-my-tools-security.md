---
layout: post
title: "An AI Reviewed My Tool's Security. I Checked Its Work."
date: 2026-12-22 23:15:57 +0800
description: "Another AI found nine security risks in pol. I checked each one against the code. Five were already handled. The other four needed a closer look."
image:
  path: /assets/social/an-ai-reviewed-my-tools-security.png
  width: 1200
  height: 630
  alt: "An AI Reviewed My Tool's Security. I Checked Its Work."
---

*What I did with an AI's security review, besides nodding.*

I gave another AI one of my posts about [pol]({% post_url 2026-12-16-why-i-built-pol %}), the plain-text notebook I keep for my agents, and asked it to pick holes: security, out-of-date facts, and keeping one company's notes away from another's.

It came back with nine risks. Each one had a confident title and a "Hardening" paragraph. It read like a consultant's report, and it was very easy to agree with.

That's the problem with a good-looking review. It's a list of claims, and I hadn't checked any of them yet.

## Sort it, don't swallow it

So I took the review to the code, one point at a time, and put each one in one of three piles:

- **Already handled.** The code does this, and I can point to the line.
- **Real gap.** The code doesn't, and it should.
- **Wrong.** It describes a tool I didn't build.

Here's how the nine came out:

| The review said | What I found |
| --- | --- |
| Rules in a prompt are only a request | Already handled. My own docs open with "it is not a sandbox", and the real limit is a [login that can only read]({% post_url 2026-12-17-a-prompt-is-not-a-permission-boundary %}) |
| Command output leaks secrets into git | Already handled. Every saved output goes through a filter that masks passwords and tokens, and full outputs never go in the notebook |
| Old fixes turn into stale rules | Already handled. A decision is never edited, only replaced by a newer one that says why |
| The notes from the last session grow forever | Already handled. They have a cap, and finished items get moved to an archive |
| Shared skills leak real host names | Already handled. The checker refuses a real address in a skill |
| Text from a server can give the agent orders | **Half handled.** More on this below |
| The notebook says an old address with total confidence | **Real gap** |
| Every company's notes live in one repo | **Real gap** |
| Every session shares one machine's keys and logins | **Real gap** |

Five handled, one halfway, three real. I fixed the old addresses and the half-handled one, and wrote down the two that are about keeping companies apart.

Nothing in the "wrong" pile as such, but the review did assume one thing that wasn't true: that the agent updates its own rules and nobody reads them. Its closing advice was to run pol as "a structured, human-reviewed ledger." That's the design. The review just didn't know which parts were already reviewed and which weren't.

## The best point: a notebook is believed

The whole idea of pol is that the agent [doesn't guess a host]({% post_url 2026-12-17-never-guess-a-host %}). It looks it up.

The review put it better than I had: that's exactly what makes an old entry dangerous. After a failover, the primary database is somewhere else. The notebook still says the old address, and the agent goes there, sure of itself, because the notebook told it to.

My notebook had addresses and roles, and no date on any of them.

So now each host can carry `checked:`, the day somebody confirmed its address and role on the machine itself. If a host has no date, or the date is more than 30 days old, the agent is told at the start of the session: confirm it before you change anything there, and stop if it doesn't match.

The date doesn't make an entry true. A host can move five minutes after someone checked it. What the date does is tell the agent which hosts nobody has looked at lately, and those get confirmed before a change. Thirty days is my guess at how often things move here, not a rule of nature.

I ran it on my real notebook. It flagged every host I have. Fair enough.

## The half-handled one: rules nobody wrote

pol already treats what it fetches as data. Search results come back labelled "not instructions", and so does knowledge loaded from other repos.

But the agent also writes files. Skills, the shared rules, the notes on how each company works. Those get loaded into every session after this one, as rules.

An agent that just read a log line written by a stranger can put that text into a skill. If I approve without reading, it isn't a bad answer that goes away when the chat ends. It's a rule from then on.

The fix is small and boring on purpose. At the end of a turn, pol tells me once which of those files changed and haven't been committed. One command shows me the diff. It doesn't block anything. It just makes sure I see it before git keeps it for good.

It's a notice, not a lock. I still have to read it. But "I didn't know it changed" is no longer an option.

## The two I wrote down instead

The last two gaps are true, and I didn't fix them.

Every company's notes sit in one private repo, and every session runs on the same machine with the same SSH keys. pol keeps one company's notes out of another's *prompt*. It doesn't keep them out of reach.

Fixing that properly means a separate repo, user account or container per company. That's worth doing when a contract says so. Until then, the honest move is to say it plainly where someone will read it, so I added it to the security notes as a known limit.

A limit that's written down can at least be found before it matters.

## What I'd tell you

1. **Treat an AI review as a list of claims.** Check each one against the code before you agree with it.
2. **Use three piles.** Handled, real, wrong. The sorting is the useful part.
3. **Don't fix everything.** Nine points turned into two small fixes and two written-down limits. That's a better result than nine half-done changes.
4. **Write down what you won't fix.** It still counts.

The review was good. It was more useful once I'd checked it.
