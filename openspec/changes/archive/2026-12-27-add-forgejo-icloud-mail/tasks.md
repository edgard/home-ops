# Tasks

## 1. Confirm Forgejo behavior

- [x] 1.1 Check the 17.0.5 configuration and address verification path against the pinned source. Record the required mailer and service settings in the Forgejo wiki with source links.
- [x] 1.2 Exercise the rootless image with disposable accounts and an isolated SMTP sink. Verify notification and secondary address links, unchanged sign-in, disabled signup and no authentication or submission without trusted STARTTLS.

## 2. Prepare independent delivery

- [x] 2.1 Stage the dedicated ExternalSecret and optional mount. Render with mail off and on to confirm the three field mappings, read-only access, unchanged six-key Secret and no mail volume in held, enrollment, private or verifier pods.
- [x] 2.2 Restrict automatic reloads to existing inputs. Check rendered annotations and rehearse mail Secret removal and replacement without pod recycling or loss of health.
- [x] 2.3 Update `docs/wiki/operations/secrets-maintenance.md` with sender approval, provisioning, inventory impact, refresh, rotation and revocation. Check against `docs/wiki/architecture/secrets.md` and the platform inventory tasks.

## 3. Gate runtime mail

- [x] 3.1 Update `config/app.ini` and `scripts/start.sh` for opt-in production mail. Run `task generate:check` and inspect the bootstrap render for references only.
- [x] 3.2 With synthetic inputs, test enabled and disabled serving, every other mode and drill overrides. Check missing, partial, blank, injection and stale input cases, secret-free output, memory-only staging and refusal of wrong server keys. Retain only a small serial offline credential regression check beyond native coverage.
- [x] 3.3 Update `docs/wiki/apps/selfhosted/forgejo.md` and `docs/wiki/operations/velero-recovery.md` with release, hold, recovery, delivery tests and rollback. Verify the recovery path needs only the original six keys and never contacts SMTP.
- [x] 3.4 Log the wiki revision, check the monthly review rule and run `task test -- validation/test_wiki.py`. For each implementation PR run `task fmt` and `task check` before committing. Review the diff and ignored files, remove temporary fixtures outside the checkout and record results and Wiki review in the PR.

## 4. Commission and verify

Archive evidence: [#713](https://github.com/edgard/home-ops/pull/713) prepared the
mapping and [#716](https://github.com/edgard/home-ops/pull/716) enabled both switches.
The mail Secret was fresh, Ready and populated before activation. All tracked
ExternalSecrets showed a common refresh and Ready status; the operator task exit
status was not independently verified. The deployment was healthy, authenticated
API and SSH checks passed, and the recipient confirmed a live message sent
through the deployed adapter. The watched issue and address confirmation
messages were tested against an isolated sink, not in production. Keep the
remaining live acceptance steps below open; see the [mail runbook](../../../../docs/wiki/apps/selfhosted/forgejo.md#outbound-mail).

- [ ] 4.1 Have the operator confirm sender authorization and provision the item privately before merging the mapping into `manifests/`. Verify Argo revision and fresh delivery via `task secrets:refresh` with mail still off.
- [ ] 4.2 Enable mail by reviewed PR. Verify health, authenticated HTTPS and SSH, anonymous denial and disabled registration. Confirm receipt of the admin test, watched notification and verification message, inspect sender and private links, complete verification and remove fixtures.
- [x] 4.3 Rehearse rotation and rollback on a disposable instance. Confirm replacement delivery, disabled submission after rollback, unchanged identity and working Git. Record only sanitized outcomes.
