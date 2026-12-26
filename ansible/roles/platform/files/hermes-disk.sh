#!/bin/bash
# Runs offline in a short-lived pod with only the two verified directories.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
umask 077
fail() { echo "$*" >&2; exit 1; }
check_mounts() {
  test "$(cat /proc/sys/kernel/random/boot_id)" = "$BOOT"
  awk '$5=="/ssd" && $4=="/mnt/hermes" && $(NF-2)=="xfs" {ssd++}
       $5=="/hdd" && $4=="/" && $(NF-2)=="zfs" && $(NF-1)=="dpool/hermes-projects" {hdd++}
       /^.* (\/ssd|\/hdd)\// {nested=1}
       END {exit !(ssd==1 && hdd==1 && !nested)}' /proc/self/mountinfo || fail "Wrong disk mounts"
}
check_mounts
gib=$((1<<30))
budget() {
  local dir=$1 size=$2 spare=$3 file=$4 total available blocks=0
  read -r total available < <(df -B1 --output=size,avail "$dir" | tail -1)
  if [[ -f $file && ! -L $file ]]; then blocks=$(stat -c %b "$file"); fi
  if [[ $dir == /ssd ]]; then spare=$((spare + total * 3 / 10)); fi
  local remaining=$((available - spare - size*gib + blocks*512))
  (( remaining >= 0 )) || fail "$dir short by $((-remaining)) bytes after reserve and pending allocations"
}
budget /ssd 128 "$((8*gib + EPHEMERAL))" "/ssd/$ROOT_DIR/disk.img"
budget /hdd 512 "$((8*gib + THIN))" "/hdd/$PROJECTS_DIR/disk.img"
apt-get -qq update
apt-get -qq install --no-install-recommends ca-certificates curl qemu-utils e2fsprogs gdisk fdisk >/dev/null
disk() {
  local dir=$1 size=$2 expect=$3 file="$1/disk.img" tmp="$1/disk.partial" id
  check_mounts
  [[ ! -L $dir && ! -L $file ]] || fail "Unexpected link at $dir"
  if [[ $expect == new ]]; then
    [[ ! -e $dir ]] || fail "Existing $dir requires inspection and its recorded UUID"
    mkdir -m 0700 "$dir"
    if [[ $size == 128 ]]; then
      local build=20261217-2695
      local digest=9f1a8c1fbca490070086a4c815400a9e6da6815aabe14cc855f295177feb51b4d24eb88beeafcd8979231f7b0571b03cea264aa4a1c4eb8e18fcbcf8fb953c96
      curl --proto '=https' -fsSL --max-filesize 2147483648 -o /tmp/debian.qcow2 \
        "https://cloud.debian.org/images/cloud/trixie/$build/debian-13-generic-amd64-$build.qcow2"
      echo "$digest  /tmp/debian.qcow2" | sha512sum -c -
      qemu-img convert -f qcow2 -O raw /tmp/debian.qcow2 "$tmp"
      truncate -s 128G "$tmp"
      # Debian boots by PARTUUID. Change only the GPT disk GUID.
      original_partuuid=$(sfdisk --part-uuid "$tmp" 1)
      sgdisk -e -U R "$tmp"
      test "$(sfdisk --part-uuid "$tmp" 1)" = "$original_partuuid"
    else
      truncate -s 512G "$tmp"
      mkfs.ext4 -q -L projects "$tmp"
    fi
    chown 107:107 "$tmp" "$dir"
    sync -f "$tmp"
    check_mounts
    mv -nT "$tmp" "$file"
    test ! -e "$tmp"
    sync -f "$dir"
  fi
  [[ -f $file && $(stat -c '%u:%h:%s' "$file") == "107:1:$((size*gib))" && $(stat -c %u "$dir") == 107 ]] || fail "Wrong owner, type or size at $dir"
  if [[ $size == 128 ]]; then
    test "$(blkid -p -s PTTYPE -o value "$file")" = gpt
    sfdisk --verify "$file"
    id=$(blkid -p -s PTUUID -o value "$file")
  else
    test "$(blkid -p -s TYPE -o value "$file")" = ext4
    e2fsck -fn "$file"
    id=$(blkid -p -s UUID -o value "$file")
  fi
  echo "disk $dir $id"
  [[ -n $id && ( $expect == new || $id == "$expect" ) ]] || fail "Unexpected identity at $dir"
}
disk "/ssd/$ROOT_DIR" 128 "$ROOT_ID"
disk "/hdd/$PROJECTS_DIR" 512 "$PROJECTS_ID"
awk '$5=="/ssd" {print "ssd-source",$(NF-1)}' /proc/self/mountinfo
