#!/bin/bash
# Runs offline in a short-lived pod with only the two verified directories.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
umask 077
fail() { echo "$*" >&2; exit 1; }
check_mounts() {
  test "$(cat /proc/sys/kernel/random/boot_id)" = "$BOOT"
  awk -v disk="$SSD_DEV" -v src="$SSD_SOURCE" -v pool="$PROJECTS_DEV" '
    $5=="/ssd" {ssd++; if ($3!=disk || $4!="/mnt/hermes" || $(NF-2)!="xfs" || $(NF-1)!=src) bad=1}
    $5=="/hdd" {hdd++; if ($3!=pool || $4!="/" || $(NF-2)!="zfs" || $(NF-1)!="dpool/hermes-projects") bad=1}
    $5 ~ "^/(ssd|hdd)/" {bad=1}
    END {exit !(ssd==1 && hdd==1 && !bad)}' /proc/self/mountinfo || fail "Wrong disk mounts"
}

gib=$((1<<30))
budget() {
  local dir=$1 size=$2 spare=$3 file=$4/disk.img total available blocks=0
  if [[ $5 == new && $action != prepare ]]; then file=$4/disk.partial; fi
  read -r total available < <(df -B1 --output=size,avail "$dir" | tail -1)
  if [[ -f $file && ! -L $file ]]; then blocks=$(stat -c %b "$file"); fi
  if [[ $dir == /ssd ]]; then spare=$((spare + total * 3 / 10)); fi
  local remaining=$((available - spare - size*gib + blocks*512))
  (( remaining >= 0 )) || fail "$dir short by $((-remaining)) bytes after reserve and pending allocations"
}

debian() {
  local file=$1 guid=$2 build=20261217-2695 original
  local digest=9f1a8c1fbca490070086a4c815400a9e6da6815aabe14cc855f295177feb51b4d24eb88beeafcd8979231f7b0571b03cea264aa4a1c4eb8e18fcbcf8fb953c96
  curl --proto '=https' -fsSL --max-filesize 2147483648 -o /tmp/debian.qcow2 \
    "https://cloud.debian.org/images/cloud/trixie/$build/debian-13-generic-amd64-$build.qcow2"
  echo "$digest  /tmp/debian.qcow2" | sha512sum -c -
  qemu-img convert -f qcow2 -O raw /tmp/debian.qcow2 "$file"
  truncate -s 128G "$file"
  # Debian boots by PARTUUID. Change only the GPT disk GUID.
  original=$(sfdisk --part-uuid "$file" 1)
  sgdisk -e -U "$guid" "$file"
  test "$(sfdisk --part-uuid "$file" 1)" = "$original"
}

masks() {
  local fs=$1 dir=$2 unit info
  shift 2
  # A persistent control directory has higher priority than the usual unit path.
  info=$(debugfs -R "stat $dir.control" "$fs" 2>&1)
  [[ $info == *": File not found by ext2_lookup"* ]] || fail "Inspect $dir.control"
  for unit in "$@"; do
    info=$(debugfs -R "stat $dir/$unit" "$fs" 2>/dev/null)
    grep -qx 'Fast link dest: "/dev/null"' <<< "$info" || fail "Missing offline mask: $dir/$unit"
  done
}

quarantine() {
  local fs=$1 uid
  uid=$(debugfs -R 'cat /etc/passwd' "$fs" 2>/dev/null |
    awk -F: '$1=="hermes" && $6=="/home/hermes" {print $3}')
  [[ $uid =~ ^[1-9][0-9]*$ ]] || fail "Unknown Hermes account"
  masks "$fs" /etc/systemd/system "user@$uid.service" user@.service timers.target \
    cron.service anacron.service anacron.timer atd.service tailscaled.service \
    hermes-gateway.service hermes-health.service hermes-health.timer \
    docker.service docker.socket containerd.service hermes-export.timer hermes-export.service
  masks "$fs" /home/hermes/.config/systemd/user timers.target hermes-gateway.service \
    hermes-health.timer hermes-health.service hermes-screen.service docker.service docker.socket
}

verify() {
  local file=$1 size=$2 expect=$3 id start sectors offset bytes length fs
  if [[ $size == 128 ]]; then
    test "$(blkid -p -s PTTYPE -o value "$file")" = gpt
    sfdisk --verify "$file"
    id=$(blkid -p -s PTUUID -o value "$file")
    read -r start sectors < <(partx -g -n 1 -o START,SECTORS "$file")
    (( start >= 34 && sectors > 0 && start + sectors <= size*gib/512 - 33 ))
    offset=$((start*512))
    bytes=$((sectors*512))
    test "$(blkid -p -O "$offset" -S "$bytes" -s TYPE -o value "$file")" = ext4
    length=$(blkid -p -O "$offset" -S "$bytes" -s FSSIZE -o value "$file")
    (( length > 0 && length <= bytes ))
    fs="$file?offset=$offset"
  else
    test "$(blkid -p -s TYPE -o value "$file")" = ext4
    id=$(blkid -p -s UUID -o value "$file")
    fs=$file
  fi
  [[ -n $id && ( $expect == new || $id == "$expect" ) ]] || fail "Unexpected disk identity"
  e2fsck -fn "$fs" >/dev/null 2>&1 || fail "Offline ext4 check failed: $file"
  if [[ $size == 128 && $action == bind ]]; then
    if [[ $RESCUE == true ]]; then
      quarantine "$fs"
    else
      debian /tmp/pristine "$id"
      qemu-img compare -q -f raw -F raw /tmp/pristine "$file" || fail "Retained OS requires offline rescue"
    fi
  fi
  echo "disk $(dirname "$file") $id"
}

# A new directory stays private to root until both disks pass inspection.
target() {
  local dir=$1 size=$2 expect=$3 name=$4 file="$1/disk.img" owner=107
  [[ ! -L $dir && ! -L $file ]] || fail "Unexpected link at $dir"
  if [[ $expect == new ]]; then
    [[ ! -e $file ]] || fail "Unexpected existing disk at $dir"
    file="$dir/disk.partial"
    owner=0
    if [[ $action == prepare ]]; then
      [[ ! -e $dir ]] || fail "Existing $dir requires inspection"
      return
    fi
  fi
  [[ -d $dir && $(stat -c %u "$dir") == "$owner" && -f $file && ! -L $file &&
    $(stat -c '%u:%h:%s' "$file") == "107:1:$((size*gib))" ]] || fail "Wrong owner, type or size at $dir"
  if [[ $action == prepare || $action == bind ]]; then
    verify "$file" "$size" "$expect"
    stamp "$dir" "$file" > "/tmp/$name.stamp"
  else
    stamp "$dir" "$file" | cmp - "/tmp/$name.stamp"
  fi
}

stamp() {
  stat -c '%d:%i:%s:%z' "$@"
}

stage() {
  local dir=$1 size=$2 name=$3 file="$1/disk.partial"
  check_mounts
  mkdir -m 0700 "$dir"
  if [[ $size == 128 ]]; then
    debian "$file" R
  else
    truncate -s 512G "$file"
    mkfs.ext4 -q -L projects "$file"
  fi
  chown 107:107 "$file"
  sync -f "$file"
  verify "$file" "$size" new
  stamp "$dir" "$file" > "/tmp/$name.stamp"
}

publish() {
  local dir=$1
  check_mounts
  # link(2) fails atomically on any existing destination, including a symlink.
  ln -T "$dir/disk.partial" "$dir/disk.img"
  unlink "$dir/disk.partial"
  chown 107:107 "$dir"
  sync -f "$dir"
}

action=$1
root=/ssd/$ROOT_DIR
projects=/hdd/$PROJECTS_DIR
check_mounts
if [[ $action == projects && $ROOT_ID == new ]]; then
  ROOT_ID=published
fi
budget /ssd 128 "$((8*gib + $2))" "$root" "$ROOT_ID"
budget /hdd 512 "$((8*gib + $3))" "$projects" "$PROJECTS_ID"
if [[ $action == prepare || $action == bind ]]; then
  apt-get -qq update
  apt-get -qq install --no-install-recommends ca-certificates curl qemu-utils e2fsprogs gdisk fdisk util-linux diffutils >/dev/null
  check_mounts
fi
target "$root" 128 "$ROOT_ID" root
target "$projects" 512 "$PROJECTS_ID" projects
case "$action" in
  prepare)
    if [[ $ROOT_ID == new ]]; then stage "$root" 128 root; fi
    if [[ $PROJECTS_ID == new ]]; then stage "$projects" 512 projects; fi
    ;;
  root)
    test "$ROOT_ID" = new
    publish "$root"
    stamp "$root" "$root/disk.img" > /tmp/root.stamp
    ;;
  projects)
    test "$PROJECTS_ID" = new
    publish "$projects"
    ;;
  bind|check) ;;
  *) fail "Unknown disk operation" ;;
esac
