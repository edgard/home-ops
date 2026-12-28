# Tasks

## 1. Guest provisioning and operator guidance

- [x] 1.1 Update `ansible/roles/hermes_guest/tasks/{packages,main}.yml` to ensure sudo, correct the unprivileged account label and install the specified validated rule outside `hermes_projects`. Syntax-check `ansible/playbooks/hermes-guest.yml` and confirm projects-only tasks exclude the grant.
- [x] 1.2 Update `docs/wiki/apps/workstations/hermes.md` and `docs/wiki/architecture/secrets.md` with the approved trust boundary, commissioning checks and explicit removal procedure. Confirm the former denial check appears only for rollback.
- [x] 1.3 Document source trust and paused restore review in `docs/wiki/apps/backup-system/backup-checks.md`. Check `docs/wiki/operations/hermes-launch.md` and `docs/wiki/architecture/storage.md` for rescue implications. Update the wiki log and run `task test -- validation/test_wiki.py`.

## 2. Integration verification

- [ ] 2.1 On an authorized disposable guest, provision twice. Verify exact content, ownership and mode, unchanged second-pass rule, successful `visudo -c` and rejection of an invalid candidate without replacing the working file.
- [ ] 2.2 In fresh Hermes SSH and gateway sessions check `id`, `sudo -k`, `sudo -n id -u` and `sudo -n -l` against the delta. As administrator confirm locked status with `passwd -S hermes`, unchanged group restrictions and key-only SSH with root login denied.
- [ ] 2.3 Verify `docker info` reports rootless, Compose works without sudo and `/run/docker.sock` stays absent. Rehearse rollback and confirm sudo denial, independent admin access and working rootless Docker.
- [x] 2.4 Run `task fmt`, `task check` and strict OpenSpec validation before committing. Review the diff and ignored files.
- [ ] 2.5 Record sanitized results and reviewed wiki pages in the implementation PR.
