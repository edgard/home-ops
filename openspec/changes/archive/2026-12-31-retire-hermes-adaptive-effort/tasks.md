# Tasks

## 1. Guest defaults and owner guidance

- [x] 1.1 Remove the adaptive pin and associated comment from `ansible/roles/hermes_guest/defaults/main.yml` and the plugin entry from `files/hermes.yml`. Set main effort to high. Compare parsed defaults offline to confirm unchanged sibling plugins, Astra route, login and fallback restrictions, and exactly `auxiliary: {free_only: true}`.
- [x] 1.2 Set `model_reasoning_effort` and `plan_mode_reasoning_effort` to `"high"` in `tasks/user.yml`. Compare parsed TOML offline and verify both seeds preserve existing profiles. Verify the catalog loop cannot install the retired plugin.
- [x] 1.3 Update `docs/wiki/apps/workstations/hermes.md` and `docs/wiki/architecture/secrets.md` together. Replace enrollment and scoring guidance with owner-only cleanup, three high defaults, gateway reload versus restart, verification and rollback. Walk through absent, partial and customized profiles offline and confirm auxiliary migration stays separate.
- [x] 1.4 Record the revision in `docs/wiki/log.md`, check links with `task test -- validation/test_wiki.py` and list reviewed pages under Wiki review in the PR.

## 2. Integration checks

- [x] 2.1 Run `openspec validate retire-hermes-adaptive-effort --strict`, `task fmt` and `task check`. Review the diff and ignored files for artifacts and record results in the PR.
