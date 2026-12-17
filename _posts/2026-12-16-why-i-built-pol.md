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

- If a host isn't in the address book, the agent stops and asks. It doesn't invent one.
- The notebook never stores passwords, only credential references. The actual value is retrieved when a command needs it.
- Each company has its own context, so a session for one company isn't handed another company's information.
- When work ends, the agent updates the bookmark so the next session knows where to pick things up.

I chose plain files on purpose. I can read them without running anything, search them, compare changes in Git, and fix them by hand.

If I stopped using pol tomorrow, I'd still have the notebook.

And because the knowledge belongs to me rather than a particular chat product, I can change agents without having to rebuild everything they need to know.

## How the recipes get written

Skills are the recipes in that notebook. They tell the agent how to do a job, step by step.

It's tempting to sit down and write fifty of them on day one. I don't recommend it. A recipe written before you've done the work comes from memory, so it's wrong in exactly the places that matter. You usually find out at the worst possible moment.

The good ones come out of real work.

One day, a database node stopped reporting properly because its password had been changed in one place and not in another. We worked out the cause, fixed it, and then met the same problem on other servers. By then it wasn't an incident anymore. It was a procedure.

So it became a skill. When a harder version turned up, where the whole cluster was left without a leader, the fix for that went into the same page.

That's the pattern I follow now:

1. **Do the work.** Solve the real problem and keep the report.
2. **Notice the repeat.** Once is a story. If it took several attempts, or it keeps coming back, it's worth writing down.
3. **Let the agent draft it.** It was there for the whole thing, including the parts that didn't work. It proposes the skill, and I decide whether it's worth keeping.
4. **Take the names out.** Real servers become placeholders such as `<DB_HOST>`, so the same recipe works for every company and gives nothing away about any of them.
5. **Keep the scars.** Each skill says when to use it, what to check first, the steps, how to know it worked, how to undo it, and what went wrong last time. That last part is often the most valuable.

The agent doesn't read every recipe each time. It sees a short list with one line about each, and opens the one it needs.

There's also a cleaner. One of pol's roles is called **anti-holmes**. Sherlock Holmes is famous for starting with a theory and working down to the evidence. This one goes the other way. It reads everything I've written, notices when the same procedure exists in two or three places, and suggests turning them into one. It can suggest, but it doesn't delete. Sometimes there's a good reason a copy exists, and only a person knows it.

I don't plan the categories in advance either. They come from what has gathered.

So the notebook isn't something I finished and handed over. It gets better because the work keeps happening.

## Then I wanted to see its work

Later, I realized I was missing something else.

A hosting provider once reported that one of our servers was attacking other machines. I asked an agent to investigate. It audited the server and found the cause: a compromised container.

It was the right answer, but I still felt blind.

I had the conclusion, but no reliable way to understand how the agent reached it. I couldn't easily check the commands it had run, inspect the original output, or repeat the investigation later.

That bothered me more than I expected.

So I introduced another rule: every finding must include the command that produced it and the output that came back.

For example:

| Severity | Finding                          | Evidence               |
| -------- | -------------------------------- | ---------------------- |
| HIGH     | Disk is nearly full on `db-01` | `df -h /` → `94%` |

Now I can run the same check next month, without the agent, and see for myself whether anything has changed.

The agent can help interpret the results, but the underlying evidence should never depend on trusting its interpretation.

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

And it isn't a security boundary by itself. For infrastructure access, I rely on actual permission boundaries, not instructions in a prompt. An agent that only needs to inspect a system gets credentials that cannot modify it.

Most importantly, pol still depends on the quality of its notebook.

An outdated runbook can make an agent confidently wrong. A missing host entry can leave it without the context it needs.

I'd rather have ten pages I trust than a hundred pages I don't.

## Why I'm writing this down

I built pol for myself, one annoyance at a time.

But I don't think these problems are unique to me. If you manage real infrastructure with an AI agent beside you, you've probably explained the same server twice this week. You've probably corrected an assumption, repeated an old decision, or wondered whether the agent actually ran the command it claims to have run.

You don't need pol to start doing something about it.

Open a private Git repository. Write down your servers, your rules, the decisions you've made, and where you stopped yesterday.

Ask your agent to read those notes before starting work and update them before finishing. Require evidence behind its findings. Give it only the permissions it actually needs.

Start small. Let the structure grow out of the work.

That's the idea behind pol. The principles I ended up with are written down separately, in [The Tao of pol]({% post_url 2026-12-16-the-tao-of-pol %}).

I don't want a smarter agent that I have to trust more. I want an agent whose context I can inspect, whose permissions I can control, and whose work I can verify.

Tomorrow morning, it shouldn't have to meet me all over again.
