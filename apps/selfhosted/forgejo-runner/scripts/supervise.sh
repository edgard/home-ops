#!/bin/sh
set -efu
umask 077

# Never leave a poller running after an error. Kubernetes retries failed
# checks with backoff, even on a runner-only restart with an old daemon.
stop() {
  status=$?
  rm -f /tmp/ready
  if [ -n "${poller:-}" ]; then
    kill "$poller" 2>/dev/null || true
    wait "$poller" || true
  fi
  if [ "$status" -ne 0 ]; then
    echo "Runner stopped during $phase. No further work will be fetched." >&2
  fi
}
phase="configuration"
trap stop EXIT
trap 'exit 0' TERM INT
rm -f /tmp/ready

unset DOCKER_CONTEXT DOCKER_CONFIG DOCKER_CERT_PATH DOCKER_TLS DOCKER_TLS_VERIFY DOCKER_API_VERSION
docker_cli() {
  timeout 120 /run/dind/docker --config /config --host "$DOCKER_HOST" "$@"
}

verify_engine() {
  [ -S "$socket" ] && [ "$(cat /run/dind/session)" = "$session" ] || return 1
  labels=$(timeout 5 /run/dind/docker --config /config --host "$DOCKER_HOST" info \
    --format '{{range .Labels}}{{println .}}{{end}}') || return 1
  echo "$labels" | grep -Fxq "forgejo.pod=${POD_UID:?}" &&
    echo "$labels" | grep -Fxq "forgejo.session=$session"
}

clean() {
  phase="engine verification"
  verify_engine
  phase="cleanup"
  ids=$(docker_cli container ls -aq)
  for id in $ids; do
    docker_cli container rm --force --volumes "$id" >/dev/null
  done
  docker_cli system prune --all --force --volumes >/dev/null
  # System prune skips named volumes, including Buildx builder state.
  docker_cli volume prune --all --force >/dev/null
  find /work -mindepth 1 -maxdepth 1 -exec rm -rf -- {} +
  phase="empty inventory check"
  inventory=$(
    set -e
    docker_cli container ls -aq
    docker_cli image ls -aq
    docker_cli volume ls -q
    docker_cli network ls --filter type=custom -q
    find /work -mindepth 1 -maxdepth 1 -print
  )
  [ -z "$inventory" ]
  usage=$(docker_cli system df --format '{{.Type}} {{.TotalCount}}')
  echo "$usage" | grep -Fxq "Build Cache 0"
  verify_engine
}

uuid=$(cat /credentials/uuid)
case "$uuid" in *[!0-9a-f-]*) exit 1 ;; esac
echo "$uuid" | grep -Eq '^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$'
[ -s /credentials/token ]
cat /config/runner.yaml >/tmp/runner.yaml
cat >>/tmp/runner.yaml <<EOF

server:
  connections:
    owner:
      url: https://git.edgard.org
      uuid: "$uuid"
      token_url: file:/credentials/token
EOF

# Startup may precede the native sidecar's listener.
phase="Docker startup"
attempt=0
while :; do
  if [ -s /run/dind/session ]; then
    session=$(cat /run/dind/session)
    case "$session" in *[!0-9a-f-]*) exit 1 ;; esac
    [ "${#session}" -eq 36 ]
    socket=/run/dind/$session.sock
    export DOCKER_HOST="unix://$socket"
    if verify_engine; then break; fi
  fi
  attempt=$((attempt + 1))
  [ "$attempt" -lt 60 ]
  sleep 1
done

while :; do
  clean
  phase="single-job execution"
  mkdir -p "$HOME" "$TMPDIR"
  forgejo-runner one-job --wait --config /tmp/runner.yaml &
  poller=$!
  echo "$session" >/tmp/ready
  while kill -0 "$poller" 2>/dev/null; do
    verify_engine
    sleep 2
  done
  rm -f /tmp/ready
  wait "$poller"
  unset poller
done
