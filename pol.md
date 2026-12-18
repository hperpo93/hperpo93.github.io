---
layout: series
series: pol
title: "pol: Giving My AI Agent a Notebook"
permalink: /pol/
description: "A series about pol, the Personal Operations Layer: how I gave my AI agent a notebook so it stops guessing my servers and forgetting yesterday, and what I learned along the way."
---

*Start here.*

I look after servers, and lately an AI agent does a lot of that work beside me. It's quick and clever, and it goes wrong in the same three ways every time: it guesses what it doesn't know, it sees things it shouldn't, and it forgets everything the moment the session ends.

**pol**, the Personal Operations Layer, is what I built about that. It's not a new agent. It's a notebook: a folder of plain files the agent reads before it starts, with the rules about what it may touch, and the habit of writing down what it found, and how, before it stops.

This series is how it came about and what I learned building it. Each part stands on its own, but they make the most sense in order:

- **The first two parts are the why**: the problem, and the principles that came out of it.
- **The next few are about trust**: never guessing a server, putting the real limits in the login instead of the prompt, and keeping the command behind every finding.
- **After that, it's about the notes themselves**: why plain files, where good procedures come from, and why the folders come last.
- **The last part is how to start your own**, by hand, with an example of every file.

**Where pol stands.** pol is a personal project, and the tool itself isn't published: it's still being developed, and I'm the only one using it. Everything you need to use the ideas is here, though. The principles and examples are in this series, [Part 9]({% post_url 2026-12-17-start-your-own-pol %}) shows how to set up the same thing by hand, the procedures it collected along the way are on the [Skills]({{ "/skills/" | relative_url }}) page, and the small lessons are in [Notes]({{ "/notes/" | relative_url }}).
