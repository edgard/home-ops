# Karakeep

Purpose: Karakeep saves and indexes bookmarks and captured content.
Status: current. Reviewed against: `ea9268f6` and this revision.

## Dependencies

The app uses Chrome for browser capture and Meilisearch for search. The app and Meilisearch mount the shared appdata PVC and read credentials from the same Secret.

## Data and recovery

The `karakeep` PVC holds `/data` and the Meilisearch index at `/meili_data`. [Velero coverage](../backup-system/velero.md#data-and-recovery).

## Networking and monitoring

The [app values](../../../../apps/selfhosted/karakeep/values.yaml) define the Gateway route and declare its Blackbox probe URL on the web Service.

## Operational note

Browser capture, search, and persisted content need separate acceptance checks.

The main container runs as root with all default capabilities dropped and only
`CHOWN`, `SETUID`, and `SETGID` restored for its s6 entrypoint. Karakeep 0.34
[changed the image's `/run` ownership to UID 1000](https://github.com/karakeep-app/karakeep/pull/3114).
Root startup must change that ownership back; without `CHOWN`, s6 exits before
the database migration, web server, or workers start. Keep privilege escalation
disabled. Chrome and Meilisearch retain their separate non-root profiles.

Meilisearch keeps a versioned persistent datastore. An application rollback must
retain an engine that can open that datastore; changing the image tag alone
does not roll its format back. Preserve the existing files instead of deleting
them to make an older engine start.

## Sources

- [App metadata](../../../../apps/selfhosted/karakeep/app.yaml)
- [Helm values](../../../../apps/selfhosted/karakeep/values.yaml)
- [Raw manifests](../../../../apps/selfhosted/karakeep/manifests)

## Related pages

- [GitOps delivery](../../architecture/gitops-delivery.md)
- [Storage](../../architecture/storage.md)
- [Networking](../../architecture/networking.md)
