set -eu
umask 077
mode=$1
set -- s3 --endpoint=backup-store.backup-system.svc:8080 --disable-tls --region=us-east-1 \
    --bucket=backups --prefix=workstations/
if [ "$mode" = hermes ]; then
    kopia repository connect "$@" --override-username=documents --override-hostname=hermes
    exec python /scripts/hermes_capture.py capture
fi
set -- "$@" --override-username=maintenance --override-hostname=homelab
case "$mode" in
    init) kopia repository create "$@" ;;
    maintenance) kopia repository connect "$@" ;;
    snapshots)
        kopia repository connect "$@" --readonly
        exec kopia snapshot list --all --show-identical --json > /work/snapshots.json
        ;;
    *) exit 2 ;;
esac
# Refuse policy or expiration changes if the operator transferred ownership.
owner=$(kopia maintenance info | sed -n 's/^Owner: //p')
[ "$owner" = maintenance@homelab ] || { echo 'Unexpected Kopia maintenance owner' >&2; exit 1; }
kopia policy set --global --keep-latest=0 --keep-hourly=0 --keep-daily=30 --keep-weekly=0 --keep-monthly=12 --keep-annual=0
if [ "$mode" = maintenance ]; then
    kopia snapshot expire --all --delete
    exec kopia maintenance run --full
fi
