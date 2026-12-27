# Design

## Context

The 17.0.5-rootless container bypasses image configuration. The bootstrap
Jsonnet imports `config/app.ini` and `scripts/start.sh`. Startup renders
`/run/forgejo/app.ini` in memory and checks six keys against the retained
identity. The single replica uses Recreate and automatic Reloader discovery.

## Goals / Non-Goals

Make mail optional at startup and independently revocable. Preserve identity
checks, loopback isolation and private defaults. Exclude inbound mail, new
accounts, DNS changes and changes to the platform's credential checks.

## Decisions

- **Require TLS.** The pinned native SMTP sender falls back to plaintext
  if STARTTLS is absent. Use the sendmail interface with an executable
  ConfigMap adapter and the image's curl (`--ssl-reqd`, standard CA checks,
  `smtp.mail.me.com:587`). Preserve CRLF. Read the login and password from
  a mode 0600 curl file in memory. Enable `ENABLE_NOTIFY_MAIL` and
  `REGISTER_EMAIL_CONFIRM` only with mail; keep registration disabled and
  preserve private access, offline mode and installer lock.
- **Separate delivery.** Map concealed `forgejo_mail/login`, `forgejo_mail/from`
  and `forgejo_mail/password` from Homelab via `onepassword-store` every six
  hours to `selfhosted/forgejo-mail-credentials` with a same-named ExternalSecret.
  Adding fields to `forgejo-credentials` would couple rotation to enrollment.
  Keep the mapping in `stages/` until provisioned. Platform inventory reads
  every ExternalSecret in `manifests/`. Missing active fields can fail
  preflight, refresh and handoff even if Git is healthy. Withdraw the mapping
  through Git before cold recovery if unavailable. Never bypass these checks.
- **Gate at startup.** Use a default-off switch and an optional read-only
  Secret volume separate from `/keys`. Enable the mount only for production
  serving. Remove it for holds and private checks since `operator/enroll.py`
  derives its pod from the held values. Keep the verifier unchanged. Check
  mode and drill status before any mail read, independent of the switch.
- **Render safely.** Start each run with mail and notifications off. After
  identity verification, snapshot all three fields from one projected version
  in memory. Reject unreadable, blank, multiline or INI-unsafe values and
  malformed addresses. Use a tested literal encoding and atomic replacement
  under umask 077. Avoid raw secret substitution, exported values, command
  arguments and tracing. On failure retain the disabled configuration and
  warn without values. Never probe SMTP on startup or in health checks.
- **Control restarts.** Limit Reloader to the existing bootstrap and mode
  ConfigMaps and server Secret. Mail changes must not recycle the sole pod.
  Apply fresh mail settings through a reviewed pod-template revision after
  checking ESO delivery. Allow for a brief planned Recreate interruption.

## Risks / Trade-offs

- A running process can retain old credentials after Secret loss. Monitor ESO
  status and revoke at Apple for immediate withdrawal. Deletion alone is insufficient.
- Private issue text can reach iCloud and recipients. Review recipients and
  queued work before release, particularly after a restore. Use disposable
  content and keep addresses, links, tokens and raw diagnostics out of PRs.
- ESO Ready proves neither sender authorization nor delivery. Check actual
  receipt and sender alignment before relying on mail.

## Migration Plan

1. Privately confirm iCloud Mail, two-factor authentication, the full login
   and permission to send from the chosen address. For a custom domain,
   verify the address in iCloud. Generate a dedicated app-specific password
   and save the three fields together. Never use the Apple account password.
2. Merge the mapping first with mail off. From the deployed revision run
   `task secrets:refresh` and verify fresh Ready status and populated keys
   without printing values. Leave mail off if any prerequisite fails.
3. Enable the mount and switch by PR. Check health, private Git and disabled
   signup. Send an admin test, trigger a watched issue event and verify a
   controlled secondary address. Check inbox receipt, From, authentication
   headers and private links. Remove fixtures.
4. For rotation, overlap passwords, update the item, refresh, roll the pod
   and repeat delivery checks before revoking the old password.
5. For rollback, disable mail and its mount by PR, verify health, Git and
   no submission, then move the mapping back to `stages/` before retiring
   the item and revoking the password. Preserve the PVC, keys and runner.
