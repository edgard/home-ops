#!/bin/sh
set -eu

# This init container has NET_ADMIN only in its pod network namespace.
# No app, credential, or persistent workspace is mounted here.
t3_rule=
case "$1" in
    hermes)
        listeners=8080
        bundle=/etc/agent-trust/ca-bundle.crt
        issuer=/etc/t3-ca/tls.crt
        cp /etc/ssl/certs/ca-certificates.crt "$bundle"
        # A missing or stale T3 endpoint must not block assistant startup.
        # Verify the reserved address with the dedicated issuer alone.
        if [ -s "$issuer" ] &&
            [ "$(getent hosts t3.edgard.org | awk 'NR==1 {print $1}')" = 10.96.0.53 ] &&
            timeout 5 openssl s_client -connect 10.96.0.53:443 \
                -servername t3.edgard.org -verify_hostname t3.edgard.org \
                -verify_return_error -CAfile "$issuer" -no-CApath -no-CAstore \
                </dev/null >/dev/null 2>&1; then
            cat "$issuer" >>"$bundle"
            t3_rule="ip daddr 10.96.0.53 tcp dport 443 accept"
        else
            echo 'T3 unavailable or untrusted. Restart Hermes after recovery to enable delegation.' >&2
        fi
        ;;
    t3) listeners="3773, 8443" ;;
    *) exit 1 ;;
esac

# Install both chains atomically. An init retry can reuse the same namespace.
# The cluster is IPv4-only. Drop external IPv6, including mapped tunnel routes.
nft -f - <<EOF
add table inet agent
delete table inet agent
table inet agent {
    chain input {
        type filter hook input priority filter; policy drop;
        iifname "lo" accept
        ct state established,related accept
        tcp dport { $listeners } accept
    }
    chain output {
        type filter hook output priority filter; policy drop;
        oifname "lo" accept
        ct state established,related accept
        ip daddr 10.96.0.10 udp dport 53 accept
        ip daddr 10.96.0.10 tcp dport 53 accept
        $t3_rule
        ip daddr { 0.0.0.0/8, 10.0.0.0/8, 100.64.0.0/10, 127.0.0.0/8,
                   169.254.0.0/16, 172.16.0.0/12, 192.0.0.0/24, 192.0.2.0/24,
                   192.88.99.0/24, 192.168.0.0/16, 198.18.0.0/15, 198.51.100.0/24,
                   203.0.113.0/24, 224.0.0.0/4, 240.0.0.0/4 } reject
        meta nfproto ipv4 tcp dport { 80, 443 } accept
    }
}
EOF
