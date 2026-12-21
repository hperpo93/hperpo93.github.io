---
layout: post
title: "I Built a Control Plane Nobody Called, Then Parked It"
date: 2026-12-21 22:32:25 +0800
description: "I built a service to send each user to the nearest region. There was one region, and no client that could ask. Parking it was the right call. Building it first was not."
image:
  path: /assets/social/parked-control-plane.png
  width: 1200
  height: 630
  alt: "I Built a Control Plane Nobody Called, Then Parked It"
---

I built a service to solve a problem. Then I parked it, and I think that was the right call. Here is the problem, what I built, and why it did not fit.

## The problem

One of the systems I work on ran in a single region. Users far from that region pay the full round trip on every request.

The obvious answer is more regions. But more regions raises a second question: how does each user's app find a near, healthy one?

## What I designed

I did not want a router in the request path. A router in one region means a far user crosses the ocean to reach the router, and then may cross again. It is also a new single point of failure for every request. So the design was:

- A small control service publishes a list of regions and whether each is healthy.
- The app reads the list, tests each region from where the user is, and picks the nearest healthy one.
- Requests go straight to that region. The control service only gives directions.

```mermaid
flowchart TB
    CP["Control service<br/>(list of regions)"]
    APP["Client app"]
    A["Region A<br/>(the only one)"]
    B["Region B<br/>(planned)"]

    APP -- "requests go direct,<br/>one fixed address" --> A
    CP -. "list: never fetched" .-> APP
    APP -. "would test and pick<br/>the nearest" .-> B
    A -. "health: never sent" .-> CP
```

*Solid lines are what ran. Dotted lines are what I designed and never used.*

I rejected geographic DNS as the main mechanism, because it steers by where the DNS resolver is, not where the user is. I turned down a managed global load balancer too, because it puts a third party in the path of every request.

So I built the control service, tested it and deployed it. Along the way I wrote a decision record for each choice. I am glad I did, because that is what made the next part easy to explain.

## What I had to admit

**The client could not use it.** The app had one backend address in a setting, and nothing in it could read a list of regions. This was not a discovery. I had read the client before I built the server, and I had even written down what it would need. I built the server first anyway.

**Nobody called it.** I looked at the service's log. Apart from my own testing, there was no sign of anyone using it. There couldn't be: no client had the code.

**The network was a small part of the wait.** I timed one request from end to end. The network trip to our server was about 4% of the wait before the first response. The other 96% was the work done after the request arrived. A closer region shortens the trip, not the work.

The part I was shortening was the small part.

That is one run, from one place. I said so in the write-up, and I rated my confidence medium, not high. But it pointed the same way as the other two.

## Why I parked it

It was a good tool for a problem I did not have yet. Its real strength is changing where everyone goes, at once, from one place, without releasing a new client. That matters when you have many regions and need to empty one. I had one region, and a client with one address.

It also had a running cost. The list expires on purpose, so that nobody trusts an old one, which means someone has to keep publishing it. That is a fair price for something people use. It is a bad price for something nobody calls.

So I wrote a new decision record that replaces the old ones:

1. **Park it.** Keep the code, build nothing more.
2. **Measure first.** Run a test copy in a far region, point one nearby user at it, and compare.
3. **If a far region helps, put the regions behind one global address.**

Step 3 is close to what I had turned down at the start. What changed is what I was optimising for. The first design was built around the client choosing the best region. The new one is built around the client that already exists, which knows how to use one address and needs no new code.

The drawbacks are still real. One address does not promise the nearest healthy region. That depends on the routing behind it, and I have not chosen that yet.

I also wrote down what would bring the service back, such as having enough regions that I need to move people between them quickly. If that happens, I pick the work up where I left it.

## What I took from it

- **Build the side that calls before the side that answers.** Knowing the client isn't ready is not the same as acting on it.
- **Time the whole request before you shorten one part.**
- **Put the "measure first" gate before the first thing you build.** My plan had one. It guarded the second region, and the control service sat in an earlier phase, so it went ahead without it.
- **Replacing a decision is not deleting it.** The old records are still there, with the reason they were replaced. So is the code.

As I write this, the measurement in step 2 is still on my list.
