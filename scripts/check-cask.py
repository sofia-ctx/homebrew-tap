#!/usr/bin/env python3
"""Verify the generated sf cask against the published release metadata."""

import hashlib
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen


def fetch(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "sofia-tap-verification"})
    with urlopen(request, timeout=30) as response:
        return response.read()


def main() -> None:
    path = Path(__file__).resolve().parents[1] / "Casks" / "sf.rb"
    cask = path.read_text(encoding="utf-8")
    version_match = re.search(r'^\s*version "([0-9]+\.[0-9]+\.[0-9]+)"$', cask, re.M)
    if version_match is None:
        raise SystemExit("The cask does not declare a stable release version")
    version = version_match.group(1)
    base = f"https://github.com/sofia-ctx/sofia/releases/download/v{version}/"
    release = json.loads(fetch(f"https://api.github.com/repos/sofia-ctx/sofia/releases/tags/v{version}"))
    assets = {asset["name"]: asset for asset in release["assets"]}
    manifest = fetch(base + "checksums.txt")
    if assets["checksums.txt"]["digest"] != "sha256:" + hashlib.sha256(manifest).hexdigest():
        raise SystemExit("Checksum manifest digest differs from the release metadata")
    checksums = {name: digest for digest, name in (line.split() for line in manifest.decode().splitlines())}

    expected = {
        f"sf_{version}_{system}_{arch}.tar.gz"
        for system in ("darwin", "linux")
        for arch in ("amd64", "arm64")
    }
    seen = set()
    for digest, url in re.findall(r'sha256 "([a-f0-9]{64})"\s+url "([^"]+)"', cask):
        url = url.replace("#{version}", version)
        name = url.removeprefix(base)
        if name not in expected or url != base + name or name in seen:
            raise SystemExit(f"Unexpected or duplicate cask artifact: {url}")
        if checksums.get(name) != digest or assets[name]["digest"] != "sha256:" + digest:
            raise SystemExit(f"Checksum mismatch for {name}")
        seen.add(name)

    if seen != expected:
        raise SystemExit(f"Missing cask artifacts: {', '.join(sorted(expected - seen))}")
    print(f"Verified {len(seen)} cask artifacts for sf {version}")


if __name__ == "__main__":
    main()
