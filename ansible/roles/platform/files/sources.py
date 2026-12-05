"""Export the committed deployment inputs, independently of the checkout and index."""

import io
import json
import subprocess
import sys
import tarfile
from pathlib import Path


def export_sources(repo, destination):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    revision = git("rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    archive = git("archive", "--format=tar", revision, "--", "apps", "argocd")
    paths = []
    with tarfile.open(fileobj=io.BytesIO(archive)) as files:
        for member in files:
            if not (member.isdir() or member.isfile()):
                raise ValueError(f"Unsupported deployment source: {member.name}")
            files.extract(member, destination, filter="data")
            if member.isfile():
                paths.append(member.name)
    return {"revision": revision, "paths": paths}


if __name__ == "__main__":
    print(json.dumps(export_sources(Path(sys.argv[1]), Path(sys.argv[2]))))
