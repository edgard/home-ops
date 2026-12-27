"""Fence the verifier's own network namespace before the restored data is read."""

import ipaddress
import json
import os
import socket
import subprocess


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def probe(targets, blocked):
    for address, port in targets:
        try:
            with socket.create_connection((address, port), timeout=3):
                require(not blocked, "TCP isolation failed")
        except TimeoutError:
            require(blocked, "TCP control unreachable before isolation")

    dns = subprocess.run(
        [
            "dig",
            "+short",
            "+tries=1",
            "+time=3",
            "kubernetes.default.svc.cluster.local.",
            "A",
        ],
        capture_output=True,
        text=True,
    )
    if blocked:
        require(dns.returncode == 9, "DNS isolation unproven")
    else:
        require(
            dns.returncode == 0
            and os.environ["KUBERNETES_SERVICE_HOST"] in dns.stdout.splitlines(),
            "DNS baseline failed",
        )


def fence(ipv4, port):
    targets = [(ipv4, 443), ("fe80::2%test0", port)]
    probe(targets, blocked=False)
    # Exclusive creation fails on a previous or partial installation.
    subprocess.run(
        ["nft", "-f", "-"],
        text=True,
        check=True,
        input=f"""
create table inet forgejo
add chain inet forgejo input {{ type filter hook input priority 0; policy drop; }}
add chain inet forgejo output {{ type filter hook output priority 0; policy drop; }}
add chain inet forgejo forward {{ type filter hook forward priority 0; policy drop; }}
add rule inet forgejo input iifname "lo" accept
add rule inet forgejo output oifname "lo" accept
add counter inet forgejo ipv4_blocked
add counter inet forgejo ipv6_blocked
add counter inet forgejo dns_blocked
add rule inet forgejo output ip daddr {ipv4} tcp dport 443 counter name ipv4_blocked drop
add rule inet forgejo output ip6 daddr fe80::2 tcp dport {port} counter name ipv6_blocked drop
add rule inet forgejo output udp dport 53 counter name dns_blocked drop
""",
    )
    for family, address in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
        with socket.socket(family) as listener:
            listener.bind((address, 0))
            listener.listen()
            with socket.create_connection(
                (address, listener.getsockname()[1]), timeout=3
            ):
                pass
    probe(targets, blocked=True)
    rules = subprocess.check_output(["nft", "-j", "list", "table", "inet", "forgejo"])
    table = json.loads(rules)["nftables"]
    hooks = {i["chain"]["hook"]: i["chain"]["policy"] for i in table if "chain" in i}
    require(
        hooks == dict.fromkeys(("input", "output", "forward"), "drop"), "Unsafe rules"
    )
    drops = {
        i["counter"]["name"]
        for i in table
        if i.get("counter", {}).get("packets", 0) > 0
    }
    require(
        drops == {"ipv4_blocked", "ipv6_blocked", "dns_blocked"},
        "Missing control drops",
    )


def main():
    require(
        os.environ["DRILL_NAMESPACE"].startswith("forgejo-drill-"), "Wrong namespace"
    )
    ipv4 = ipaddress.IPv4Address(os.environ["CONTROL_IPV4"])
    require(
        not (ipv4.is_loopback or ipv4.is_unspecified or ipv4.is_multicast),
        "Invalid control",
    )
    # Scoped link-local addresses exercise both ends even on an IPv4-only site.
    subprocess.run(
        ["ip", "-batch", "-"],
        text=True,
        check=True,
        input="""
link add test0 type veth peer name test1
link set test0 up
link set test1 up
address add fe80::1/64 dev test0 nodad
address add fe80::2/64 dev test1 nodad
""",
    )
    try:
        with socket.socket(socket.AF_INET6) as peer:
            peer.bind(("fe80::2", 0, 0, socket.if_nametoindex("test1")))
            peer.listen()
            fence(str(ipv4), peer.getsockname()[1])
    finally:
        subprocess.run(["ip", "link", "delete", "test0"], check=True)
    print("Loopback and isolation verified")


if __name__ == "__main__":
    main()
