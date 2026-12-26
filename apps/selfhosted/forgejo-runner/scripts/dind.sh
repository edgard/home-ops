#!/bin/sh
set -eu

# The cache listens on all addresses. Block both ports on the pod uplink,
# leaving loopback and Docker bridges available. The pod network survives
# sidecar restarts, so don't accumulate duplicate rules.
block_cache() {
  set -- "$1" INPUT -i eth0 -p tcp --dport 18080:18081 -j DROP
  firewall=$1
  shift
  "$firewall" -C "$@" 2>/dev/null || "$firewall" -I "$@"
}
block_cache iptables
if grep -q . /proc/net/if_inet6 2>/dev/null; then
  block_cache ip6tables
fi

# Never reuse a listener name after a crash. A stale poller cannot connect
# to a new engine, even during the interval between health checks.
session=$(cat /proc/sys/kernel/random/uuid)
cp /usr/local/bin/docker /run/dind/docker.new
mv /run/dind/docker.new /run/dind/docker
echo "$session" >/run/dind/session.new
mv /run/dind/session.new /run/dind/session

# Passing dockerd explicitly prevents the entrypoint adding a TCP listener.
mtu=$(cat /sys/class/net/eth0/mtu)
exec dockerd-entrypoint.sh dockerd \
  --host="unix:///run/dind/$session.sock" --group=1000 \
  --label="forgejo.pod=${POD_UID:?}" --label="forgejo.session=$session" \
  --mtu="$mtu" --default-network-opt="bridge=com.docker.network.driver.mtu=$mtu"
