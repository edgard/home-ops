"""The vendored KubeVirt/CDI release manifests must stay byte-identical."""

import hashlib


def test_vendored_manifests_match_pinned_release_checksums(repo_root):
    manifests = repo_root / "apps/platform-system/kubevirt/manifests"
    checksums = (manifests / "checksums.sha256").read_text().splitlines()
    checked = 0
    for line in checksums:
        if not line.strip():
            continue
        digest, name = line.split("  ", 1)
        data = (manifests / name.strip()).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest, (
            f"{name} no longer matches its pinned release checksum"
        )
        checked += 1
    assert checked == 4
