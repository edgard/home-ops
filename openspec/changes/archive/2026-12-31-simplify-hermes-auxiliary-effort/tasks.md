## 1. Seed and request behavior

- [x] 1.1 Remove the fourteen effort blocks and stale comment in `ansible/roles/hermes_guest/files/hermes.yml`. Compare parsed profiles to confirm only `auxiliary` changes to `{free_only: true}` and verify main medium, adaptive settings and independent Codex defaults remain intact.
- [x] 1.2 Run the design's offline request comparison for fresh and legacy seeds in a temporary directory outside the checkout. Verify caller overrides, routing and main effort controls. Document observed defaults and exceptions in `docs/wiki/apps/workstations/hermes.md` under Adaptive effort and Independent model sessions.

## 2. Existing profiles

- [x] 2.1 Document opt-in migration and rollback in the same guide. Rehearse on synthetic legacy and mixed profiles, checking reprovisioning preservation, custom values, siblings, unknown tasks, conflict handling, repeat runs and selective restoration.
- [x] 2.2 Verify migrated legacy requests match the fresh seed and rollback reproduces baseline requests offline. Record sanitized results and remove scratch files.

## 3. Integration

Offline verification: v1.1.1 Codex Responses request builder, synthetic messages, no network. All fourteen task settings produced medium before removal and after rollback; fresh and migrated profiles omitted the field. A title-style disabled caller override omitted the field in both configurations. The main route and adaptive settings were unchanged in the parsed seed comparison; main fallback and stub scoring were covered by the adaptive effort change.

- [x] 3.1 Update `docs/wiki/log.md`, run `task test -- validation/test_wiki.py`, `task fmt`, `task check` and strict OpenSpec validation. Confirm all pass and review the diff and ignored files. Record commands, results and Wiki review in the implementation PR.
