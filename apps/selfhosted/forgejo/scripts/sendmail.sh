#!/bin/sh
# Forgejo passes -f FROM -i -- RECIPIENT... and a CRLF message on stdin.
set -eu
[ "$#" -ge 5 ] && [ "$1" = -f ] && [ "$3" = -i ] && [ "$4" = -- ] || exit 64
sender=$2
shift 4
for recipient do
    shift
    set -- "$@" --mail-rcpt "$recipient"
done
# Ignore user curl settings. Refuse cleartext even if STARTTLS is not offered.
exec /usr/bin/curl -q --silent --ssl-reqd --noproxy '*' --max-time 50 \
    --config /run/forgejo/smtp.curl --url smtp://smtp.mail.me.com:587 \
    --mail-from "$sender" "$@" --upload-file -
