#!/bin/sh
set -eu
sh /scripts/mount-check
dataset=dpool/backups
name=$dataset@home-ops-b2-pending
fs() { chroot /host /usr/local/sbin/zfs "$@"; }
get() { fs get -Hp -o value "$1" "$2"; }
test "$(get guid "$dataset")" = "$(cat /enrollment/dataset-guid)"
test "$(get mounted "$dataset")" = yes
case "$1" in
  freeze)
    if ! fs list -Ht snapshot "$name" >/dev/null 2>&1; then
      sh /scripts/identity /store/buckets/backups "$(cat /enrollment/dataset-guid)" "$(cat /enrollment/bucket)" >/dev/null
      fs snapshot -o org.home-ops:policy=b2-mirror "$name"
    fi
    ;;
  release) ;;
  *) exit 1 ;;
esac
test "$(get org.home-ops:policy "$name")" = b2-mirror
test "$(fs get -H -o source org.home-ops:policy "$name")" = local
guid=$(get guid "$name")
created=$(get creation "$name")
case "$created" in ""|*[!0-9]*) exit 1 ;; esac
test "$created" -gt 0
test "$created" -le "$(date -u +%s)"
case "$1" in
  freeze)
    cp "$(command -v rclone)" /run/mirror/rclone
    cp /etc/ssl/certs/ca-certificates.crt /run/mirror/ca-certificates.crt
    printf '%s\n' "$created" > /run/mirror/snapshot-created
    printf '%s\n' "$guid" > /run/mirror/snapshot-guid ;;
  release)
    test "$guid" = "$(cat /run/mirror/verified-guid)"
    test "$created" = "$(cat /run/mirror/snapshot-created)"
    printf 'home_ops_b2_snapshot_timestamp_seconds %s\n' "$created" > /metrics/b2.tmp
    chmod 0644 /metrics/b2.tmp
    mv /metrics/b2.tmp /metrics/b2.prom
    fs destroy "$name"
    ;;
esac