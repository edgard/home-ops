# Design

## Context

At 6339c913 the repository has 46 child applications, a separately monitored root and 22 standalone ConfigMaps across 16 applications. The existing Kubernetes pass already collects chart and directory documents. An asset-only check cannot infer every chart consumer. The previous observation of 25 warning-bearing Applications out of 47 describes a point in time. Multiple Applications share a namespace.

## Goals / Non-Goals

Catch missing runtime inputs before sync, keep offline commands usable from verified exports, and remove redundant policy definitions. Preserve independent evidence for recovery and ownership. No new generation step, cluster dependency in CI, live restore drill, adoption, deletion or credential rotation.

## Decisions

### 1. Resolve inputs after the last chart

Extend the serial collection in validation/kubernetes.py. Keep origin, owning app, effective namespace, kind, name and available key names. Default omitted namespaces from the destination. Include Helm, raw YAML and Jsonnet, ordinary Secret data/stringData and ConfigMap data/binaryData. Preserve the populated Secret ban. For tracked ExternalSecrets mirror the handoff contract independently. Resolve explicit and implicit targets, use mapped keys without a template and only template data keys for default or explicit Replace. Reject Merge templates, templateFrom, dataFrom and ambiguous mappings before counting any keys. Never read a live Secret.

Walk Pod specs, standard controller templates and CronJob job templates, including init containers. Check env, envFrom, projected and direct volumes, items and static file subPath against the mapped path. Distinguish optional references from required ones. Resolve explicit Pod imagePullSecrets by Secret name and namespace only. Leave service-account injection, credential validity and operator-specific custom resource fields outside static coverage. Document these limits. For rendered Pods, require an exact owner and object contract for controller-produced inputs, including selected keys where applicable. Reject unresolved dynamic selections unless a scoped contract accounts for the consumer field and possible values. Reject stale or broad exceptions. A second Helm render in generate:check would change its offline contract.

For the six media verifiers, check the per-app producer, wave, expected key, read-only mount and reload wiring even when both producer and reference disappear. Derive the baseline independently from the existing application-assets contract. A generic join alone misses paired removal.

### 2. Minimize Jsonnet policy

Compare a native restricted importer with the current literal grammar using identical valid and invalid inputs. A working directory alone cannot confine imports. Prefer native enforcement only if it blocks unauthorized reads before evaluation and leaves recovery installation no more complex. Otherwise keep a small literal-only parser, isolate file policy from rendering and remove redundant reconstruction only where equivalent evidence remains. Keep a single repository pin consumed by installer and verifier, checked independently against Argo compatibility. Record code paths removed, remaining duplication and why.

Preserve tracked regular files or verified export provenance, application-local config, scripts, dashboards and alerting plus same-category scripts. Keep a private environment, timeout and sanitized errors. Compare native objects including Unicode and final newline bytes. Keep recovery names and keys independent of discovery. Validate the entire requested batch in private staging beside the fresh destination and publish the complete directory in one atomic, no-overwrite operation on the same filesystem. Fail closed if unavailable or if another writer creates the destination. Never move files individually into a visible destination.

### 3. Investigate orphan warnings

Add a procedure in docs/wiki/architecture/gitops-delivery.md. Capture revision, time, project, affected Applications and namespace coverage. Correlate Argo orphan identities with metadata-only owner chains, tracking identifiers, desired resources and controller evidence. Deduplicate by group, kind, namespace, name and observed UID. Flag replacements and incomplete reads. Never fetch Secret bodies or include sensitive labels or annotations in reports.

Keep expected outputs visible by default. Record potential Git omissions, stale candidates and unknowns with owner, next check and evidence. Recheck after normal reconciliation. Any later exception proposal must bound project-wide effects and demonstrate an unrelated orphan stays visible. Adoption and cleanup need separate approval, ordering, rollback and health checks.

### 4. Share discovery while retaining independent checks

Use validation/sources.py for deterministic application and typed manifest enumeration. Give consumers filtered views for raw YAML, file-backed assets and alert inputs. Preserve detection of stray Jsonnet anywhere under apps. Keep wiki expectations and Ansible discovery independently verifiable against the same checkout.

Check generator and the effective application directory source in templatePatch, including the optional CRD branch. Parse the supported template shape with bounded substitutions or use an existing compatible renderer. Reject unsupported expressions. Compare path, recursion, inclusion and exclusions structurally, ignoring formatting and order of equivalent alternatives. Exercise both branches against representative paths, including future suffixes and nested files. Argo globs can cross slashes, so enforce flat files separately. Avoid a general Go template interpreter or exact substring match.

### 5. Review Ansible responsibilities

Trace public Task entrypoints through plays, roles, filters, files and external commands. For each safety decision record inputs, authority, side effects, failure point and independent witness. Compare keeping current boundaries with moving pure decisions next to one owner. Retain independent checks where a shared mistake could authorize writes. Record recommendations and simulated evidence in the change review. Any behavioral change requires its own proposal.

### 6. Evaluate tool provisioning

Compare Taskfile.yaml, workflow pins, dependency locks and workstation prerequisites with a candidate such as mise. Use isolated environments and the same versions. Measure duplicated pins, bootstrap steps, fresh and cached setup, verification, Renovate coverage and offline recovery. Compare macOS and Linux on available runners. Record unavailable evidence explicitly and defer adoption if either platform is unverified. Keep Task entrypoints. A separate migration requires demonstrated maintenance savings, parity and a tested fallback.

## Risks / Trade-offs

- False positives from controller-owned resources → review exact identities and key contracts before enforcing the baseline.
- Common discovery errors → compare against independent inventories and mutated selectors, including empty matches.
- Simplification weakens isolation → reject candidates that depend on unrestricted evaluation or infer recovery expectations from output.
- Live data changes during review → keep time-bounded evidence and unresolved findings visible.

## Migration Plan

Capture baseline first. Land discovery before integrating the renderer and reference checks. Keep each area separately reviewable in one draft PR. The audit and two reviews can proceed independently. Compare rendered resources and offline behavior before merge. No Argo input migration is expected. Revert dependent validation commits in reverse order if parity fails, rerun checks and preserve audit evidence. A failed gate does not justify disabling checks or changing live workloads.
