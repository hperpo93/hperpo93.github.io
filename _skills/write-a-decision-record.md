---
title: "Write a Decision Record So Nobody Argues It Again"
date: 2026-12-23 00:05:00 +0800
description: "A short file that says what was decided, what lost, why, and how to check it. When to write one, when an agent must stop and propose one, and why you replace a decision instead of editing it."
status: "Working practice"
---

*Six months later, nobody remembers why. So it gets argued again, usually worse.*

A decision gets made in a meeting or a chat thread, and the reasons stay in someone's head. Later, someone new looks at it, thinks it's obviously wrong, and starts the argument again from scratch, without the constraints that made it right at the time.

A decision record (an ADR, for "architecture decision record") is a short file that stops that. My notebook has 27 of them, and every session starts with their titles, with an instruction not to quietly contradict one. An agent that knows an option was already rejected, and why, doesn't suggest it again.

**This one changes nothing.** It's a text file.

## When to write one

When a choice was really argued over, closes off other options, or will look wrong to someone who wasn't there.

**Don't** write one for obvious choices, or ones that are easy to undo. A record for every decision means nobody reads any of them.

## When to stop and propose one

Some decisions get made by accident, halfway through other work. An agent fixing one thing adds a proxy "just for now", and a year later everything depends on it.

So my agents have a short list. Before a change that would do any of these, they stop, say so, and propose a decision record first:

- **Add a service, a dependency or a tool** that something shared will rely on: a new database, a queue, a proxy, an agent on every host.
- **Contradict or work around an accepted decision.** Propose replacing it instead. Never quietly do the other thing.
- **Pick between options whose trade-offs aren't obvious**, where someone who wasn't there would ask why.
- **Be expensive to undo**: where data lives, how the network is laid out, what runs where, who can reach what.
- **Need a long explanation** in a config comment, a commit message or a handoff note. That "why" belongs in a record.

That one change waits until I've decided. The proposed record is how I see what I'm deciding. The rest of the task carries on.

I took the idea of a list like this from [another ADR skill](https://github.com/skillrecordings/adr-skill) written for coding agents. Theirs is about new dependencies and code patterns. Mine is the same idea for servers.

## First, check it isn't already decided

```bash
ls decisions/
grep -ril "<topic>" decisions/
```

Check your handoff notes too. A decision may be mentioned there and never written up.

## Write it

One file per decision, numbered: `decisions/ADR-0007-size-the-pool-for-the-fleet.md`. The title is the decision, as a statement.

At the top, a few fields:

```yaml
---
id: ADR-0007
status: proposed          # then accepted, and one day superseded
last_reviewed: 2026-12-23
owners: [DBA]             # who answers for it
evidence: []              # incidents, measurements, links it rests on
supersedes: []            # an earlier ADR this replaces
---
```

Then five sections:

```markdown
## Context
What forced a decision. The constraints that were real at the time.
This is the part that ages, and the part future readers need most.

## Decision
What was chosen, stated plainly.

## Alternatives considered
Each option, and why it lost. A record that lists only the winner is a
press release, not a decision record.

## Consequences
What this costs. What it rules out. What would make it worth revisiting.

## Verification
How to tell the decision is actually in place: a command and the output
it should give, or a check someone can repeat.
```

**Verification isn't "we agreed".** It's something a later session, or a later you, can run. "All apps go through the proxy pair" can be checked by looking at where DNS points. A decision nobody can check drifts quietly, and the record goes on saying it's true. If nothing can be checked yet, say what will be, and when.

Set `status: accepted` when the people involved have agreed, and fill in `evidence` with what it rests on.

**A decision isn't a fact.** "Reads are 80% of our traffic" is something you believe because of evidence, and it changes when the evidence does. I keep those as separate records, called conclusions, each with a confidence level. A decision can point to one.

Link the new record from wherever people actually look: the project's notes, the handoff, the README.

## Never edit an old one

A decision that gets reversed gets a **new** record. Put the old id in the new one's `supersedes:`, and set the old one to `status: superseded`.

Don't delete it and don't rewrite it. The old reasoning is the point. Someone reading it later can see what changed, not only what's true today.

## Gotchas

- **"Alternatives considered" is the section people skip, and the one that matters most.** Without it, a future reader can't tell whether their obvious alternative was already rejected for a good reason.
- **Write the context as it was then**, not as it is now. Constraints that have since gone away still explain the decision.
- **A decision needs a review now and then.** My notebook flags any accepted record that hasn't been reviewed for 180 days. Some are still right. Some quietly aren't.
- **Superseding is normal.** Pretending a decision is still current when it isn't is the real failure.
