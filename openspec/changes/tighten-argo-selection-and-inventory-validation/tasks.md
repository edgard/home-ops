# Tasks

## 1. Baseline and root deployment

- [x] 1.1 Record the starting revision, tool versions, non-test validation size, chart pulls and renders, resource identities and payloads, and alert inventory. In disposable exports outside the checkout reproduce the four review cases and record which direct checks and commands currently accept each.
- [x] 1.2 Check the full root source set and destination in `validation/sources.py`. Exercise each missing path, duplicate, extra source, filter, path substitution, revision and repository drift. Confirm reordered distinct sources pass and invalid cases fail before chart retrieval.
- [x] 1.3 Document the root checks in the GitOps delivery wiki and verify the paths and destination against `argocd/root.app.yaml`.

## 2. Template selection and forwarding

- [x] 2.1 Compare native syntax checking with a simpler restricted comparison offline. Reproduce the unmatched double quote after `quote` and compare handling of supported formatting, invalid tokens, tool availability, runtime, code size and payload safety. Record the chosen approach and limitations.
- [x] 2.2 Replace lossy expression handling. Verify malformed delimiters, unmatched quotes, skipped characters, unknown blocks and literal lookalikes fail before a chart pull. Replay equivalent formatting, include ordering and all existing effective selection scenarios with and without separate CRDs.
- [x] 2.3 Require one independent conditional forwarding block. Exercise absent, empty, single and multiple rules in both CRD modes, including the configured Argo Secret pointers. Confirm missing, duplicated, unconditional, nested or altered forwarding fails with a safe diagnostic.
- [x] 2.4 Update validation and GitOps documentation with the supported forms and limits. Check examples against the real ApplicationSet and verify any retained test meets the repository's permanent test criteria.

## 3. Inventory names

- [x] 3.1 Validate root and child names before sorting in `validation/alert_inventory.py`. Exercise the invalid and valid boundaries in the delta, including a non-string root, trailing hyphen, one-character names and cross-namespace or root collisions. Confirm no normalization occurs.
- [x] 3.2 Run `task generate` and `task generate:check` in disposable valid, stale and invalid exports. Compare bytes before and after each run for no writes on failure, explicit stale correction and idempotence. Document the accepted alphabet and endpoints in the validation guide and verify its examples.

## 4. Integration and delivery

- [x] 4.1 Exercise direct and module checks under default Python, -O, -OO and equivalent PYTHONOPTIMIZE settings. Verify each failure's exit status and diagnostic with an independent harness. Confirm no synthetic payload markers leak and check representative failures through Task and the CI entry points.
- [x] 4.2 Compare the final application inventory, rendered resources, alert rules, chart pulls, render count and validation size with the baseline. Explain any added cost and verify offline generation, unchanged deployment inputs and no extra render pass.
- [x] 4.3 Review wiki links and log, run the focused wiki test, `task fmt`, `task check` with the verified MetricsQL runner and `openspec validate --all --strict`. Review tracked and ignored files and remove task-owned scratch material.
- [ ] 4.4 Prepare one draft PR with separately reviewable changes and record the evidence and rollback steps. Verify the file list and successful Format, Lint, Tests and Quality Gate on the final revision.
