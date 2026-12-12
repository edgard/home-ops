#!/bin/sh
set -eu
test "$(cat /boot-check/verified-boot)" = "$(cat /proc/sys/kernel/random/boot_id)"
awk '$4 == "/" && $5 == "/store" {
  for (i=7; i<NF; i++) if ($i == "-" && $(i+1) == "zfs" && $(i+2) == "dpool/backups") ok=1
} END {exit !ok}' /proc/self/mountinfo