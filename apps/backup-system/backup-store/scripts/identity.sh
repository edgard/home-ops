#!/bin/sh
set -eu
# Stable ordering lets the B2-side approval identify each repository independently.
cd "$1"
case "$2" in ""|*[!0-9]*) exit 1 ;; esac
case "$3" in ""|*[!a-zA-Z0-9-]*) exit 1 ;; esac
printf 'dataset dpool/backups %s\nbucket %s\n' "$2" "$3"
for repo in workstations velero/kopia/home-automation velero/kopia/media velero/kopia/platform-system velero/kopia/selfhosted; do
  test -s "$repo/kopia.repository"
  sha256sum "$repo/kopia.repository"
done