---
title: "The docker group is root"
date: 2026-12-17 15:00:00 +0800
description: "Adding a user to the docker group gives them root on the host, in one command."
---

Adding a user to the `docker` group so they can "just run `docker ps`" gives them root on the machine.

Anyone who can talk to the Docker socket can start a container with the host's disk mounted inside it:

```bash
docker run --rm -it -v /:/host alpine chroot /host
```

That's a root shell on the host. No password, no sudo, nothing in the auth log that says "root".

So the docker group is root with extra steps. There's no read-only Docker socket. If someone only needs to look, put a proxy in front of the socket that allows only reads, or give them sudo for a few exact commands like `docker ps`.
