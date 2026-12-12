#!/bin/sh
set -eu
umask 077
for id in "$ROOT_ACCESS_KEY" "$VELERO_ID" "$WORKSTATIONS_ID"; do
  case "$id" in ""|*[!A-Za-z0-9_-]*) echo "Invalid gateway access key ID" >&2; exit 1 ;; esac
done
test "$ROOT_ACCESS_KEY" != "$VELERO_ID"
test "$ROOT_ACCESS_KEY" != "$WORKSTATIONS_ID"
test "$VELERO_ID" != "$WORKSTATIONS_ID"
mkdir -p /store/buckets /run/gateway/iam
export ADMIN_ACCESS_KEY_ID="$ROOT_ACCESS_KEY" ADMIN_SECRET_ACCESS_KEY="$ROOT_SECRET_KEY"
export AWS_ACCESS_KEY_ID="$ROOT_ACCESS_KEY" AWS_SECRET_ACCESS_KEY="$ROOT_SECRET_KEY"
export ADMIN_ENDPOINT_URL=http://127.0.0.1:8081 AWS_ENDPOINT_URL=http://127.0.0.1:8080
export AWS_DEFAULT_REGION=us-east-1 AWS_EC2_METADATA_DISABLED=true AWS_PAGER=
/run/gateway/versitygw --port 127.0.0.1:8080 --admin-port 127.0.0.1:8081 \
  --iam-dir /run/gateway/iam posix /store/buckets &
gateway=$!
trap 'kill "$gateway" 2>/dev/null || true; wait "$gateway" || true' EXIT
for delay in 1 1 1 2 3; do
  if /run/gateway/versitygw admin list-users >/dev/null 2>&1; then break; fi
  kill -0 "$gateway"
  sleep "$delay"
done

account() {
  if ! /run/gateway/versitygw admin create-user -a "$1" -s "$2" -r user >/dev/null 2>&1; then
    /run/gateway/versitygw admin update-user -a "$1" -s "$2" -r user >/dev/null
  fi
}
account "$VELERO_ID" "$VELERO_SECRET"
account "$WORKSTATIONS_ID" "$WORKSTATIONS_SECRET"
if ! aws s3api head-bucket --bucket backups >/dev/null 2>&1; then
  aws s3api create-bucket --bucket backups >/dev/null
fi
sed -e "s/@VELERO@/$VELERO_ID/g" -e "s/@WORKSTATIONS@/$WORKSTATIONS_ID/g" \
  /scripts/bucket-policy.json > /run/gateway/policy.json
aws s3api put-bucket-policy --bucket backups --policy file:///run/gateway/policy.json