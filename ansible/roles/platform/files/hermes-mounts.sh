#!/bin/sh
# Sourced under sh -e in the privileged observer. Never inspect a covered tree.
mounts() {
  awk -v base="$1" -v expected="$2" -v required="$3" '
    BEGIN {ssd="/var/mnt/hermes"; pool="/var/mnt/dpool"; projects=pool"/hermes-projects"}
    $5==base {
      n++; dev=$3; src=$(NF-1); base_id=$1
      if ($(NF-2)!="xfs" || $4!=(base=="/var" ? "/" : "/mnt")) bad=1
    }
    base=="/var" && $5=="/var/mnt" {bad=1}
    $5==ssd {
      s++; disk=$3; source=$(NF-1); ssd_id=$1
      if ($4!="/mnt/hermes" || $(NF-2)!="xfs") bad=1
    }
    $5==pool {
      p++; zdev=$3; pool_id=$1
      if ($4!="/" || $(NF-2)!="zfs" || $(NF-1)!="dpool") bad=1
    }
    $5==projects {
      h++; child=$3; child_id=$1
      if ($4!="/" || $(NF-2)!="zfs" || $(NF-1)!="dpool/hermes-projects") bad=1
    }
    index($5,ssd"/")==1 || index($5,projects"/")==1 {bad=1}
    END {
      if (bad || n!=1 || p!=1 || s+0<required || s>1 || h+0!=expected ||
          (s && (disk!=dev || source!=src))) exit 1
      print s+0,dev,src,zdev,child,base_id ":" ssd_id ":" pool_id ":" child_id
    }' "$4"
}

# Arguments are the expected projects and minimum SSD mount counts, then mode.
check_views() {
  kubelet=$(pidof kubelet)
  host_view=$(mounts /var "$1" "$2" /proc/1/mountinfo)
  kubelet_view=$(mounts /var/mnt "$1" "$2" "/proc/$kubelet/mountinfo")
  # Devices agree across namespaces. Mount IDs must stay stable within each.
  test "${host_view% *}" = "${kubelet_view% *}"
  for root in /proc/1/root "/proc/$kubelet/root"; do
    for dir in "$root/var/mnt" "$root/var/mnt/dpool"; do
      test -d "$dir"
      test ! -L "$dir"
    done
    ssd=$root/var/mnt/hermes
    projects=$root/var/mnt/dpool/hermes-projects
    test ! -L "$ssd"
    test ! -L "$projects"
    if [ "$1" = 1 ]; then
      test -d "$projects"
    else
      test ! -e "$projects"
    fi
    if [ "${host_view%% *}" = 1 ]; then
      test -d "$ssd"
      if [ "$3" = retire ]; then
        entries=$(find "$ssd" -mindepth 1 -maxdepth 1 -print -quit)
        test -z "$entries"
      fi
    else
      test ! -e "$ssd"
    fi
  done
  echo "mounts $host_view ${kubelet_view##* }"
}
