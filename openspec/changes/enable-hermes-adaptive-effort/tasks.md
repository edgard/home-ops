# Tasks

## 1. Guest defaults and owner migration

- [x] 1.1 Add the catalog pin and typed Astra settings in `ansible/roles/hermes_guest` using the existing first-install loop.
- [x] 1.2 Exercise synthetic simple and complex turns offline with stubbed scoring. Inspect outgoing Responses effort, per-turn decisions, tool-loop reuse, absent history and votes, low floor and high cap including repeated tool errors, failed-goal retries and xhigh/max decisions. Verify missing key, timeout and malformed replies preserve medium or manual effort without provider fallback.
- [x] 1.3 Check manual detection and its blind spots, off/resume and override persistence. Trace an auxiliary title, registered child and cron-like parent request with synthetic inputs. Record scoring scope and independent Codex defaults in `docs/wiki/apps/workstations/hermes.md`.
- [x] 1.4 Document scoped owner migration, restart and rollback in the workstation wiki.
- [x] 1.5 Review the pinned plugin against the guest Hermes revision. Verify exact revision, enabled ID and first-install guards. Document interrupted install limitations.
- [x] 1.6 Rehearse on a disposable existing profile and compare unrelated settings, plugins and schedules before and after.

## 2. Optional enrollment and repository checks

- [x] 2.1 Update `docs/wiki/architecture/secrets.md` and the workstation page with the scoring-only exception, privacy, scoped enrollment, rotation, removal and recovery.
- [x] 2.2 Update `docs/wiki/log.md`.
- [x] 2.3 Verify with a dummy marker that unrelated entries survive and enrollment output and SSD exports exclude it.
- [x] 2.4 Record Wiki review and run `task test -- validation/test_wiki.py`, `task fmt`, `task check` and `openspec validate enable-hermes-adaptive-effort --strict`. Review the diff and ignored files for artifacts.

## 3. Live acceptance only with separate operator approval

- [ ] 3.1 With guest approval, verify the pin, one restarted gateway and keyless startup. With ChatGPT approval, confirm a synthetic turn uses medium on the expected route.
- [ ] 3.2 Only after privacy review and explicit Jev approval, enroll privately and restart. Use synthetic easy and hard turns in one chat. Check `/hae status` for fresh decisions within bounds, manual stand-down and off/auto recovery. Record sanitized outcomes only. Keep forced outages and escalation tests offline.
