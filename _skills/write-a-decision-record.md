---
title: "Write a Decision Record So Nobody Argues It Again"
date: 2026-12-23 00:05:00 +0800
description: "A short file that says what was decided, what lost, and why. When to write one, the four sections, and why you replace a decision instead of editing it."
status: "Working practice"
---

*Six months later, nobody remembers why. So it gets argued again, usually worse.*

A decision gets made in a meeting or a chat thread, and the reasons stay in someone's head. Later, someone new looks at it, thinks it's obviously wrong, and starts the argument again from scratch, without the constraints that made it right at the time.

A decision record (an ADR, for "architecture decision record") is a short file that stops that. My notebook has 27 of them, and every session starts with their titles, with an instruction not to quietly contradict one. An agent that knows an option was already rejected, and why, doesn't suggest it again.

**This one changes nothing.** It's a text file.

## When to write one

When a choice was really argued over, closes off other options, or will look wrong to someone who wasn't there.

**Don't** write one for obvious choices, or ones that are easy to undo. A record for every decision means nobody reads any of them.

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

Then four sections:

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
```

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
