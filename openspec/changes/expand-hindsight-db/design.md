# Design

## Context

The ReadWriteOnce claim uses expandable, thin-provisioned OpenEBS `zfs-appdata` on `dpool/k8s`. Hourly recursive snapshots retain changed blocks even after PostgreSQL frees them.

## Goals / Non-Goals

Increase writable headroom while the existing database and embedded worker stay in place. Exclude workload tuning, provider changes, queue intervention and retention changes.

## Decisions

Change only the PVC request through GitOps so CSI expands the same dataset. A replacement claim would require data movement and a binding change. Pruning snapshots sacrifices recovery points. A manual quota edit bypasses reconciliation.

## Risks / Trade-offs

- Thin provisioning reserves no physical headroom → check pool and parent availability, dataset quota, snapshot usage and mounted free space before and after expansion.
- Admission can succeed while resizing stalls → verify actual capacity and application progress independently of Argo CD health.

## Migration Plan

1. Confirm binding identity, recovery coverage and a successful server-side dry run of the size-only update before merge.
2. Let Argo CD reconcile and verify storage, PostgreSQL, API and worker recovery using the checklist.
3. On failure, hold further changes and investigate CSI and ZFS state. Keep the 128Gi request once applied. Never revert to 32Gi, shrink, replace the claim or delete recovery points. Any disruptive repair or fenced restore requires separate review.
