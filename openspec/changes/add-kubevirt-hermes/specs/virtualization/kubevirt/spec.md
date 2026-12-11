# Spec Delta: virtualization/kubevirt

## Purpose

The cluster's virtual-machine capability: declarative guest lifecycle, VM disk
provisioning on managed ZFS storage, guest networking, and backup/restore of
VM disks through the existing snapshot pipeline.

## ADDED Requirements

### Requirement: Declarative VM lifecycle

The cluster SHALL run virtual machines defined as Git-managed manifests that
the existing Argo CD ApplicationSet discovers and reconciles. Guests SHALL be
creatable, startable, stoppable, and removable without out-of-band tooling.

#### Scenario: Guest declared in Git reaches running state

- **WHEN** a valid VM manifest is committed and reconciled
- **THEN** the guest reaches Running without manual operator commands

#### Scenario: Invalid guest manifest is rejected

- **WHEN** a committed VM manifest references a missing storage class or
  invalid resource shape
- **THEN** reconciliation reports the failure and no partially created guest
  is left silently running

### Requirement: VM disks on managed ZFS storage

VM root disks SHALL be provisioned as DataVolumes on the existing
`zfs-appdata` storage class, so guest state lives in a managed ZFS filesystem
under `dpool/k8s` like other application claims.

#### Scenario: Disk provisioned from the default class

- **WHEN** a VM manifest requests a DataVolume on `zfs-appdata`
- **THEN** the disk is created as a ZFS filesystem below `dpool/k8s` and
  survives guest restarts

### Requirement: Guest networking

Guests SHALL attach to the default pod network for egress. Guests that require
inbound access SHALL be exposed through a Kubernetes Service; direct LAN
attachment via Multus is permitted but not required for standard workloads.

#### Scenario: Guest reaches an external endpoint

- **WHEN** a running guest opens an outbound connection to an address
  reachable from the node
- **THEN** traffic egresses through the node's normal network path without
  special guest networking configuration

#### Scenario: Guest service is reachable internally

- **WHEN** a guest exposes a Service and an internal DNS name resolves to the
  cluster ingress
- **THEN** clients on the trusted network reach the guest through the existing
  Gateway without a guest-side LAN IP

### Requirement: VM disk backup and restore

VM disks provisioned on `zfs-appdata` SHALL be covered by the existing Velero
backup policy that uses `velero-zfs` CSI snapshots, and SHALL be restorable as
claims that bind to their provisioned data.

#### Scenario: Guest disk is backed up

- **WHEN** the scheduled Velero backup runs with the guest stopped or
  quiesced-compatible with crash-consistent snapshots
- **THEN** the guest disk is captured as a `velero-zfs` snapshot in the backup
  repository

#### Scenario: Guest disk is restored

- **WHEN** a VM disk claim is restored from backup on the cluster
- **THEN** the restored claim binds to a PV backed by the original data and
  the guest boots from it with its prior state