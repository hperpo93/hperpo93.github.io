---
title: "Certificates Not Renewing Although the Cron Job Exists"
date: 2026-12-17 15:25:00 +0800
description: "When acme.sh runs every day and renews nothing, it's usually looking in the wrong home. How to find the right one, renew, and fix it so it stays fixed."
status: "Used on real servers"
---

*The cron job runs every day. It renews nothing. Nobody notices until the certificate expires.*

This one was written after we found certificate renewal had quietly stopped on three of four mail servers, all with the same fault from one configuration template. Two separate audit reports each proposed it, so it became a skill.

**This one changes things**, but only a little, and it starts with a backup.

## The problem

A certificate is about to expire, even though a daily `acme.sh --cron` job exists.

The usual cause: the certificates were issued into one acme.sh home (say `/root/.acme.sh`), but the cron job runs with `--home` pointing at another (say `/opt/acme.sh`), which has the acme.sh code but no account and no certificates. So `--cron` checks an empty home, finds nothing to renew, and says nothing. Every day. Until the certificates run out.

A quieter fault often travels with it: the stored reload command only reloads the web server. So even when renewal works, the mail services (Postfix, Dovecot) keep serving the old certificate until someone restarts them.

## Before you change anything

Read only. Don't renew anything until you know which home holds the certificates.

1. How long is left, **as the world sees it**, on each port that uses the certificate (web, IMAPS, SMTPS):

   ```bash
   echo | openssl s_client -connect <HOST>:443 -servername <DOMAIN> 2>/dev/null | openssl x509 -noout -enddate
   echo | openssl s_client -connect <HOST>:993 -servername <DOMAIN> 2>/dev/null | openssl x509 -noout -enddate
   ```

2. What the cron job runs, and which acme.sh homes exist:

   ```bash
   crontab -l | grep -i acme
   ls -d /root/.acme.sh /opt/acme.sh 2>/dev/null
   ```

3. Which home actually holds the certificates. The cron's home will list nothing. The right one lists every domain with its renewal date:

   ```bash
   <ACME_BIN> --list --home <ACME_HOME_IN_CRON>
   <ACME_BIN> --list --home <ACME_HOME_WITH_CERTS>
   ```

4. Is the cron line written by configuration management, such as an Ansible template? If so, a fix by hand gets overwritten on the next run, and renewal breaks again. You'll need to fix the template too (step 6).

5. How the certificate was issued. Read `<DOMAIN>.conf` in the home that holds it: webroot or nginx mode, ECC or RSA (ECC certificates live in `<DOMAIN>_ecc` and need `--ecc`), and the stored reload command.

## The fix

1. **Take a snapshot first**: the live certificate folder and the crontab, in a dated folder, so everything below can be undone.

   ```bash
   mkdir -p <BACKUP_DIR> && cp -a /etc/letsencrypt/live <BACKUP_DIR>/ && crontab -l > <BACKUP_DIR>/crontab.txt
   ```

2. **Renew from the home that holds the certificates.** It's the same job the cron should have been doing all along:

   ```bash
   <ACME_BIN> --cron --home <ACME_HOME_WITH_CERTS>
   ```

   If a certificate isn't due yet but you want it renewed anyway, use `--renew -d <DOMAIN> --ecc --force`. Mind Let's Encrypt's rate limits if you force a lot of domains.

3. **Check the key file's owner and permissions didn't change.** Mail services often read the key as a particular group. Put back what it was before.

4. **Fix the stored reload command** so *every* service using the certificate picks it up. Use the install paths the certificate already has (read them from the domain's `.conf`, don't invent new ones). Usually that means reloading the web server *and* restarting Postfix and Dovecot.

5. **Fix the cron line** to use `--home <ACME_HOME_WITH_CERTS>`. Remove any duplicate or old acme line left by an earlier template.

6. **Fix the source** of the wrong cron line, the Ansible template or whatever wrote it. Otherwise the next run undoes step 5.

7. **Check every other server built from the same template**, with `--list` under the cron's home, as in step 3 above. The same fault is usually on all of them, and the next one to expire is the urgent one.

## Check it worked

- The expiry date moved forward **on every port** the server uses. Repeat the `openssl s_client` lines for 443, 993, 465, 587, or whatever it serves. What's on the wire is the truth, not the file on disk.
- `<ACME_BIN> --list --home <ACME_HOME_WITH_CERTS>` shows the new renewal date, and `crontab -l` shows the corrected home, once.
- Running `<ACME_BIN> --cron --home <ACME_HOME_WITH_CERTS>` again now says the certificates aren't due yet, instead of finding nothing at all.
- The configuration template produces the corrected cron line when you run it in check mode.

## Undoing it

Renewal only replaced certificates that were about to expire, so there's little to undo. To put things back, restore the snapshot's `/etc/letsencrypt/live` entries and the crontab (`crontab <BACKUP_DIR>/crontab.txt`), and the old reload command. Then restart the services that use the certificate.

## Gotchas

- **An empty `--list` is the giveaway.** An acme.sh home with the code but no certificates listed doesn't mean "no certificates". It means the wrong home.
- **Reload isn't restart for mail.** A web server reload picks up a new certificate. Postfix and Dovecot usually need a restart. Check what the stored reload command really does.
- **nginx mode and webroot mode both exist in the wild.** Keep whichever the certificate was issued with.
- **ECC naming.** `<DOMAIN>_ecc` folders and `--ecc` go together. Renewing without it can look for the wrong entry.
- **Leftovers.** Certificates for domains that moved away make `--cron` noisy or make it fail. Back them up and remove them, as a separate cleanup, not in the middle of the fix.
- **Two cron lines.** An old wrong line and a new right one can live side by side. Remove the wrong one, so the next person doesn't "fix" the right one.
- **One server, many domains.** Renew and check every one, not just the first.
