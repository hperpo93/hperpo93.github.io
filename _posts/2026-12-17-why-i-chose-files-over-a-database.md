---
layout: post
series: pol
part: 6
title: "Why I Chose Files Over a Database"
date: 2026-12-17 11:23:18 +0800
description: "An AI agent's knowledge base can be a folder of Markdown and YAML in Git. Here's why that works, and where it loses."
image:
  path: /assets/social/why-i-chose-files-over-a-database.png
  width: 1200
  height: 630
  alt: "Why I Chose Files Over a Database"
---

*The case for a folder.*

Read anything about giving an AI agent a memory, and by the second paragraph somebody is setting up a vector database.

I have a folder.

It's Markdown and YAML, in Git. It holds the servers, the rules, the decisions and where the work stopped yesterday. The agent reads it before it starts, and updates it before it finishes.

I'm not against databases. I look after them for a living, which may be exactly why I didn't want another one.

## How much do you really have?

A lot of advice about AI knowledge bases is written for companies with millions of documents. It's good advice, for them.

Now count yours. The notes for running a few dozen servers might come to a few hundred pages. Mine are about 300 files and under 3 MB, which is roughly one photo from my phone.

You can do a lot of things with one photo before you need a platform for it.

## What you get from plain files

**You can read them.** No client, no query, no service that has to be running. When something breaks at 2 a.m., you don't want the instructions for fixing it stored inside the thing that's broken.

**You can see what changed.** When a server moves, this is the whole update:

```diff
   db-01:
-    ip: 10.20.0.21
+    ip: 10.20.0.31
```

Git tells you who changed it, when, and what it said before. Nobody had to design an audit table.

**You can fix them.** When the agent says something wrong, there's usually a line that made it say that. Change the line, and the next session knows better.

**You can leave.** Change the agent, change the tool, change your mind. The folder still works, and every editor on earth can open it.

## How does the agent find anything?

This is the part a vector database is meant to solve. It turns your documents into numbers and finds the pieces closest in meaning to the question. For a huge collection, that's a very good trick.

My worry is about what happens when it misses. Say there's a rule that nobody restarts a certain machine without calling someone first. If the search doesn't bring it back, the agent doesn't know there was a rule. Neither do you, because nothing looks wrong.

So sort the notes by how bad it would be to miss them:

| What | How the agent gets it |
| --- | --- |
| Rules, servers, where the work stopped | Always loaded, every session |
| Procedures, decisions | A menu with one line about each. It opens the one it needs |
| Everything else, like old reports | Word search, when it goes looking |

Nothing important depends on a search being lucky. And because it's all files, you can print exactly what the agent was given. That's the first thing to look at when it says something strange.

The menu works better than it sounds. With a few dozen procedures, the agent can read every line and choose for itself, so there's no need to build something clever that chooses for it.

## There is a database. Don't tell anyone

Word search over a few hundred files is nicer with an index, and mine is SQLite.

But it's built from the files, it sits outside the folder, and it rebuilds itself when a file changes. I can delete it whenever I like and lose nothing. The files are the truth, and the index is a convenience.

That's the rule I'd keep even if you ignore everything else here. The moment the same fact lives in two places, they start to disagree, and the agent will believe whichever one it reads first.

Use any database you like, as long as you could throw it away on a Friday afternoon.

## Where files lose

It isn't all lovely.

- **Git never forgets.** That's great for history and terrible for secrets. Commit a password once and deleting the line doesn't help, because the old version is still there. You have to change the password. Better still, keep only the *names* of credentials in the files.
- **Search finds words.** If you wrote "failover" and search for "switch to the standby", don't expect much.
- **Questions across files are awkward.** "Which servers haven't been audited since October?" is one line of SQL. With files, it's a small script and some swearing.
- **Nothing stops you from writing nonsense.** A database can refuse a server with no address. A text file will take anything, so you'll want a small checker.
- **It's a small-team thing.** It suits one person, or a few who are comfortable with Git. Fifty people editing at once would be a different story.

## When I'd change my mind

If the notes grew so large that word search kept failing, I'd add a search that understands meaning. It would sit next to the files, built from them, and I'd want it to show which file each answer came from.

I'd still keep the folder.

## Try it

Before you set up anything, make a private Git repository with three files: your servers, your rules, and where you stopped. Tell your agent to read them first.

Use it for a month. Then look at what the agent got wrong, and ask whether a better search would have helped, or whether you'd just never written it down.

My money is on the second one.
