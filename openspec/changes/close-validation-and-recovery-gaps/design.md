# Design

## Context

The local Helm adapter reads the category and values file directly from the checkout. The ApplicationSet independently builds its destination and multi-source inputs. The current directory check can therefore pass while Argo selects a different file. Media validation follows the script ConfigMap but the script also reads a boot marker and inspects a ZFS mount. Recovery can look up metadata on an absent PVC before reporting the missing identity.

## Goals / Non-Goals

Catch the demonstrated failures with the existing serial render and make recovery errors actionable. Preserve public tasks, offline asset checks, credential boundaries, storage admission and the existing deployment tree. Local maintenance and live observation are separate from CI. No new framework, production recovery exercise, live refresh or orphan remediation.

## Decisions

### 1. Check deployment inputs at their consumers

Compare the supported ApplicationSet shape in validation/sources.py with the independent local render inputs in validation/helm.py. Check the generator against the root repository and master revision, including coordinated edits to the generator and its values. Follow the values reference to the correct app folder, and compare chart identity and version, directory, optional CRD source, release and destination. Treat additional Helm overrides and unsupported selection expressions as unverified. Preserve equivalent quoting, formatting and selector order. Use bounded interpretation of the existing template shape. Avoid a general Go template parser and a second chart render.

In validation/inputs.py, resolve the verifier's own volumeMounts by volume name to Pod volumes. Require the complete read-only boot directory and media claim at the paths the script reads, in addition to the existing script checks. Reject ambiguous, shadowed or redirected mounts. Preserve each main container's existing access and both supported reload patterns. A matching path on the main container alone proves nothing about the init container.

### 2. Report missing claims at the inventory boundary

In the platform storage filter, retain the expected namespace/name before dereferencing inventory records. Distinguish an unavailable API, an absent required claim, a present but invalid binding and an unexpected claim. Handle missing sets before generic coverage errors obscure their identities. Preserve the prepare-only missing-appdata list, mandatory media claim, conditional backup-store handling and already-bound checks. Never infer a fresh installation from a missing claim. Exercise the filter with synthetic inventories and verify the message exposed by Ansible.

### 3. Rebuild only the affected local environment

Recheck the current checkout and interpreter. The earlier 130 identical plugin copies are historical evidence. If clean, verify and record that no replacement was needed. Otherwise check for active users, symlinks, local-only data and offline recovery dependencies. Preserve the old environment privately outside the checkout and prepare rollback before replacement. Build at the final path because installed entrypoints can embed absolute paths. Use locked Python dependencies and the verified Jsonnet installer. Preserve existing Ansible collections, operator settings and credentials. Avoid deleting individual files by suffix or synchronizing unrelated dependencies. Restore the original path on failure and remove only verified disposable backups after success.

### 4. Verify ownership from authenticated Argo evidence

Use existing authorized read-only access. Collect only orphan node identities, owner links and safe status metadata. Do not fetch Secret bodies, raw manifests or credentials. Follow the gitops-resource-ownership spec and wiki procedure across all current projects and namespaces. Repeat after normal reconciliation. The earlier 146 candidates and 25 reporting applications are comparison points. Assess current membership independently and distinguish changes from limitations of historical aggregate evidence. Do not reconstruct a historical UID comparison without the original inventory.

If authenticated access is unavailable, record the gap and leave direct verification pending. Continue independent work. Any adoption, ignore rule or deletion requires separate review.

### 5. Reduce duplicated validation only with evidence

Compare native tool coverage, deployment checks and independent recovery checks by failure detected. Start with repeated traversal or parsing in discovery, input resolution and asset validation. Prefer removing a redundant pass over introducing abstractions. Preserve independent checks where one shared assumption could authorize a bad release. Measure non-test Python size, render count and failure behavior before and after each candidate. Keep a justified no-change decision if no candidate preserves coverage and improves maintainability.

## Risks / Trade-offs

- Overly strict template matching → accept equivalent forms and test both optional CRD branches.
- Local rebuild disrupts recovery → confirm dependencies are available first and retain a tested restoration path.
- Incomplete live visibility → report unknowns and distinguish inferred candidates from direct observations.
- Reduced checks hide regressions → replay the same negative fixtures and compare rendered objects.

## Migration Plan

Capture baseline evidence before changes. Isolate environment maintenance from tracked work. Deliver validation, recovery and any justified simplification in separately reviewable commits in one draft PR. Include sanitized operational findings in the PR and durable procedures in relevant wiki pages. Revert dependent commits in reverse order if parity fails. No deployment input migration is expected.
