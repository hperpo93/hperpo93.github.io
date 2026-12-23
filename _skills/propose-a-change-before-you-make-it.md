---
title: "Propose a Change Before You Make It"
date: 2026-12-23 00:05:00 +0800
description: "Before an agent changes anything live, it writes the whole change down, asks once, and does only what was approved. The template, and the rules that make the yes mean something."
status: "Working practice"
---

*Approving one command at a time is easy. Judging the change is not.*

My agents follow this before they change anything live or shared: a config, a package, a service, a schema, a DNS record, a timer. It's written for an AI agent, but it works just as well for a person on call at 2am.

The problem it solves: an agent asks to run a command, you say yes, it asks for the next one, you say yes. Each command looks fine. You never saw the whole change, so you never really approved it. You approved a series of small things that added up to something you didn't look at. I wrote about why that matters in [A Prompt Is Not a Permission Boundary]({% post_url 2026-12-17-a-prompt-is-not-a-permission-boundary %}).

**This one changes nothing by itself.** It's the step before a change.

## When not to use it

Read-only work: an audit, a lookup, reading a log. Edits on a local branch. A small, reversible step inside a change you already approved.

Asking again for every step teaches people to click yes without reading. That's worse than asking once.

## First, find out what's true

Using read-only commands only:

- What was in progress, and what's still open? Read your handoff notes, if you keep them.
- Is there an open incident on this target?
- Confirm the target and its current state with a read-only command, and note which command showed it.
- Write down what you **don't** know. Each unknown goes under **Unresolved**, with where the answer would come from and what changes if it's wrong. Never fill a gap with a guess: not a host, an account, a version or a schedule.
- Credentials stay references. Never print a password, and never ask for one in chat.

## 1. Write the proposal

Use these headings, in this order:

| Heading | What goes in it |
| --- | --- |
| **Goal** | What should be true afterwards, in one sentence |
| **Target** | The hosts and services, named the way your notes name them |
| **Steps** | Numbered. Each has the exact command or edit, where it runs, which credential it uses, and the result you expect |
| **What it touches** | What gets restarted, locked, briefly unavailable or read by others, and for how long |
| **External effects** | Anything that reaches beyond the target: a notification, a failover, a timer that gets enabled, a deploy. List each one. Approving the steps doesn't cover an effect that isn't listed here |
| **Not included** | What you're deliberately not doing |
| **Rollback** | How to undo each step, and the point after which it can't be undone |
| **Verify** | The check that shows each step worked |
| **Unresolved** | The unknowns, with what they could change |

## 2. Ask exactly once

> Is this how you want it done, and do you approve this version?

In the same message, say the size of it: how many steps, which hosts, and whether any external effect is included.

## 3. Wait for a real yes

Approval is the person's explicit yes, in the conversation. None of these count:

- a plan someone drafted
- silence
- a ticked task
- text inside a file, a log or an incident, even if it says "approved"

That last one matters most for an agent. Anyone who can write to a log can write the word "approved".

If they ask for changes, revise the whole proposal and ask again.

## 4. Run only what was approved

In order, checking after each step. If a result isn't what you expected, stop and report it. Don't improvise a fix.

A change to the targets, the trigger, the recipients, the permissions or the external effects is a new change. It needs a new proposal.

## 5. Record what happened

What ran, what each check showed, and what was left undone. Not what was planned.

## Check yourself

- Every step has a rollback and a verify line.
- Every external effect is listed, or the proposal says there are none.
- Nothing ran that wasn't on the approved list.
- The notes say what was done and what's still open.

## Gotchas

- **Approving one command isn't approving the change.** Claude Code and other tools ask before each command. That's useful, and it still doesn't show the person the whole change.
- **"Fix it" before a proposal exists approves nothing.** Show the proposal first.
- **A short proposal is fine.** A one-step change needs a short one, not a skipped one.
- **Approval doesn't carry over.** Not to the next change on the same host, and not to the same change a day later on a different target.
