---
layout: default
---

**Notes on running real servers with AI agents.**

I look after infrastructure: databases, hypervisors, containers, networks and deployments. I solve problems, break things, and occasionally figure out why something that worked yesterday doesn't work today.

Lately an AI agent does a lot of that work beside me. I'm interested in how to make that safe and useful: what it should know before it starts, what it should never see, and how I can check its work afterwards.

**A confident answer is not the same as a verified result.**

This is where I write about the journey: as a worker, a sysadmin, a DevOps person, a frustrated dev and, lately, a vibecoder. Some random thoughts will get in too.

I'm building [pol]({% post_url 2026-12-16-why-i-built-pol %}), a Personal Operations Layer. It's my own setup for now, and I plan to share it later. The principles behind it are in [The Tao of pol]({% post_url 2026-12-16-the-tao-of-pol %}).

## A few things I believe

- Automation should make things more predictable, not more mysterious.
- Documentation is part of the system, not an afterthought.
- Sometimes the simplest tool is the one worth keeping.

## Recent writing

<ul class="posts">
{% for post in site.posts limit:5 %}  <li><a href="{{ post.url }}">{{ post.title }}</a><time datetime="{{ post.date | date_to_xmlschema }}">{{ post.date | date: "%B %-d, %Y" }}</time></li>
{% endfor %}</ul>
