---
title: "sudo -n fails instead of waiting"
date: 2026-12-17 15:10:00 +0800
description: "In scripts and over SSH, use sudo -n so a missing permission fails straight away instead of hanging on a password prompt."
---

When `sudo` needs a password and there's nobody to type it, it waits. Over SSH, in a script or under an AI agent, that looks like a command that hangs forever.

`sudo -n` means non-interactive. If a password would be needed, it fails straight away:

```
$ sudo -n journalctl -u nginx
sudo: a password is required
```

That's much better. You know at once which command isn't allowed, and you can decide whether to grant it, instead of wondering why the job is stuck.

`sudo -l` lists what you're allowed to run. The lines marked `NOPASSWD` are the ones that will work with `-n`.
