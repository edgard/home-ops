#!/bin/sh
# Invoked inside the terraform SecretSpec scope. Plans may contain credentials.
set -eu
case "${1:-}" in plan|apply) ;; *) exit 2 ;; esac
: "${AWS_ACCESS_KEY_ID:?}" "${AWS_SECRET_ACCESS_KEY:?}"
: "${TF_VAR_cloudflare_api_token:?}" "${TF_VAR_cloudflare_zone_id:?}"
: "${TF_VAR_tailscale_client_id:?}" "${TF_VAR_tailscale_client_secret:?}"

cd "${TERRAFORM_DIR:?}"
tofu=${TOFU_BINARY_PATH:-tofu}
export TF_IN_AUTOMATION=1 TF_WORKSPACE=default
unset TF_LOG TF_LOG_CORE TF_LOG_PROVIDER TF_LOG_PATH
umask 077
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 1' HUP INT TERM
phase=init
fail() { echo "OpenTofu $phase failed. Detailed output is suppressed to protect credentials." >&2; exit 1; }

"$tofu" init -input=false >/dev/null 2>&1 || fail
phase=plan
result=0
"$tofu" plan -input=false -detailed-exitcode -out="$scratch/plan" >/dev/null 2>&1 || result=$?
case "$result" in
  0) echo 'OpenTofu found no changes.' ;;
  2)
    if [ "$1" = apply ]; then
      phase=apply
      "$tofu" apply -input=false "$scratch/plan" >/dev/null 2>&1 || fail
      echo 'OpenTofu applied the planned changes.'
    else
      echo 'OpenTofu found changes.'
    fi ;;
  *) fail ;;
esac
