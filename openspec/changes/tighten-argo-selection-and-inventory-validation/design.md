# Design

## Context

The root deploys three directories. Local discovery scans Argo YAML independently of those references, so a valid file can cease to be deployed while still passing schema checks. The current selector filters root sources down to the appsets path. Its patch reader discards the optional difference block when encountered and tokenizes expressions with a search that can skip unmatched characters. Inventory generation sorts names before checking their types.

## Goals / Non-Goals

Keep one selection check before Helm retrieval and one name check before inventory sorting. Preserve the existing CLI, deployment inputs, chart cache, offline checks and safe diagnostics. This change excludes storage recovery, live remediation, generated manifests, new application naming conventions beyond the endpoint fix, and a general Go template interpreter.

## Decisions

1. Compare all root entries against the three expected source mappings. Check cardinality and uniqueness before indexing by path so duplicate paths cannot collapse. Use the existing repository and revision constants and preserve the destination check. Deriving policy from the root itself would accept coordinated drift.
2. Require the exact supported conditional for forwarding the metadata list once at the child spec level, independent of both CRD controls. Check the complete forwarding expression and placement even for a checkout with no configured rules. Exercise absent, empty and multi-rule metadata with each CRD mode. Use the Argo CD app's configured pointers as a fixture without duplicating them in production policy.
3. Compare a bounded, lossless match of the supported expressions and blocks against native Go template parsing in a disposable offline experiment. The review used Helm with a disabled branch to expose a stray double quote after `quote`. This checks syntax only. Helm functions and context differ from Argo, and successful parsing cannot prove the correct chart or values selection. Never execute arbitrary repository template actions in a privileged context.
4. Prefer the smaller approach that proves all scenarios. Keep native parsing as a development cross-check unless it can replace custom logic within the existing offline toolchain and cost limits. For a restricted matcher, consume the whole input, preserve quoted contents and expression boundaries, and reject unknown tokens. Do not layer a second parser over the current tokenizer. Keep checks for both CRD branches and supported formatting. If neither candidate meets the contract, document the failing case before adopting new tooling.
5. Validate types and the full name before sorting, checking uniqueness or deriving output. Keep the existing restricted alphabet and allow a single alphanumeric character. This addresses the trailing hyphen without introducing a broader Kubernetes naming policy. Use explicit input errors in every interpreter mode.

## Risks / Trade-offs

- Overly strict comparison could reject equivalent input. Pair each rejection with valid whitespace, quoting, ordering and branch cases.
- A parser can leak configuration on failure. Limit diagnostics to the check and field, and verify with synthetic markers.
- Additional tooling can slow CI or break recovery. Measure changes against the same checkout and keep inventory generation independent of Helm and network access.

## Migration Plan

Ship validation and documentation together. Compare valid renders and inventory against the baseline. No live migration is needed. If a valid case regresses, revert the affected validation commit independently and retain the other checks. Record any reopened gap until corrected.
