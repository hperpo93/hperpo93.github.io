---
layout: post
series: pol
part: 1
title: "Every Morning, It Had Never Met Me"
date: 2026-12-16 12:00:00 +0800
description: "Why I built a Personal Operations Layer for working with AI agents."
image:
  path: /assets/social/why-i-built-pol.png
  width: 1200
  height: 630
  alt: "Every Morning, It Had Never Met Me"
---

*Why I built a Personal Operations Layer for working with AI agents.*

I look after servers. Databases, hypervisors, containers, deployments, across more than one company. For a while now, I've been doing a lot of that work with an AI agent beside me, and it's been genuinely useful. It reads logs faster than I do. It knows flags I've forgotten. It can help me work through problems that would otherwise take hours.

But every morning, it had never met me.

I'd open a new chat and start again. This is the database server. No, the other one is staging. We use Liquibase here, not Flyway. Don't touch that node; we're halfway through moving it.

By the time the agent became useful, I'd already typed a page of things I'd explained last week.

That's where **pol** came from. It stands for Personal Operations Layer, and it started as a way to stop repeating myself.

For now, it's the name I gave my own setup. I use it every day, but it isn't public yet. I plan to share it later, once it's ready for someone other than me.

## The things that kept bothering me

Repeating myself was only the first problem. Once I started paying attention, I noticed a few others.

**It guessed.**

If I forgot to mention a hostname, the agent didn't always ask. It filled in something that looked right. In most work, a wrong guess costs you a minute. In infrastructure operations, a hostname that looks right is how you end up restarting the wrong machine.

**It needed passwords, and I didn't want it to have them.**

The easiest way to get something done is to paste a password into the chat. Then it ends up in the transcript, perhaps in the notes, and sometimes in a Git commit.

I know this one well. I once found an active API key sitting in my own Git history for weeks. I knew the rule. Knowing the rule didn't help.

**It mixed up worlds.**

Each company has its own servers, its own rules, and its own way of doing things. What's perfectly normal in one environment might be forbidden in another.

An agent doesn't automatically understand those boundaries. Someone has to establish them, and they need to be enforced rather than left to the agent's memory.

**It reopened old decisions.**

We had already made certain decisions, often for very good reasons. But a new chat didn't know those reasons. It would cheerfully suggest something we'd already ruled out, and I'd find myself arguing the same case all over again.

**It lost the thread.**

Infrastructure work is full of unfinished business: a migration waiting for a maintenance window, a disk that needs replacing, a test nobody has run yet.

When a chat ended, all of that went back to living in my head.

My head is not a particularly reliable place to keep an operations backlog.

## What I tried to believe

For a while, I thought the next model would fix these problems.

Models got better, but none of these problems went away. A smarter agent still doesn't know my servers. It just makes more convincing assumptions.

Then something became obvious.

If a very good engineer joined my team tomorrow, I wouldn't expect them to know any of this either. I'd give them the documentation: here are the machines, here are the rules, here are the decisions we've made and why, and here's where we left off.

I had never properly written those notes for the agent.

To be honest, I hadn't written all of them for myself either.

## So I gave it a notebook

That's really all pol is at its core: a collection of plain-text files and a small tool that puts the right information in front of the agent before it starts working.

The notebook currently has a few different kinds of pages:

| Page                | What it holds                                  | Think of it as         |
| ------------------- | ---------------------------------------------- | ---------------------- |
| Profile             | How we work and the rules we follow            | The inside cover       |
| Vault               | The servers and the names of their credentials | An address book        |
| Skills and runbooks | How to perform specific tasks                  | Recipes                |
| Decisions           | What we chose and why                          | The end of an argument |
| Handoff             | Where we stopped and what comes next           | A bookmark             |

Each of the things that bothered me became a rule.

- If a host isn't in the address book, the agent stops and asks. It doesn't [invent one]({% post_url 2026-12-17-never-guess-a-host %}).
- The notebook never stores passwords, only credential references. The actual value is retrieved when a command needs it.
- Each company has its own context, so a session for one company isn't handed another company's information.
- When work ends, the agent updates the bookmark so the next session knows where to pick things up.

I chose [plain files on purpose]({% post_url 2026-12-17-why-i-chose-files-over-a-database %}). I can read them without running anything, search them, compare changes in Git, and fix them by hand.

If I stopped using pol tomorrow, I'd still have the notebook.

And because the knowledge belongs to me rather than a particular chat product, I can change agents without having to rebuild everything they need to know.

## The recipes come from the work

Skills are the recipes in that notebook: how to do a job, step by step. I don't write them in advance. A recipe written before the work comes from memory, and it's wrong in exactly the places that matter.

Mine come out of real incidents. A fix that keeps coming back becomes a skill, with the real names taken out and the scars left in. How that works is [its own part of this series]({% post_url 2026-12-17-let-the-work-write-the-runbook %}), and so is [how the notebook gets tidied later]({% post_url 2026-12-17-dont-draw-the-folders-first %}), without drawing the folders first.

## Then I wanted to see its work

Later, I noticed something else was missing.

A hosting provider once reported that one of our servers was attacking other machines. An agent audited it and found the cause: a compromised container. It was the right answer, and I still felt blind. I had the conclusion, but not the commands behind it, so I couldn't check it or run it again.

So every finding now carries the command that produced it and the output that came back. [Part 5]({% post_url 2026-12-17-a-finding-without-its-command-is-a-rumour %}) is about why that matters so much.

That changed what pol was becoming.

It started as a way for the agent to know what I know.

It became a way for me to know what the agent did.

Put together, it looks like this:

<picture class="wide">
  <source media="(max-width: 760px)" srcset="/assets/how-pol-works-phone.svg" width="480" height="714">
  <img src="/assets/how-pol-works.svg" width="980" height="570" alt="How pol works, as a loop. pol reads your notebook and tells the agent what it needs. The agent asks to run a command and you say yes or no. It runs on your servers, with the password fetched at that moment. The findings and their commands are saved back into the notebook for the next session.">
</picture>

## What it is not

pol is not an AI agent. It doesn't have its own model, planning loop, or autonomous execution process. It doesn't run infrastructure changes while I sleep.

It isn't a password vault either. It knows which credentials to request, but it doesn't become the permanent home for their values.

And it isn't a security boundary by itself. For infrastructure access, I rely on [actual permission boundaries]({% post_url 2026-12-17-a-prompt-is-not-a-permission-boundary %}), not instructions in a prompt. An agent that only needs to inspect a system gets credentials that cannot modify it.

Most importantly, pol still depends on the quality of its notebook.

An outdated runbook can make an agent confidently wrong. A missing host entry can leave it without the context it needs.

I'd rather have ten pages I trust than a hundred pages I don't.

## Why I'm writing this down

I built pol for myself, one annoyance at a time.

But I don't think these problems are unique to me. If you manage real infrastructure with an AI agent beside you, you've probably explained the same server twice this week. You've probably corrected an assumption, repeated an old decision, or wondered whether the agent actually ran the command it claims to have run.

You don't need pol to start doing something about it.

Open a private Git repository. Write down your servers, your rules, the decisions you've made, and where you stopped yesterday.

Ask your agent to read those notes before starting work and update them before finishing. Require evidence behind its findings. Give it only the permissions it actually needs.

Start small. Let the structure grow out of the work. If you want a head start, [Part 9]({% post_url 2026-12-17-start-your-own-pol %}) has an example layout with a basic version of every file.

That's the idea behind pol. The principles I ended up with are written down separately, in [The Tao of pol]({% post_url 2026-12-16-the-tao-of-pol %}).

I don't want a smarter agent that I have to trust more. I want an agent whose context I can inspect, whose permissions I can control, and whose work I can verify.

Tomorrow morning, it shouldn't have to meet me all over again.
