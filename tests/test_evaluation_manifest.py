import unittest


def manifest(revision="a" * 40):
    return {
        "schema_version": 1,
        "corpus_commit": revision,
        "fixture_digest": "b" * 64,
        "context_budget": 6,
        "evidence_refs": ["rule.activation"],
    }


class EvaluationManifestTests(unittest.TestCase):
    def setUp(self):
        from importlib.util import find_spec

        self.assertIsNotNone(find_spec("sekr.evaluation_manifest"), "Manifest validator missing")

    def test_matching_inputs_are_comparable(self):
        from sekr.evaluation_manifest import validate_comparison

        validate_comparison(manifest(), manifest(), {"rule.activation"})

    def test_changed_inputs_make_runs_incomparable(self):
        from sekr.evaluation_manifest import validate_comparison

        for field, value in [("corpus_commit", "c" * 40),
                             ("fixture_digest", "d" * 64), ("context_budget", 7)]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                validate_comparison(manifest(), manifest() | {field: value}, {"rule.activation"})

    def test_missing_evidence_reference_rejects_comparison(self):
        from sekr.evaluation_manifest import validate_comparison

        with self.assertRaisesRegex(ValueError, r"rule\.activation"):
            validate_comparison(manifest(), manifest(), set())

    def test_invalid_manifest_is_rejected(self):
        from sekr.evaluation_manifest import validate_comparison

        for field, value in [("schema_version", True), ("corpus_commit", "master"),
                             ("fixture_digest", None), ("context_budget", False),
                             ("evidence_refs", "rule.activation")]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                validate_comparison(manifest(), manifest() | {field: value}, {"rule.activation"})
