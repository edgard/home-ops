# Proposal

## Why

The homelab needs to run Nous Hermes Agent persistently, connected to the
remote Strata inference endpoint at `http://192.168.1.210:47832/v1`. Hermes is
an autonomous agent that executes tools and code, keeps long-lived state
(memories, skills, sessions), and runs scheduled automations unattended; it
should own a full operating system rather than share a kernel and mounts with
cluster workloads. The single-node Talos cluster has no Docker, so a KubeVirt
virtual machine is the isolation boundary, and it doubles as Hermes' "local
terminal" execution backend. This also establishes the cluster's first general
VM capability.

## What Changes

- Add KubeVirt (operator + CDI) as a new GitOps-managed platform component.
- Extend the `apps` ApplicationSet so manifest-only apps (no Helm chart) are
  supported; the KubeVirt platform app is the first such app.
- The Hermes VM app follows the repository's bjw-s `app-template` convention,
  declaring its VM resources (DataVolume, VirtualMachineInstance, Service,
  HTTPRoute) as chart `rawResources`.
- Add a `hermes` virtual machine running the `hermes gateway` process:
  - Linux cloud-image guest, roughly 4 vCPU / 6-8 GB memory, ~40 GB root disk
    provisioned as a DataVolume on the existing `zfs-appdata` class.
  - Telegram access via egress only; Webapp/desktop UI reached through a
    `Service` routed by the existing envoy Gateway with an internal hostname.
  - Strata reached by plain LAN egress; no tailnet membership or LAN-bridge
    attachment for the guest.
- Hermes credentials (Telegram token, Strata API key) delivered through the
  existing ExternalSecrets/1Password pattern.
- VM disk protected by the existing Velero `velero-zfs` CSI snapshot pipeline.
- Update the wiki: architecture coverage for virtualization and an application
  page for the Hermes VM.

## Capabilities

### New Capabilities

- `virtualization/kubevirt`: cluster VM capability — guest lifecycle, VM disk
  provisioning on managed ZFS storage, guest networking, and backup/restore of
  VM disks through the existing snapshot pipeline.
- `selfhosted/hermes-agent`: the Hermes Agent VM as a deployed application —
  gateway process expectations, UI exposure, model endpoint configuration,
  secret delivery, and resource budget on the single node.

### Modified Capabilities

None. No existing spec covers VM or agent workloads; this repository has no
specs yet, so both capabilities are new.

## Impact

- New app group content under `apps/` (KubeVirt platform + hermes VM manifests)
  picked up by the existing ApplicationSet discovery.
- Node resource budget: the VM permanently reserves memory on a single node
  shared with ZFS ARC; the budget must be validated against observed usage.
- `dpool` capacity: a new ~40 GB DataVolume plus Velero snapshots of it.
- External dependency: LAN reachability of the Strata endpoint; the VM is
  useless for inference if that host is down (by design, no local fallback).
- Wiki pages for architecture (new virtualization coverage) and applications
  update in the same PR as the manifests.