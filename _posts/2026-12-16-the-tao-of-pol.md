---
layout: post
series: pol
part: 2
title: "The Tao of pol"
date: 2026-12-16 09:00:00 +0800
description: "Twelve principles for working with an AI agent on real machines."
image:
  path: /assets/social/the-tao-of-pol.png
  width: 1200
  height: 630
  alt: "The Tao of pol"
---

*The principles behind my Personal Operations Layer.*

pol is my own setup for working with AI agents on real servers: a folder of plain text files, and a small tool that hands the right ones to the agent. It isn't public yet. These are the rules I ended up with. For the story of how I got here, read [Every Morning, It Had Never Met Me]({% post_url 2026-12-16-why-i-built-pol %}).

## The ground

You run real machines. You ask an agent for help, and it is quick and clever,
and it goes wrong in the same three ways every time.

**It guesses.** Every chat starts from zero. It does not know your hosts, your
versions or what you decided last week, so it fills the gap with something
plausible. A plausible hostname is the fastest way to restart the wrong machine.

**It sees what it should not.** A password is pasted into a prompt, echoed into
a transcript, committed beside the notes. We once found a live API key that had
sat in our git history for weeks. Everybody knew the rule.

**It forgets.** The session ends and leaves a chat log nobody will read. The
next person, or the next agent, starts over.

A smarter model does not cure this. It guesses better, which is worse, because
you stop checking. What was missing was never intelligence. It was a *place*:
between you, your infrastructure and the agent, where what is known is kept,
where the lines are drawn, and where the work leaves its mark.

pol is that place.

## The way

### 1. Write it down once

If you have explained it to a machine twice, it belongs in a file. The agent
reads the file. So can you, and so can whoever comes after you.

### 2. Plain files outlive clever systems

Markdown and YAML, in git. You can read them, search them, compare them and fix
them by hand. If pol disappeared tomorrow, the wiki would still be useful. That
is the test of whether you own your knowledge or rent it. ([More]({% post_url 2026-12-17-why-i-chose-files-over-a-database %}).)

### 3. Never guess a host

A name is in the vault, or the agent stops and asks. The pause is cheap. The
wrong machine is not. ([More]({% post_url 2026-12-17-never-guess-a-host %}).)

### 4. Know what the agent was told

The context is assembled from named files in a fixed order. One command prints
all of it. When an answer is wrong, you can find the line that was wrong or the
line that was missing. A retrieval score gives you nothing to fix.

### 5. A secret is a name until the moment it is used

The wiki says *which* credential. The value appears only inside the command that
needs it, and is masked on the way out. A rule that depends on remembering will
fail, so build it into the tool.

### 6. Look before you touch

The one who looks does not change anything. An auditor who "just restarts it"
has destroyed the evidence, and the reason anyone trusted the audit. Looking
ends in a report. Changing is separate work, and a person says yes to it.

### 7. Put the lock where the power is

A prompt is a request. An allowlist is a seatbelt. The credential is the lock:
if the auditor's login can only read, the auditor can only read, whatever it was
told and whatever it decides. ([More]({% post_url 2026-12-17-a-prompt-is-not-a-permission-boundary %}).)

### 8. Leave state, not a transcript

End every session with where it stopped, what is open and what comes next. Five
true lines are worth more than five thousand lines of chat.

### 9. A finding without its command is a rumour

An answer you can't check is a story. Every finding carries the command that
showed it and what came back, so you can run it again next month, without the
agent, and see for yourself. ([Why]({% post_url 2026-12-17-a-finding-without-its-command-is-a-rumour %}).)

### 10. Small and trusted beats large and clever

A stale runbook makes an agent confidently wrong. Keep the few things that are
true. Delete the rest. ([More]({% post_url 2026-12-17-let-the-work-write-the-runbook %}).)

### 11. Let the order come last

Draw the categories first and you will spend your days forcing things into them.
Do the work, write it down where it happened, and later look at what has
gathered: the same procedure in three places is one skill. ([More]({% post_url 2026-12-17-dont-draw-the-folders-first %}).)

### 12. Use the agent you already have

pol has no model, no loop and no plan of its own. It does not compete with the
agent. It gives the agent somewhere to stand.

## What pol is not

Not an autonomous agent: a person approves. Not a sandbox: see 7. Not a search
engine that decides for you what matters. Not a secrets manager, only the habit
of pointing at one.

## The whole of it, in a breath

> Before: tell it what is true.
> During: let it look, and make it ask.
> After: keep what was learned, and how.

Everything else is convenience.
