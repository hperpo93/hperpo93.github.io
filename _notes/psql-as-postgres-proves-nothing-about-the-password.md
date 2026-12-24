---
title: "psql as postgres proves nothing about the password"
date: 2026-12-24 00:05:00 +0800
description: "sudo -iu postgres psql logs in over the Unix socket without a password, so it works whatever the password is. Test the way the real client connects."
---

When something can't log in to PostgreSQL, the first check most of us reach for is this:

```bash
sudo -iu postgres psql -c "SELECT 1"
```

It works, so the password must be fine. It isn't. That command never used a password.

It connects through the Unix socket, and a standard install has this line in `pg_hba.conf`:

```
local   all   postgres   peer
```

`peer` means "you're the `postgres` Linux user, so you're the `postgres` database user." No password is asked for. The command succeeds whether the password is right, wrong or was changed an hour ago.

This bit me with Patroni. Its log says `password authentication failed`, and this check says everything is fine. Both are true. Patroni connects over TCP with the password in its config, and that no longer matched the one in the database. ([The full fix is here.]({{ "/skills/patroni-password-mismatch/" | relative_url }}))

**Test the way the real client connects.** Over TCP, as the same user, and let it ask for the password so it never lands in your shell history:

```bash
psql -h 127.0.0.1 -U postgres -d postgres -W -c "SELECT 1"     # or the address the client really uses
```

And check that the TCP line for that address really asks for a password, and isn't `trust`:

```bash
sudo -iu postgres psql -XAtc "SELECT type, address, user_name, auth_method FROM pg_hba_file_rules WHERE type LIKE 'host%'"
```

If the line that matches says `trust`, this test proves nothing either.
