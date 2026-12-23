---
title: "Patroni Can't Log In After a Password Change"
date: 2026-12-17 15:20:00 +0800
description: "A Patroni replica stuck at 'lag: unknown', or a whole cluster with no leader, because someone changed the postgres password outside Patroni. How to find it and fix it without printing the password."
status: "Used on real servers"
---

*When `patronictl list` says `lag: unknown` and nobody knows why.*

This skill came out of a real incident in October, which ended up in four reports that day. It was used again in November. A skill that gets used a second time has earned its place.

**This one changes things.** Read it all the way through before you start, and do it on a cluster that doesn't matter first if you can.

## Symptoms

```
| Member | Host        | Role    | State   | TL | Lag in MB |
| pg-2   | 192.0.2.12  | Replica | running |    | unknown   |
```

- The `TL` column is blank for that node.
- `State` may say `running`, because PostgreSQL is up, but the lag stays `unknown`.
- Patroni's log on that node says `password authentication failed` when it connects to its own PostgreSQL.

**The whole-cluster version:** every member shows `Replica` with lag `unknown`, there's no leader, and nobody takes the lock. This happens when the leader's Patroni restarts while every member is already failing to log in. Option A can't run without a primary, so go to Option C.

## The cause

The `postgres` password inside PostgreSQL no longer matches the one in `/etc/patroni/config.yml` (`postgresql.authentication.superuser.password`). Patroni uses that password for its own health checks.

The usual trigger: someone changes the `postgres` password in pgAdmin or with plain SQL, while Patroni is managing the node.

The nasty part is that it **waits**. A running Patroni keeps the connection it already has, so nothing breaks until Patroni restarts: a failover, a reboot, or an automatic restart after unattended upgrades. The symptom can show up hours after the password change, when nobody connects the two.

## Before you change anything

Never print the password. Every check below returns a count or a yes/no.

On the affected node, confirm Patroni is failing to log in:

```bash
sudo journalctl -u patroni --since "-1h" --no-pager | grep -c 'password authentication failed'
```

**Don't** use `sudo -iu postgres psql -c "SELECT 1"` as a check. It logs in over the Unix socket without a password, so it succeeds whatever the password is.

Confirm the password field is set in the config. This prints `set` or `missing`, never the value:

```bash
sudo python3 -c 'import yaml; c = yaml.safe_load(open("/etc/patroni/config.yml")); print("set" if c["postgresql"]["authentication"]["superuser"].get("password") else "missing")'
```

Find the current primary:

```bash
sudo patronictl -c /etc/patroni/config.yml list
```

Save a way back on `<PRIMARY>`. This is the current password *hash*, which is still sensitive, in a file only the postgres user can read:

```bash
sudo -iu postgres bash -c 'umask 077; psql -XAtc "SELECT rolpassword FROM pg_authid WHERE rolname = current_user" > ~/.postgres-verifier.bak'
```

**What else this touches:** anything that logs in as `postgres` with a password. That's Patroni on every node, pgAdmin sessions, and PgBouncer if `postgres` is in its `userlist.txt`. A wrong value breaks Patroni on every node at its next restart.

## Option A: make PostgreSQL match Patroni's config

Use this when the password in Patroni's config is the right one. It needs a primary. If there's no leader, do Option C first.

Run it on `<PRIMARY>`. The script stops if it's on a replica. It reads the password from the config *inside* psql, so it never appears on a command line, in shell history or on screen. It also turns off error-statement logging for the session, so a failure can't write the password into the server log:

```bash
sudo -iu postgres psql -X -v ON_ERROR_STOP=1 <<'SQL'
SET log_min_error_statement = panic;
SELECT pg_is_in_recovery() AS in_recovery \gset
\if :in_recovery
  \echo 'This node is a replica. Run on the primary.'
  \quit
\endif
\set pw `python3 -c 'import yaml; print(yaml.safe_load(open("/etc/patroni/config.yml"))["postgresql"]["authentication"]["superuser"]["password"], end="")'`
ALTER ROLE postgres PASSWORD :'pw';
SQL
```

The postgres OS user needs to be able to read `/etc/patroni/config.yml`.

The change replicates to every node. Patroni reconnects by itself within one `loop_wait` (10 seconds by default). No reload, no restart.

## Option B: make Patroni's config match PostgreSQL

Use this when the *new* password is known and should be kept.

1. Store the new password in your password manager first. Don't pass it as a command-line argument anywhere.
2. Back up the config on **every** node. The backup holds the password, and `-a` keeps the strict file permissions:
   ```bash
   sudo cp -a /etc/patroni/config.yml /etc/patroni/config.yml.bak-$(date +%F)
   ```
3. Edit `/etc/patroni/config.yml` on every node, and change both:
   - `postgresql.authentication.superuser.password`
   - `bootstrap.users.superuser.password`
4. Reload Patroni on each node:
   ```bash
   sudo patronictl -c /etc/patroni/config.yml reload <CLUSTER> <NODE>
   ```
   If Patroni still can't connect, the reload itself fails (see Gotchas). Use the pause, restart, resume steps from Option C instead.

## Option C: no leader, so switch Patroni to the Unix socket first

Use this when no member is primary. Patroni's own connection moves to the Unix socket, where the `local all postgres peer` line in `pg_hba` lets it in without a password. Then a leader can be elected, and Option A can run on it.

Check first, on every node:

```bash
# pg_hba must allow peer login for postgres over the socket
sudo -iu postgres psql -XAtc "SELECT line_number, type, user_name, auth_method FROM pg_hba_file_rules WHERE type = 'local'"
# Note each node's replay position: the most advanced one should win
sudo -iu postgres psql -XAtc "SELECT pg_last_wal_replay_lsn()"
# The failover key should be empty
sudo patronictl -c /etc/patroni/config.yml history | tail -3
```

Then:

1. On **every** node, back up the config, add `use_unix_socket: true` under `postgresql:`, and check the file still parses:
   ```bash
   sudo cp -a /etc/patroni/config.yml /etc/patroni/config.yml.bak-$(date +%F)
   sudoedit /etc/patroni/config.yml
   sudo python3 -c 'import yaml;print(yaml.safe_load(open("/etc/patroni/config.yml"))["postgresql"].get("use_unix_socket"))'   # True
   ```
2. Pause the cluster. This needs no PostgreSQL connection. While paused, stopping Patroni leaves PostgreSQL running:
   ```bash
   sudo patronictl -c /etc/patroni/config.yml pause <CLUSTER> --wait
   sudo patronictl -c /etc/patroni/config.yml list    # "Maintenance mode: on"
   ```
3. Restart Patroni **one node at a time**, the most advanced node last. After each, check the failure count stops growing:
   ```bash
   sudo systemctl restart patroni
   sudo journalctl -u patroni --since -1min --no-pager | grep -c 'password authentication failed'
   ```
4. Resume. This starts the leader election:
   ```bash
   sudo patronictl -c /etc/patroni/config.yml resume <CLUSTER> --wait
   sudo patronictl -c /etc/patroni/config.yml list    # 1 Leader on a new timeline, replicas streaming
   ```
   **This can't be undone:** the promotion starts a new timeline. With no writable primary, that's what you want.
5. Run Option A on the new leader. You still need it: `pg_rewind` and any other network login as `postgres` use the password.

**The risk:** there's no automatic failover while the cluster is paused. If the pause doesn't hold when Patroni stops, PostgreSQL on that node restarts, which is a short outage on that node. That's why it's one node at a time.

**Going back, before step 4:** restore `config.yml.bak-<date>` on each node, restart Patroni while still paused, then resume.

## Check it worked

```bash
sudo patronictl -c /etc/patroni/config.yml list

# Run twice, about 30 seconds apart, on the affected node. The count must not go up.
sudo journalctl -u patroni --since "-10min" --no-pager | grep -c 'password authentication failed'
```

The node should show a number for lag (usually `0`) and `streaming` within 10 to 20 seconds. If it doesn't, read the PostgreSQL log on that node for the current error.

Once it's fixed, delete the saved hash on `<PRIMARY>`:

```bash
sudo -iu postgres rm ~/.postgres-verifier.bak
```

## Undoing it

Option A can only be undone with the hash you saved before starting. On `<PRIMARY>`:

```bash
sudo -iu postgres psql -X -v ON_ERROR_STOP=1 <<'SQL'
SET log_min_error_statement = panic;
\set v `cat ~/.postgres-verifier.bak`
ALTER ROLE postgres PASSWORD :'v';
SQL
```

Without that file, there's no way back. The old password can't be recovered.

Option B: put back the `config.yml.bak-<date>` files on every node and reload Patroni.

## Gotchas

- **`ALTER ROLE` only works on the primary.** On a replica you'll get `cannot execute ALTER ROLE in a read-only transaction`.
- **A failed `ALTER ROLE … PASSWORD '<plaintext>'` is written to the server log in full.** If that happens, treat the password as exposed and change it, and check whether those logs are shipped somewhere else.
- **Never type the password into `psql -c` or an interactive `ALTER ROLE`.** It ends up in `~/.psql_history` or the process list. Use the script above, or `\password postgres`, which hashes it before sending.
- **pgAdmin's password change goes around Patroni.** The config isn't updated, which is how this whole mess starts.
- **pgBackRest is unaffected.** It connects over SSH as the postgres OS user, not with this password.
- **"cluster doesn't have any members"** from `patronictl reload` means you gave it a node name where it wanted the **cluster** name.
- **`patronictl reload` can't apply `use_unix_socket` while Patroni can't connect.** The reload needs a working connection. The log shows `Failed to reload config_file` and `Exceeded retry deadline`. You need a restart. Seen on Patroni 3.2.2.
- **Never restart Patroni on an unpaused cluster to fix this.** It stops PostgreSQL too and breaks replicas that are still streaming. Pause first.
- **Keeping `use_unix_socket: true`** means a future password mismatch won't take the cluster down. `pg_rewind` still needs the password, though.
- **Streaming replicas don't prove the `postgres` password is right.** Replication logs in as a different user.
- **etcd with client certificates looks unhealthy to a bare `etcdctl`.** Pass `--cacert`, `--cert` and `--key` before you decide it's down.
