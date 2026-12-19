#!/bin/sh
set -eu
grep -Eq '^CapBnd:[[:space:]]+0+$' /proc/self/status
source=$1
cd "$source"
test -n "$(find velero/backups -name velero-backup.json -type f -size +0c -print -quit)"
target="replica:$B2_BUCKET"
control="$target/mirror-control"
sh /scripts/identity "$source" "$(cat /enrollment/dataset-guid)" "$B2_BUCKET" > /run/mirror/source-identity
rclone cat "$control/enrollment" > /run/mirror/approved-identity
cmp /run/mirror/approved-identity /run/mirror/source-identity
identity=$(sha256sum /run/mirror/source-identity | cut -d " " -f 1)
rclone lsf --files-only "$control" > /run/mirror/control-files
set -- --include '/velero/**' --include '/workstations/**'
check_replica() {
  rclone check "$source" "$target" "$@"
  # rclone check tolerates unavailable hashes. Every object including B2 large files must have SHA-1.
  rclone hashsum SHA1 "$target" "$@" > /run/mirror/hashes
  awk 'length($1)!=40 || $1 ~ /[^0-9a-f]/ {bad=1} END {exit (bad || !NR)}' /run/mirror/hashes
}
if grep -Fxq last-verified /run/mirror/control-files; then
  rclone cat "$control/last-verified" > /run/mirror/previous
  if ! grep -Fxq "identity-sha256 $identity" /run/mirror/previous; then
    # A replacement dataset must already match the offsite view before its first outbound write.
    check_replica "$@"
  fi
  # A real sync stops only after hiding the first 1000 objects. Dry-run the cap before writing.
  rclone sync "$source" "$target" "$@" --size-only --delete-after --max-delete 1000 --dry-run --log-level ERROR
  rclone sync "$source" "$target" "$@" --checksum --delete-after --max-delete 1000
else
  # The first seed can resume interrupted uploads. Conflicting or extra remote keys fail the check.
  rclone copy "$source" "$target" "$@" --checksum --immutable
fi
check_replica "$@"
guid=$(cat /run/mirror/snapshot-guid)
created=$(cat /run/mirror/snapshot-created)
printf 'verified-utc %s\nsnapshot-guid %s\nsnapshot-created-unix %s\nidentity-sha256 %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$guid" "$created" "$identity" > /run/mirror/receipt
rclone copyto /run/mirror/receipt "$control/last-verified" --ignore-times
rclone cat "$control/last-verified" > /run/mirror/published
cmp /run/mirror/receipt /run/mirror/published
printf '%s\n' "$guid" > /run/mirror/verified-guid