test "$(cat /storage-check/verified-boot)" = "$(cat /proc/sys/kernel/random/boot_id)"
awk '$4 == "/" && $5 == "/media" {for (i=7;i<NF;i++) if ($i=="-" && $(i+1)=="zfs" && $(i+2)=="dpool/media") ok=1} END {exit !ok}' /proc/self/mountinfo
