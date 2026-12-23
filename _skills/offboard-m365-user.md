---
title: "Offboard a Microsoft 365 User Without Losing Their Mail"
date: 2026-12-17 15:30:00 +0800
description: "Someone leaves. Block their sign-in and stop paying for their licence, without starting the 30-day countdown that deletes their mailbox. The order matters."
status: "Used on real servers"
---

*Convert first, check, and only then remove the licence.*

This skill was written straight after a real offboarding, while the steps were still fresh.

**This one changes things.** It's also the one where doing the steps in the wrong order loses data, so read it all first.

## The problem

Someone leaves. You need to stop them signing in and stop paying for their licence. But their mailbox, often years of history that the team still needs, has to survive.

The order is everything. Remove the licence from a mailbox that's still a *user* mailbox, and you start a 30-day countdown to its deletion. Convert it to a *shared* mailbox first, and it keeps its mail without a licence, within some limits (below).

This covers the person's account and their Exchange Online mailbox. OneDrive, Teams, the groups they own and their app registrations are separate decisions, listed in step 6.

## Before you change anything

Read only. Run all of it first, and keep the output.

1. **The account**, in a Microsoft Graph PowerShell session (`Connect-MgGraph`). Is it enabled, how many licences, and what's its object id?

   ```powershell
   Get-MgUser -UserId <UPN> -Property Id,AccountEnabled,AssignedLicenses |
     Select-Object Id, AccountEnabled, @{ n = 'Licences'; e = { $_.AssignedLicenses.Count } }
   ```

2. **The mailbox**, in an Exchange Online PowerShell session (`Connect-ExchangeOnline`). Is it already shared? How big? Any archive or hold?

   ```powershell
   $m  = Get-Mailbox <UPN>
   $st = Get-MailboxStatistics $m.ExchangeGuid.ToString()
   [pscustomobject]@{ Type = $m.RecipientTypeDetails; Created = $m.WhenMailboxCreated; Guid = $m.ExchangeGuid
     Items = $st.ItemCount; Size = $st.TotalItemSize; Archive = $m.ArchiveStatus; LitigationHold = $m.LitigationHoldEnabled }
   Get-Mailbox <UPN> | Format-List InPlaceHolds,ComplianceTagHoldApplied,DelayHoldApplied,RetentionHoldEnabled,ForwardingAddress,ForwardingSmtpAddress
   Get-MailboxPermission <UPN> | Where-Object { $_.User -ne "NT AUTHORITY\SELF" } | Format-Table User,AccessRights
   ```

3. **Decide, and write the decisions down.** They're your record of what was done and why.
   - **Converting to shared** is only safe without a licence if the mailbox is **under 50 GB**, has **no archive** and has **no hold** (litigation hold, or a retention or eDiscovery hold in `InPlaceHolds`). Otherwise it keeps a licence, or the mail gets exported first.
   - **Who needs access**, with Full Access or Send As? A shared mailbox nobody can open is as good as deleted.
   - **How long to keep it**, according to HR or legal, before anything is deleted.

4. **If someone already "made a shared mailbox" for this person,** compare `WhenMailboxCreated`, the item count and the `Guid`. A recent mailbox with almost no items is a new, empty one. The real history is still in the user mailbox, and converting *that* one is what keeps it.

## The steps

1. **Block sign-in** and end their existing sessions:

   ```powershell
   Update-MgUser -UserId <UPN> -AccountEnabled:$false
   Revoke-MgUserSignInSession -UserId <UPN>
   ```

2. **Convert the mailbox to shared.** This happens in place: the history, the folders and the object id all stay.

   ```powershell
   Set-Mailbox <UPN> -Type Shared
   ```

   Wait a few minutes, then run the mailbox check again. `Type` must say `SharedMailbox`.

3. **Give access** to whoever needs it:

   ```powershell
   Add-MailboxPermission <UPN> -User <DELEGATE> -AccessRights FullAccess -AutoMapping $true
   Add-RecipientPermission <UPN> -Trustee <DELEGATE> -AccessRights SendAs -Confirm:$false
   ```

4. **Check mail still arrives.** The folder statistics' newest-item date is often blank, so use a message trace instead:

   ```powershell
   Get-MessageTraceV2 -RecipientAddress <UPN> -StartDate (Get-Date).AddDays(-2) -EndDate (Get-Date) | Select-Object -First 10 Received,Status
   ```

5. **Only now, remove the licences**, after steps 2 to 4 have checked out. **Don't** delete the user.

   ```powershell
   Set-MgUserLicense -UserId <UPN> -AddLicenses @() -RemoveLicenses @('<SKU_ID>')
   ```

6. **Hand over everything that isn't the mailbox:** OneDrive content (how long to keep it, and a manager's access), Teams and group ownership, app registrations they own, registered devices, and a forwarding rule or auto-reply if wanted.

## Check it worked

- The mailbox check again: `Type` is `SharedMailbox`, `Items` is about what it was, and `Guid` hasn't changed.
- The account check again: disabled, **0 licences**, and the **same object id** as before. Nothing was deleted.
- The delegate can open the mailbox, and the message trace shows `Delivered` for recent mail.

## Undoing it

- **Licence removed too early:** assign it again, now. A mailbox that lost its licence while still a user mailbox can be recovered within about 30 days. Don't wait.
- **Account disabled by mistake:** enable it again.
- **Conversion regretted:** `Set-Mailbox <UPN> -Type Regular`. It needs a licence assigned first.

## Gotchas

- **Licence first is the one mistake that loses mail.** Convert, check, then remove the licence.
- **Never delete the user before converting.** Deleting an account that still has a user mailbox starts the same deletion clock.
- **The 50 GB limit is real.** A shared mailbox over 50 GB, or with an archive or a hold, needs a licence. Check before you promise anyone it's free.
- **Graph can't tell a leaver from a shared mailbox.** Both look like disabled accounts with an email address. Only Exchange knows the difference (`Get-Mailbox -RecipientTypeDetails SharedMailbox`), so counting shared mailboxes from Graph counts every leaver too.
- **A blank newest-item date proves nothing.** Use the message trace.
- **A mailbox nobody can open** passes every check above. Give someone access (step 3) before you call it done.
