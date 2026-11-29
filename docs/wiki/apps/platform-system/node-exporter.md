# Node Exporter

Purpose: collect Talos host resource and kernel metrics.
Status: current. Reviewed against: `372e360d` and this revision.

The DaemonSet reads the host filesystems and network namespace on the single node. Client-authenticated TLS protects the metrics listener. Verify CPU count, physical disk counters, bridge traffic and ZFS collector results against the host after a Talos upgrade. The exporter has no persistent data.
The textfile collector reads the weekly Restic integrity timestamp from a
dedicated read-only mount at `/metrics`. This lets the non-root exporter read
the file without traversing the restricted `/var/lib` directory on Talos.

## Sources

- [Application](../../../../apps/platform-system/node-exporter/app.yaml)
- [Helm values](../../../../apps/platform-system/node-exporter/values.yaml)
- [Restic maintenance job and its writable metrics mount](../../../../apps/selfhosted/restic/values.yaml)

## Related pages

- [Monitoring and cutover](../../architecture/uptime.md)
