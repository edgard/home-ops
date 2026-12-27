## ADDED Requirements
### Requirement: Committed Forgejo withdrawal
Cold restored-site handoff SHALL automatically verify effective Forgejo holds at the exact remote revision before first root application.
#### Scenario: Claim checks alone pass
- **WHEN** server, Service, HTTP or SSH route, mail or runner remains enabled, a poller exists or intent cannot be proven
- **THEN** withhold root even if no claim consumer exists
### Requirement: Safe disk publication
Preparation SHALL refuse unsafe mountpoints and verify staged and retained filesystems offline before publishing or binding.
#### Scenario: Unexpected target before preparation
- **WHEN** a disk directory or image is itself a mountpoint, the proposed dataset path is occupied or host and kubelet mount views disagree
- **THEN** refuse before creating directories, datasets or staged files even if the target appears empty
#### Scenario: Late conflict
- **WHEN** staging finishes but lock UID, boot, mounts, bindings or writer inventory changed or the Debian root filesystem fails inspection despite valid GPT
- **THEN** withhold publication and binding and preserve existing images
#### Scenario: Parent exposes a disk
- **WHEN** a Pod or controller can write through a parent including a writable nested mount beneath a read-only parent or an unresolved subpath
- **THEN** block disk operations until exposure is removed or proven inaccessible
### Requirement: Empty SSD retirement
Retirement SHALL distinguish the expected empty SSD bind from concealed storage.
#### Scenario: Talos bind remains
- **WHEN** the sole verified SSD bind is empty and projects storage is retired
- **THEN** allow remaining teardown checks while refusing foreign, stacked, nested or nonempty mounts
### Requirement: Exclusive launcher access
Admission SHALL confine both disk claims to the verified read-only guard and intended KubeVirt compute container.
#### Scenario: Additional disk access
- **WHEN** a forged launcher, extra init, sidecar, alternate mount or device or ephemeral container update could bypass verification or access either disk
- **THEN** reject admission while allowing the authentic guarded launcher
### Requirement: Retained system quarantine
Retained OS recovery SHALL verify effective offline automation masks before first boot.
#### Scenario: Previously enabled services
- **WHEN** gateway, timers, scheduled jobs or container autostart could resume unattended
- **THEN** block boot until disabled offline and keep them disabled through isolated inspection until deliberate release
