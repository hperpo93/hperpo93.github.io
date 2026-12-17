---
layout: post
series: pol
part: 5
title: "A Finding Without Its Command Is a Rumour"
date: 2026-12-17 11:20:18 +0800
description: "How to get an AI agent's server audit into a shape you can check, repeat and argue with."
image:
  path: /assets/social/a-finding-without-its-command-is-a-rumour.png
  width: 1200
  height: 630
  alt: "A Finding Without Its Command Is a Rumour"
---

*Making an AI agent's audit something you can check.*

Ask an AI agent to audit a server and you'll get a lovely report. Headings, severities, a summary at the top. Somewhere in the middle it says:

> **HIGH:** The root disk is nearly full.

How does it know?

Maybe it ran `df` and read the number. Maybe it ran `df` on a different server. Maybe it saw a warning in a log from last month. The sentence looks the same in all three cases, and it looks just as confident.

If a colleague told me that, I'd ask them to show me. An agent should get the same question.

## A chat log isn't evidence

You could say the proof is in the session. Everything the agent ran is in there somewhere.

It is, in the way that a receipt is somewhere in the car.

Agents like to work in big scripts: log in, run fifteen checks, trim the output, print a summary. It's quick, and it's fine for getting an answer. But you can't rerun one check out of the middle of it, and you can't tell at a glance that nothing in there changes anything.

So keeping a log isn't enough. The work has to be done in a way that somebody else can repeat.

## What a finding needs

I want five things with every finding:

| Part | Example |
| --- | --- |
| What's wrong | Root disk is nearly full on `db-01` |
| How bad | HIGH |
| The command | `ssh db-01 df -h /` |
| What came back | `/dev/sda2 100G 94G 6G 94% /` |
| Seen or worked out? | Seen |

And one command per check. It's slower and less clever, and it means any line in the report can be copied, pasted and run by a tired human.

Two more lists belong in every report:

- **What was checked and is fine.** Otherwise you can't tell "the backups are fine" from "nobody looked at the backups".
- **What couldn't be checked, and why.** No access, no permission, wrong network. This is usually the most honest part of the report.

## Real command, real output, wrong answer

You might think that settles it. If there's a command and an output, the finding must be true.

Say the agent pings a server and nothing answers. It writes down "server is down", with the command and the output. All real.

But maybe the server blocks ping. Maybe it has a new address, and the agent has carefully proved that nobody lives at a house you moved out of.

That's why the last row in the table matters. "No answer from this address" is what the agent **saw**. "The server is down" is what it **worked out**. Those are two different claims, and only the first one has evidence.

With the command in the report, someone can look at the address and say "hang on, that's the old one". Without it, someone drives to the data centre to repair a healthy machine.

Evidence doesn't make a finding true. It makes it possible to find out that it's false.

## Let the tool do the nagging

You can put all of this in the agent's instructions, and you should. It'll work most of the time, and less often with smaller, faster models, which tend to skip the boring parts. So do I, to be fair.

If you need it every time, move the rule out of the prompt and into whatever sits around the agent:

- The agent hands over the finding, the command and the output. **The tool builds the table.**
- During an audit, loops and scripts against a server are **refused before they run**.
- An agent that stops with the report unfinished gets **sent back** to finish it.
- The list of commands comes from what was **actually run**, not from what the agent says it ran.

That's how I do it in pol, my own setup for working with agents. None of it is clever. It's a form with required fields, and people have been using those on each other for centuries.

## Running it again

This is where the extra work pays off. Next month you don't need a new audit to know if the disk got better. You take the command from the report, run it, and compare.

Two tips if you plan to do that:

- **Keep clocks and counters out of the check.** If the command also prints the time, the output will be different every time you run it. Technically correct, and no use to anyone.
- **Only repeat commands that look.** A command that changes something isn't safe to run twice, and an old report can contain both kinds.

## Watch what ends up in the output

Command output can contain secrets. A log line or a config file may have a password in it, and now it's in a report that gets emailed around.

Keep the full output somewhere private, put only the lines that matter in the report, and mask anything that looks like a credential. Masking only knows the common shapes, so read the report before you share it.

## Try it

Add this to whatever instructions your agent reads:

> For every finding, give me the exact command you ran and the output that shows it. Run one command per check, with no scripts or loops. Say whether you observed it or inferred it. Also list what you checked and found fine, and what you couldn't check.

Then take one finding from the report and run the command yourself.

If you see the same thing, you have a finding. If you can't work out what to run, you have a rumour with good formatting.
