#!/bin/sh
# Run as the rootless image user, bypassing its auto-configuration entrypoint.
set +x
set -eu
umask 077
root=/var/lib/gitea
stage=/run/forgejo
identity=$root/.forgejo-identity
host=$root/ssh/ssh_host_ed25519_key
fields='SECRET_KEY INTERNAL_TOKEN JWT_SECRET LFS_JWT_SECRET ACTIONS_ID_TOKEN_KEY INSTALLATION_ID'
# A pre-LAN ConfigMap must reject the new Pod before binding wildcard HTTP.
mode=${1:-}
if [ "$mode" = pod ]; then
    mode=${2:-}
fi
if [ "$mode" = health ]; then
    mode=${MODE:-}
fi

fail() {
    echo "Forgejo startup refused: $1" >&2
    exit 1
}

HTTP_ADDR=127.0.0.1
SSH_LISTEN_HOST=127.0.0.1
SSH_LISTEN_PORT=2222
ORIGIN=https://git.edgard.org/
ONLINE=false
ACTIONS=true
HOOKS='none'
case "$mode" in
    enroll|verify|private) ;;
    serve)
        # Reject wildcard and ambiguous IPv4 spellings before rendering.
        awk 'BEGIN {
            if (split(ENVIRON["POD_IP"], ip, "[.]") != 4) exit 1
            for (i = 1; i <= 4; i++)
                if (ip[i] !~ /^(0|[1-9][0-9]?[0-9]?)$/ || ip[i] > 255) exit 1
            if (ip[1] == 0 || ip[1] == 127 || ip[1] >= 224) exit 1
        }' || fail POD_IP
        HTTP_ADDR=$POD_IP
        SSH_LISTEN_HOST=0.0.0.0
        SSH_LISTEN_PORT=22
        ONLINE=true
        HOOKS=external
        ;;
    *) fail mode ;;
esac
if [ "${FORGEJO_DRILL:-false}" != false ]; then
    case "$mode" in private|verify) ;; *) fail drill ;; esac
    ORIGIN=http://127.0.0.1:3000/
    ACTIONS=false
fi
if [ "$1" = health ]; then
    exec wget -q -O /dev/null "http://$HTTP_ADDR:3000/api/healthz"
fi
export HTTP_ADDR SSH_LISTEN_HOST SSH_LISTEN_PORT ORIGIN ONLINE HOOKS ACTIONS
export GITEA_APP_INI=$stage/app.ini
mkdir -p /tmp/gitea
rm -f "$stage/app.ini.new" "$stage/smtp.curl"
MAIL_ENABLED=false envsubst < /bootstrap/app.ini > "$stage/app.ini.new"
mv "$stage/app.ini.new" "$GITEA_APP_INI"

if [ "$mode" = enroll ]; then
    version=$(forgejo --version) || fail version
    version=${version#forgejo version }
    read -r release || fail version
    [ "$release" = "VERSION ${version%%+*}" ] || fail version
fi

# Copy before checking so a projected Secret refresh cannot change verified bytes.
for key in $fields; do
    cat "/keys/$key" > "$stage/$key" || fail "$key"
    [ -s "$stage/$key" ] || fail "$key"
    digest=$(sha256sum "$stage/$key") || fail "$key"
    if [ "$mode" = enroll ]; then
        read -r name expected || fail metadata
        [ "$name" = "$key" ] && [ "$expected" = "${digest%% *}" ] || fail "$key"
    fi
    printf '%s %s\n' "$key" "${digest%% *}"
done > "$stage/checks"

if [ "$mode" = enroll ]; then
    # Keep the original identity format, including item IDs and versions.
    for key in $fields; do
        read -r name item version || fail metadata
        [ "$name" = "$key" ] || fail metadata
        case "$item" in ''|*[!a-zA-Z0-9]*) fail metadata ;; esac
        case "$version" in ''|0*|*[!0-9]*) fail metadata ;; esac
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
[ -f "$db" ] || fail database
[ -s "$db" ] || fail database
[ "$(head -c 15 "$db")" = 'SQLite format 3' ] || fail database
[ -s "$host" ] || fail SSH
cat "$host" > "$stage/host"
ssh-keygen -y -P '' -f "$stage/host" > "$stage/host.pub" || fail SSH
fingerprint=$(ssh-keygen -lf "$stage/host.pub" -E sha256) || fail SSH
fingerprint=${fingerprint#* }
fingerprint=${fingerprint%% *}
printf 'SSH %s\n' "$fingerprint" >> "$stage/checks"

if [ "$mode" = enroll ]; then
    printf '%s\n' "$release" > "$identity.new"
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

mail_address() {
    # Replace even NUL and trailing newlines before shell substitution.
    address=$(tr -c 'A-Za-z0-9._+@-' '?' < "$1") || return 1
    [ "${#address}" -le 254 ] || return 1
    localpart='[A-Za-z0-9_+-]+'
    label='[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?'
    printf '%s\n' "$address" | grep -Eq "^$localpart([.]$localpart)*@$label([.]$label)+$" || return 1
    printf '%s' "$address"
}

enable_mail() (
    # Pin one Kubernetes projection across all reads, even during rotation.
    cd -P /mail/..data || exit 1
    export LC_ALL=C
    login=$(mail_address login) || exit 1
    sender=$(mail_address from) || exit 1
    password=$(tr -c 'A-Za-z0-9-' '?' < password) || exit 1
    case "$password" in ''|*'?'*) exit 1 ;; esac

    # Only the fixed switch reaches envsubst. Append literal values with the
    # shell builtin in the final [mailer] section of the in-memory file.
    MAIL_ENABLED=true envsubst < /bootstrap/app.ini || exit 1
    printf 'user = "%s:%s"\n' "$login" "$password" > "$stage/smtp.curl" || exit 1
    printf 'FROM = %s\n' "$sender"
)

if [ "$mode" = serve ] && [ "${FORGEJO_MAIL_ENABLED:-false}" = true ]; then
    if ! enable_mail 2>/dev/null > "$stage/app.ini.new" ||
        ! mv "$stage/app.ini.new" "$GITEA_APP_INI"; then
        rm -f "$stage/app.ini.new" "$stage/smtp.curl"
        echo "Forgejo mail disabled: check mail credentials" >&2
    fi
fi
exec forgejo -c "$GITEA_APP_INI" web
