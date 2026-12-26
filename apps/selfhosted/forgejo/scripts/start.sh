#!/bin/sh
# Run as the rootless image user, bypassing its auto-configuration entrypoint.
set -eu
umask 077
root=/var/lib/gitea
stage=/run/forgejo
identity=$root/.forgejo-identity
host=$root/ssh/ssh_host_ed25519_key
fields='SECRET_KEY INTERNAL_TOKEN JWT_SECRET LFS_JWT_SECRET ACTIONS_ID_TOKEN_KEY INSTALLATION_ID'
mode=${1:-}

fail() {
    echo "Forgejo startup refused: $1" >&2
    exit 1
}

LISTEN=127.0.0.1
ORIGIN=https://git.edgard.org/
ONLINE=false
ACTIONS=true
HOOKS='none'
case "$mode" in
    enroll|verify|private) ;;
    serve) LISTEN=0.0.0.0; ONLINE=true; HOOKS=external ;;
    *) fail mode ;;
esac
if [ "${FORGEJO_DRILL:-false}" = true ]; then
    case "$mode" in private|verify) ;; *) fail drill ;; esac
    ORIGIN=http://127.0.0.1:3000/
    ACTIONS=false
fi
export LISTEN ORIGIN ONLINE HOOKS ACTIONS
export GITEA_APP_INI=$stage/app.ini
mkdir -p /tmp/gitea
envsubst < /bootstrap/app.ini > "$GITEA_APP_INI"

# Copy before checking so a projected Secret refresh cannot change verified bytes.
for key in $fields; do
    cat "/keys/$key" > "$stage/$key" || fail "$key"
    [ -s "$stage/$key" ] || fail "$key"
done

if [ "$mode" = enroll ]; then
    # The operator supplies only the vault identifiers and versions via stdin.
    for key in $fields; do
        read -r name item version || fail metadata
        [ "$name" = "$key" ] || fail metadata
        case "$item" in ''|*[!a-zA-Z0-9]*) fail metadata ;; esac
        case "$version" in ''|*[!0-9]*) fail metadata ;; esac
        echo "ITEM $key $item $version"
    done > "$stage/items"
    contents=$(ls -A "$root") || fail claim
    [ -z "$contents" ] || fail 'nonempty claim'
    mkdir "$root/ssh"
    ssh-keygen -q -t ed25519 -N '' -f "$host"
    mkdir -p "$root/data" "$root/git/repositories" "$root/custom"
    forgejo migrate -c "$GITEA_APP_INI"
fi

[ -d "$root/git/repositories" ] || fail repositories
db=$root/data/forgejo.db
[ -f "$db" ] && [ -s "$db" ] || fail database
[ "$(head -c 15 "$db")" = 'SQLite format 3' ] || fail database
[ -s "$host" ] || fail SSH
cat "$host" > "$stage/host"
ssh-keygen -y -P '' -f "$stage/host" > "$stage/host.pub" || fail SSH
fingerprint=$(ssh-keygen -lf "$stage/host.pub" -E sha256) || fail SSH
fingerprint=${fingerprint#* }
fingerprint=${fingerprint%% *}
for key in $fields; do
    digest=$(sha256sum "$stage/$key") || fail "$key"
    printf '%s %s\n' "$key" "${digest%% *}"
done > "$stage/checks"
printf 'SSH %s\n' "$fingerprint" >> "$stage/checks"

if [ "$mode" = enroll ]; then
    version=$(forgejo --version) || fail version
    version=${version#forgejo version }
    printf 'VERSION %s\n' "${version%%+*}" > "$identity.new"
    cat "$stage/checks" "$stage/items" >> "$identity.new"
    mv "$identity.new" "$identity"
    exit 0
fi

[ -s "$identity" ] || fail identity
# An interrupted write or a duplicate key line cannot be a valid record.
awk '
    NR == 1 { if (NF != 2 || $1 != "VERSION") exit 1; next }
    NR < 9 { if (NF != 2 || seen[$1]++) exit 1; next }
    { if (NF != 4 || $1 != "ITEM" || !seen[$2] || $2 == "SSH" ||
          items[$2]++ || $4 !~ /^[1-9][0-9]*$/) exit 1 }
    END { if (NR != 14) exit 1 }
' "$identity" || fail identity
while read -r name digest; do
    grep -Fxq "$name $digest" "$identity" || fail "$name"
done < "$stage/checks"
[ "$mode" != verify ] || exit 0
exec forgejo -c "$GITEA_APP_INI" web
