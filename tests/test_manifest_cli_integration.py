import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ManifestCliIntegrationTests(unittest.TestCase):
    def test_verified_fixture_matches_legacy_and_rejects_drift(self):
        def cli(*args):
            result = subprocess.run(
                [sys.executable, "-m", "sekr.cli", *map(str, args)],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
            self.assertTrue(result.stdout, result.stderr)
            return result.returncode, json.loads(result.stdout)

        with tempfile.TemporaryDirectory() as temp:
            fixture, manifest, db = (
                Path(temp) / name for name in ("fixture.json", "manifest.json", "legacy.sqlite")
            )
            data = json.loads((ROOT / "data/coder_activation.json").read_text())
            revision = "a" * 40  # Synthetic pinned revision for this integration fixture.
            data["metadata"]["source_commit"] = revision
            fixture.write_text(json.dumps(data), encoding="utf-8")
            manifest.write_text(json.dumps({
                "schema_version": 1, "corpus_commit": revision,
                "fixture_digest": hashlib.sha256(fixture.read_bytes()).hexdigest(),
                "context_budget": 6, "evidence_refs": data["artifacts"][0]["evidence"],
            }), encoding="utf-8")
            status, result = cli("dataset", "load", "--db", db, "--source", fixture)
            self.assertEqual(status, 0, result)
            command = ("context", "evaluate", "--case", "coder-activation")
            status, expected = cli(*command, "--db", db)
            self.assertEqual(status, 0, expected)
            flags = ("--baseline-manifest", manifest, "--candidate-manifest", manifest,
                     "--fixture", fixture)
            self.assertEqual(cli(*command, *flags), (0, expected))
            with fixture.open("ab") as stream:
                stream.write(b"\n")
            status, result = cli(*command, *flags)
            self.assertEqual(status, 1)
            self.assertEqual(result["error"]["code"], "INVALID_MANIFEST")
