# Node Exporter

Purpose: collect Talos host resource and kernel metrics.
Status: current. Reviewed against: `5b437562` and this revision.

The DaemonSet reads the host filesystems and network namespace on the single node. Client-authenticated TLS protects the metrics listener. Verify CPU count, physical disk counters, bridge traffic and ZFS collector results against the host after a Talos upgrade. The textfile collector reads `/var/lib/home-ops-metrics` through a read-only mount. The [B2 mirror](../backup-system/backup-store.md) writes the verified snapshot timestamp there. After a node rebuild check the next successful mirror and `node_textfile_scrape_error` if the timestamp is absent.

## Sources

- [Application](../../../../apps/platform-system/node-exporter/app.yaml)
- [Helm values](../../../../apps/platform-system/node-exporter/values.yaml)

## Related pages

- [Monitoring and cutover](../../architecture/uptime.md)
