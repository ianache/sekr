import hashlib
import json
import unittest


class FixturePreflightTests(unittest.TestCase):
    def test_binds_manifest_to_fixture_bytes_metadata_evidence_and_budget(self):
        from sekr import evaluation_manifest

        check = getattr(evaluation_manifest, "validate_fixture_comparison", None)
        self.assertIsNotNone(check, "Fixture preflight missing")
        fixture = json.dumps({
            "metadata": {"source_commit": "a" * 40},
            "artifacts": [{"evidence": ["rule.activation"]}],
        }).encode()
        manifest = {
            "schema_version": 1, "corpus_commit": "a" * 40,
            "fixture_digest": hashlib.sha256(fixture).hexdigest(),
            "context_budget": 6, "evidence_refs": ["rule.activation"],
        }
        check(manifest, manifest, fixture, 6)
        for field, value in [
            ("fixture_digest", "b" * 64),
            ("corpus_commit", "b" * 40),
            ("evidence_refs", ["not.present"]),
        ]:
            changed = manifest | {field: value}
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                check(changed, changed, fixture, 6)
        with self.assertRaisesRegex(ValueError, "context_budget"):
            check(manifest, manifest, fixture, 7)
