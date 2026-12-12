#!/bin/sh
set -eu
test "$B2_BUCKET" = "$(cat /enrollment/bucket)"
name=dpool/backups@home-ops-b2-pending
mkdir -p /frozen
# Talos lacks the /usr/bin/env helper used by OpenZFS for .zfs snapshot automounts.
mount -i -t zfs -o ro,nosuid,nodev,noexec "$name" /frozen
awk -v name="$name" '$4 == "/" && $5 == "/frozen" && $6 ~ /(^|,)ro(,|$)/ {
  for (i=7; i<NF; i++) if ($i == "-" && $(i+1) == "zfs" && $(i+2) == name) ok=1
} END {exit !ok}' /proc/self/mountinfo
export PATH="/run/mirror:$PATH"
exec setpriv --bounding-set=-all --inh-caps=-all --ambient-caps=-all --no-new-privs \
  /bin/sh /scripts/replicate /frozen/buckets/backups