---
layout: post
series: pol
part: 7
title: "Let the Work Write the Runbook"
date: 2026-12-17 11:26:18 +0800
description: "The procedures I trust came out of real incidents. The ones I wrote in advance are still waiting for their first day at work."
image:
  path: /assets/social/let-the-work-write-the-runbook.png
  width: 1200
  height: 630
  alt: "Let the Work Write the Runbook"
---

*Why the best procedures come from bad days.*

One day in October I felt productive. I sat down with an AI agent and we wrote nine procedures in one go. Replacing a failed disk. Upgrading a Kubernetes node. Moving a container to other storage. They're tidy, with checks at the start and a rollback at the end. I was very pleased with us.

For this post, I went and looked at how often they've been used.

Not one of the nine is linked to a single report. A few get a mention in a plan, which is where procedures go to feel important.

I've since written, on this very blog, that I [don't recommend doing this]({% post_url 2026-12-16-why-i-built-pol %}). I would like it noted that I was speaking from experience.

## What does get used

I keep 34 of these procedures in pol, my setup for working with AI agents. I call them skills. An incident report can link to the skills it used, so I could count:

| | Skills |
| --- | --- |
| Linked to at least one report | 9 |
| Never linked to a report | 25 |

The most used one is the checklist for auditing a Linux server, with 23 reports. It isn't clever. It gets used because I audit a lot of Linux servers.

Next comes one about a database password that doesn't match. I'd never have thought to write that one in advance. I didn't plan it at all. It came from a bad day, and that day is why it's good.

## Things you can't know in advance

The problem goes like this. A database cluster is managed by a tool that logs in to each database to check its health. Somebody changes the database password and doesn't tell the tool. Nothing happens. Then, hours or weeks later, something restarts, the tool tries to log in again, and it can't.

If I'd written that procedure at my desk, it would have said: check the password, fix the password, reload. Sensible. Here's what the real day added:

**The obvious check lies.** You log in on the server, run a quick query as the database admin, and it works. So the password is fine? No. Logging in locally doesn't use the password at all. That check passes whatever the password is.

**The obvious fix doesn't work.** You change the setting and ask the tool to reload. But to reload, it needs the database connection, which is the thing that's broken.

**The quick restart makes it worse.** Restarting the tool also stops the database under it. You have to pause the cluster first.

**The good signs mean nothing.** The replicas are still copying data happily, so the passwords must be okay? They use a different user.

None of that is in the version I'd have written from memory, and I wouldn't have known it was missing. It would have looked complete. I'd have found out at the worst possible time, with a confident document in my hand.

With an agent it's worse, because an agent follows a confident document much faster than I do.

## How the work turns into a procedure

1. **An incident.** Fix it, and keep the report, with the commands and what came back.
2. **A note.** If it only happened once, it stays in the report. Most things do.
3. **A skill.** When it comes back, or when the first time hurt enough, the agent drafts the procedure from the reports. It works from what was really run, including the attempts that failed.
4. **A better skill.** The next time, something is different. That goes into the same page, not into a new one.

I decide at step 3. The agent would happily turn everything into a skill. It has no shelf to keep tidy.

## What goes in it

Every skill has the same few parts:

| Part | What it answers |
| --- | --- |
| When to use it | Is this really my problem? |
| Before you start | What must be true first, and what breaks if I'm wrong? |
| Steps | What do I run? |
| How to know it worked | What should I see? |
| How to undo it | What if it didn't? |
| What went wrong last time | What will try to fool me? |

If you only have the energy for one of them, write the last one. The steps can often be found in the documentation. The part about the check that lies can't.

There's one more rule: no real server names. The page says `<PRIMARY>` or `<DB_HOST>`, and the agent takes the real name from the list for the company we're working on. That way a lesson from one place can help another without carrying anyone's details along. It also removes the temptation to paste a command that's aimed at last year's server.

## The exceptions

I don't want to oversell this. Some things you must write before you need them. You can't learn how to restore a backup by waiting until you have to.

For those, I'd say: write it early, and then make the work happen on purpose. Restore the backup onto a spare machine. Do the failover on a quiet Tuesday. Follow the page exactly, and write down every place where it was wrong.

A procedure nobody has run is a theory. A rehearsal is the cheapest bad day you can buy.

## So do I delete the nine?

I was about to. Then I remembered the last time I cleaned up by counting.

I once removed one of pol's tools because I'd only started it three times. Soon after, I had to bring it back. Its job was finding notes I'd written twice, which is something you need rarely and miss badly. The count told me how often I used it. It didn't tell me what it was for.

A procedure for a failed disk is a bit like that. I don't want it to be popular.

So the nine can stay, but I shouldn't trust them the same way. They need a line at the top that says what they are: *written in advance, not yet proven, check every step.* An agent should know the difference between a page that has been through it and a page that has only been to meetings.

## Try it

Next time you fix something that took more than one attempt, don't close the terminal yet. Ask your agent:

> Write down how we fixed this so someone else could do it. Include what we tried that didn't work, and any check that looked fine but wasn't. Replace real server names with placeholders.

Read it while you still remember. Correct it. Save it.

It takes ten minutes, and you've already paid for it with the last three hours.
