---
layout: default
---

**Notes on running real servers with AI agents.**

I look after infrastructure: databases, hypervisors, containers, networks and deployments. I solve problems, break things, and occasionally figure out why something that worked yesterday doesn't work today.

Lately an AI agent does a lot of that work beside me. I'm interested in how to make that safe and useful: what it should know before it starts, what it should never see, and how I can check its work afterwards.

It comes down to three things:

- **Context.** Tell the agent what's true before it starts: the servers, the rules, the decisions already made. [Why]({% post_url 2026-12-16-why-i-built-pol %}).
- **Control.** Give it only the access the job needs, enforced by its login, not by its prompt. [Why]({% post_url 2026-12-17-a-prompt-is-not-a-permission-boundary %}).
- **Evidence.** Every finding comes with the command behind it, so I can check it without the agent. [Why]({% post_url 2026-12-17-a-finding-without-its-command-is-a-rumour %}).

**A confident answer is not the same as a verified result.**

This is where I write about the journey: as a worker, a sysadmin, a DevOps person, a frustrated dev and, lately, a vibecoder, which is exactly why I care so much about checking the work. Whatever else I learn the hard way goes here too.

Every morning, my AI agent had forgotten everything we fixed the day before. [So I built it a notebook]({% post_url 2026-12-16-why-i-built-pol %}). It's called pol. The tool is still a personal project, but the ideas and examples are all published here, so you can build your own without it. The principles behind it are in [The Tao of pol]({% post_url 2026-12-16-the-tao-of-pol %}), and the whole story is [a series you can read in order](/pol/).

Along the way my agent and I kept the procedures worth repeating, on [Skills](/skills/), and the small lessons that bit us, in [Notes](/notes/).

## A few things I believe

- [Asking costs ten seconds. The wrong machine costs a lot more.]({% post_url 2026-12-17-never-guess-a-host %})
- [A procedure nobody has run is a theory.]({% post_url 2026-12-17-let-the-work-write-the-runbook %})
- [Redundancy is three things that can't fail for the same reason.]({% post_url 2026-12-17-one-host-held-the-front-door %})
