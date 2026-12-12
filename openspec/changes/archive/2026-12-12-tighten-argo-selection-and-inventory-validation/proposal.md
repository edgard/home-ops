# Proposal

## Why

At `706fd3b9`, local validation accepts a missing root projects source, removal of the ApplicationSet's ignore rules, and a malformed Go expression. Alert generation also accepts a trailing hyphen in an Application name, so monitoring can expect a name Argo cannot use unchanged.

## What Changes

- Verify all three root Git sources and reject missing, duplicate, redirected or additional deployment inputs.
- Verify that the patch forwards each app's nonempty `ignoreDifferences` list exactly and omits the field otherwise, including when a separate CRD source is present.
- Reject malformed template expressions before chart retrieval. Evaluate native syntax checking against a simpler restricted comparison without adding another template language implementation.
- Require valid root and child inventory names without silently renaming them. Preserve the rules file on failure.

## Capabilities

### New Capabilities

### Modified Capabilities

- `repository-validation` — extend effective application selection and optimization-independent validation with explicit acceptance and rejection cases.

## Impact

Primarily `validation/sources.py` and `validation/alert_inventory.py`, their existing Task and CI callers, and validation and GitOps documentation. Preserve offline generation, serial rendering, recovery behavior and all deployed inputs. No application migration, credentials, controller changes or new permanent dependency are proposed.
