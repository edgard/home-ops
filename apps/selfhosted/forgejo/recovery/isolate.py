"""Fence the verifier's own network namespace before the restored data is read."""

import json
import os
import socket
import subprocess


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def probe(blocked):
    for address in (os.environ["KUBERNETES_SERVICE_HOST"], "192.168.1.241", "1.1.1.1"):
        try:
            with socket.create_connection((address, 443), timeout=3):
                require(not blocked, f"Outbound traffic reached {address}")
        except TimeoutError:
            require(blocked, f"Unreachable before isolation: {address}")

    dns = subprocess.run(
        [
            "dig",
            "+short",
            "+tries=1",
            "+time=3",
            "kubernetes.default.svc.cluster.local.",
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


require(os.environ["DRILL_NAMESPACE"].startswith("forgejo-drill-"), "Wrong namespace")
probe(blocked=False)

# Create an exclusive table. A previous attempt or a partial install must fail.
subprocess.run(
    ["nft", "-f", "-"],
    text=True,
    check=True,
    input="""
create table inet forgejo
add chain inet forgejo input { type filter hook input priority 0; policy drop; }
add chain inet forgejo output { type filter hook output priority 0; policy drop; }
add chain inet forgejo forward { type filter hook forward priority 0; policy drop; }
add rule inet forgejo input iifname "lo" accept
add rule inet forgejo output oifname "lo" accept
add counter inet forgejo ipv6_blocked
add rule inet forgejo output meta nfproto ipv6 counter name ipv6_blocked drop
""",
)
rules = subprocess.check_output(["nft", "-j", "list", "table", "inet", "forgejo"])
hooks = {
    item["chain"]["hook"]: item["chain"]["policy"]
    for item in json.loads(rules)["nftables"]
    if "chain" in item
}
require(hooks == dict.fromkeys(("input", "output", "forward"), "drop"), "Unsafe rules")
for family, address in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
    with socket.socket(family) as listener:
        listener.bind((address, 0))
        listener.listen()
        with socket.create_connection((address, listener.getsockname()[1]), timeout=3):
            pass
# Prove a non-loopback IPv6 drop even on a single-stack cluster.
subprocess.run(
    ["ip", "-batch", "-"],
    text=True,
    check=True,
    input="""
link add test0 type veth peer name test1
link set test0 up
link set test1 up
address add 2001:db8::1/64 dev test0 nodad
""",
)
try:
    with socket.create_connection(("2001:db8::2", 443), timeout=1):
        raise SystemExit("IPv6 connection escaped")
except TimeoutError:
    pass
subprocess.run(["ip", "link", "delete", "test0"], check=True)
counter = subprocess.check_output(
    ["nft", "-j", "list", "counter", "inet", "forgejo", "ipv6_blocked"]
)
require(
    any(
        i.get("counter", {}).get("packets", 0) > 0
        for i in json.loads(counter)["nftables"]
    ),
    "No IPv6 drop observed",
)
probe(blocked=True)
print("Loopback and isolation verified")
