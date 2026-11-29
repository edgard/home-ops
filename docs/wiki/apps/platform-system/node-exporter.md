# Node Exporter

Purpose: collect Talos host resource and kernel metrics.
Status: current. Reviewed against: `dae123f8` and this revision.

The DaemonSet reads the host filesystems and network namespace on the single node. Client-authenticated TLS protects the metrics listener. Verify CPU count, physical disk counters, bridge traffic and ZFS collector results against the host after a Talos upgrade. The exporter has no persistent data.
Its textfile collector reads the [Restic maintenance job's](../selfhosted/restic.md)
weekly integrity timestamp through the existing read-only host mount.

## Sources

- [Application](../../../../apps/platform-system/node-exporter/app.yaml)
- [Helm values](../../../../apps/platform-system/node-exporter/values.yaml)

## Related pages

- [Monitoring and cutover](../../architecture/uptime.md)
