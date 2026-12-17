---
layout: post
title: "Cameras Without an Open Port"
date: 2026-12-17 22:05:11 +0800
description: "Live video from IP cameras at a remote site, to people and software somewhere else, without opening a single port at the site. A small hub, Tailscale, SRT, and the three things that made the picture worse before it got better."
image:
  path: /assets/social/cameras-without-an-open-port.png
  width: 1200
  height: 630
  alt: "Cameras Without an Open Port"
---

*A hub, some spokes, and a lot of packet loss that wasn't where we thought it was.*

One of the sites I help with has four IP cameras and an edge box next to them. The edge box runs its own software on the video, right there at the site. But the people who need to watch, and some of the software that needs to see the same pictures, are somewhere else entirely.

The usual way to get video out of a site is to forward a port on the site's router to each camera. I didn't want that. IP camera firmware is not something I want on the public internet, and a router at someone else's site is not something I want to depend on.

So we built a small media hub instead.

## The shape: spokes push, the hub serves

```mermaid
flowchart TB
  subgraph SITE["The site: local network, no open ports"]
    CAMS["4 IP cameras<br/>RTSP"] -->|"RTSP, local only"| SPOKE["edge box (spoke)<br/>one publisher per camera"]
  end
  SPOKE ==>|"SRT, outbound only, over Tailscale"| HUB["hub VM: MediaMTX<br/>listens on its Tailscale address only"]
  HUB -->|"RTSP, HLS or SRT<br/>read-only login"| VIEW(["viewers and software<br/>on the tailnet"])
  style HUB stroke:#1d5fd1,stroke-width:3px
```

- **The spoke** is the edge box at the site. It pulls each camera's stream over the local network and pushes it to the hub. Its connections only ever go *out*.
- **The hub** is a small VM running [MediaMTX](https://github.com/bluenviron/mediamtx), a single binary that takes streams in and serves them out over RTSP, HLS and SRT. It listens only on its Tailscale address, not on the internet.
- **Tailscale** joins them, using WireGuard. The site needs no inbound port, no port forwarding and no public address. If the edge box can reach the internet, it can reach the hub.
- **Viewers** are on the same tailnet and read from the hub with a separate, read-only login. They never talk to the cameras.

Those are two separate locks. Being on the tailnet only means you can *reach* the hub. MediaMTX's own logins still decide who may publish a stream and who may watch one. If a laptop on the tailnet is ever lost, it still can't push a fake camera feed or read the streams without those logins.

The part I like most: adding a second site means adding publishers and stream names on a new spoke. The hub doesn't change.

On the spoke, each camera is one systemd unit running ffmpeg, copying the stream without decoding it:

```
ffmpeg -nostdin -rtsp_transport tcp -i "$CAMERA_URL" -c copy -f mpegts \
  "srt://$HUB:8890?streamid=publish:site1_cam1&latency=1000000&maxbw=1000000"
```

`-c copy` means no re-encoding, so it costs almost no CPU, and the picture is exactly what the camera sends. (The `maxbw` and `latency` settings are the story of the next section.) `Restart=always` in the unit means a camera that drops out comes back on its own a few seconds after it returns.

Why SRT between the spoke and the hub? It runs over UDP but re-sends lost packets within a time window you choose. Over a long internet path that's kinder to live video than RTSP over TCP, which stalls the whole stream to wait for one lost packet.

It worked on day one. Then we looked at the numbers.

## Problem 1: the loss wasn't where we thought

The hub reported **3 to 16% packet loss** per camera, with up to 14% of packets dropped for good. That's visible glitches, constantly.

The obvious suspect was the site's uplink. Four cameras' main streams came to about 44 Mbit/s, and that sounded like a lot for a site connection.

So we measured instead of guessing. We stopped the streams for under a minute and ran `iperf3` from the spoke to the hub. The link carried **35 Mbit/s of UDP with 0.09% loss**. The uplink was fine.

The problem, most likely, was *how* we were sending. Nothing paced the publishers, so each big keyframe went out as fast as the local network allowed: a burst at local-network speed squeezed into an internet-speed link. The average was fine. The bursts weren't.

Two SRT settings fixed most of it:

- `maxbw=2500000`: pace the sending at no more than 2.5 MB/s (about 20 Mbit/s) instead of bursting.

Note the units: SRT's `maxbw` is in bytes per second, not bits, and it's a *ceiling* on how fast SRT may send, re-sent packets included. It isn't the video's bitrate. These streams averaged 8 to 13.5 Mbit/s, so a 20 Mbit/s ceiling left room for keyframes and re-sends without letting them burst at full speed. The smaller streams we send today average about 4 Mbit/s, so they get a 1 MB/s (8 Mbit/s) ceiling. Both values were chosen and then checked against the loss numbers, not taken from a formula.
- `latency=1000000`: give SRT a full second to re-send lost packets, instead of half a second.

We tried it on **one camera first** for ten minutes. That camera went to 0.71% loss while the other three stayed at 3 to 4.8%. Then we rolled it out one camera at a time. Nine hours later, all four sat at **0.16 to 0.19% loss**.

One honest caveat: we changed both settings together, so I can't tell you which one did the work.

## Problem 2: sending more than anyone watched

Next we added each camera's 1080p sub-stream next to its full-resolution main stream (4K on two of them), for easier viewing. With eight streams going, loss jumped back to about 7%, and MediaMTX on the hub went to about 150% CPU. The hub had two virtual CPUs.

The fix wasn't a bigger hub. It was sending less. The software at the site reads the cameras directly, so the full-resolution streams didn't need to cross the link at all. We turned the main publishers off and kept the sub-streams:

| | Before | After |
|---|---|---|
| Total bitrate | about 44 Mbit/s | about 10 Mbit/s |
| Loss per stream | about 7% | 0.02 to 0.13% |
| Hub CPU | about 150% | about 85% idle |

The cheapest bandwidth is the stream you don't send.

## Problem 3: the lag that wasn't the link

Someone watching in VLC still saw the picture lag and skip. By now the link from the site was clean, so where was it coming from?

From the other end. The viewer was about 290 ms away from the hub and reading over RTSP, which here was TCP only. Every lost packet stalled the stream while TCP waited, and MediaMTX logged `reader is too slow, discarding frames` 18 times in ten minutes.

Reading the same stream over SRT instead of RTSP worked much better. The lesson was mine to learn: there are two network paths here, the one into the hub and the one out of it, and I'd only been measuring the first.

## Problem 4: we wanted a specific picture

Later we needed the remote streams to match what the software at the site works from: the highest-resolution image, resized to 2560x1440. The cameras' sub-streams can't do 1440p. Only the main stream can, and changing the main stream would change it for everything else that reads it.

So the edge box does it itself. It decodes the main stream, scales it to 2560x1440 and re-encodes it on its own hardware encoder. The box is an NVIDIA Jetson, and that came with three surprises:

1. **ffmpeg's `h264_nvenc` doesn't work there.** It lists the encoder, then fails with `Cannot load libnvidia-encode.so.1`. Desktop and server NVIDIA GPUs encode through the NVENC library, and that's what `h264_nvenc` calls. A Jetson has its own hardware encoder, reached through NVIDIA's Jetson multimedia stack, which GStreamer exposes as `nvv4l2h264enc`. Same company, different hardware path, and the two aren't interchangeable. An encoder showing up in `ffmpeg -encoders` only proves ffmpeg was built with it, not that this machine can run it.
2. **The bitrate setting was about six times off.** The encoder assumed 25 frames a second, and the cameras send 5. Asking for 4 Mbit/s gave 0.73. We now set it by measuring the output, not by trusting the number.
3. **ffmpeg ate my script.** I ran a test script through `bash -s`, and ffmpeg, which reads standard input by default, swallowed the rest of the script as if it were input. Use `-nostdin`. It's in the command above for a reason.

The result: four 1440p streams at about 4 Mbit/s each, using about 17% of one CPU core on the edge box. Each camera now has one command that switches between its main stream, its sub-streams and the 1440p re-encode, with a `--dry-run` that prints the steps without changing anything.

## How it looks today

Before publishing this, I logged in and checked what's actually running, read-only:

| | Today |
|---|---|
| Streams | 4 cameras, all 1440p from the edge box's encoder, about 3.4 to 4.0 Mbit/s each |
| SRT from the site | 0.04 to 0.10% loss, 0.02% dropped, 16 to 19 ms round trip, 1 s latency |
| Edge box | all four publishers running and enabled at boot, `Restart=always`, up 75 days |
| Hub | MediaMTX at about 16% CPU, load 0.14 on its 2 virtual CPUs, up 133 days |
| Exposure | stream ports on the Tailscale address only, the API on localhost only |

The same two-CPU hub that sat at 150% in the second problem now barely notices. Nothing about the hub changed. We just stopped sending it things nobody needed.

## What I'd tell you before you build one

- **Push from the site, don't pull into it.** Outbound-only spokes mean no open ports at the site, no port forwarding, and nothing to change on the hub when you add a site.
- **Bind the hub to the private network only.** Our MediaMTX listens on its Tailscale address. Viewers need the tailnet *and* a read-only login.
- **Keep publishing and watching apart.** Publishers and viewers should never share a login. Ours have one publishing login and one read-only login for all streams. With more sites or more viewers, I'd go further: MediaMTX can limit each login to specific stream names, so one site can only publish its own cameras and a viewer only sees what they need.
- **Measure the link before blaming it.** Five minutes of `iperf3` saved us from paying for a bigger uplink we didn't need.
- **Pace the sender.** Live video is bursty. A link that carries the average can still drop the bursts. With SRT, that's `maxbw` and `latency`.
- **Change one camera first.** A canary on one stream for ten minutes gave a clear before-and-after with the other three as the control group.
- **Send only what someone uses.** Every stream costs bandwidth at the site and CPU at the hub, whether anyone watches or not.
- **Measure both paths.** Into the hub and out of it are different networks with different problems.
- **Keep passwords out of command lines.** A password in an ffmpeg URL shows up in `ps` for every user on the box. Put it in a root-only file the service reads, and rotate it if it has ever been printed.

None of this needed anything exotic. A small VM, an open-source media server, ffmpeg, and a VPN that doesn't need a port. Most of the work was finding out which of our assumptions were wrong, one measurement at a time.
