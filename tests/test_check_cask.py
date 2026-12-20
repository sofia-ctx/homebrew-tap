import hashlib
import runpy
import unittest
from pathlib import Path

verify = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/check-cask.py"))[
    "verify"
]


class CheckCaskTest(unittest.TestCase):
    def setUp(self):
        self.version = "1.2.3"
        self.base = f"https://github.com/sofia-ctx/sofia/releases/download/v{self.version}/"
        self.digests = {
            f"sf_{self.version}_{system}_{arch}.tar.gz": hashlib.sha256(
                f"{system}-{arch}".encode()
            ).hexdigest()
            for system in ("darwin", "linux")
            for arch in ("amd64", "arm64")
        }
        self.manifest = "".join(
            f"{digest}  {name}\n" for name, digest in self.digests.items()
        ).encode()
        self.release = {
            "assets": [
                {"name": name, "digest": f"sha256:{digest}"}
                for name, digest in self.digests.items()
            ]
            + [
                {
                    "name": "checksums.txt",
                    "digest": f"sha256:{hashlib.sha256(self.manifest).hexdigest()}",
                }
            ]
        }
        self.cask = "\n".join(
            f'sha256 "{digest}"\nurl "{self.base}{name}"' for name, digest in self.digests.items()
        )

    def test_matches_all_four_artifacts(self):
        self.assertEqual(4, verify(self.cask, self.version, self.release, self.manifest))

    def test_rejects_modified_manifest(self):
        with self.assertRaisesRegex(SystemExit, "Checksum manifest digest differs"):
            verify(self.cask, self.version, self.release, self.manifest + b"\n")

    def test_rejects_wrong_cask_checksum(self):
        wrong = self.cask.replace(next(iter(self.digests.values())), "0" * 64, 1)
        with self.assertRaisesRegex(SystemExit, "Checksum mismatch"):
            verify(wrong, self.version, self.release, self.manifest)

    def test_rejects_missing_release_digest(self):
        self.release["assets"][0].pop("digest")
        with self.assertRaisesRegex(SystemExit, "Checksum mismatch"):
            verify(self.cask, self.version, self.release, self.manifest)

    def test_rejects_unexpected_host(self):
        wrong = self.cask.replace("github.com", "example.org", 1)
        with self.assertRaisesRegex(SystemExit, "Unexpected or duplicate cask artifact"):
            verify(wrong, self.version, self.release, self.manifest)

    def test_rejects_duplicate_artifact(self):
        with self.assertRaisesRegex(SystemExit, "Unexpected or duplicate cask artifact"):
            verify(self.cask + "\n" + self.cask, self.version, self.release, self.manifest)

    def test_rejects_missing_artifact(self):
        incomplete = "\n".join(self.cask.splitlines()[2:])
        with self.assertRaisesRegex(SystemExit, "Missing cask artifacts"):
            verify(incomplete, self.version, self.release, self.manifest)
