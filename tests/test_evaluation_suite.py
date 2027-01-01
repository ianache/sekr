import hashlib
import json

import pytest


def test_suite_resolves_verified_inputs_and_rejects_mutation(tmp_path):
    from sekr.evaluation_suite import resolve_suite

    corpus = b'{"artifacts":[]}'
    oracle = b'{"expected_artifact_ids":[],"critical_artifact_ids":[]}'
    (tmp_path / "corpus.json").write_bytes(corpus)
    (tmp_path / "oracle.json").write_bytes(oracle)
    suite = {
        "schema_version": 1,
        "ranking_policy": "legacy-v1",
        "corpus": {"path": "corpus.json", "sha256": hashlib.sha256(corpus).hexdigest()},
        "cases": {"sample": {"task": "find a feature",
                 "oracle": {"path": "oracle.json", "sha256": hashlib.sha256(oracle).hexdigest()}}},
    }
    path = tmp_path / "suite.json"
    path.write_text(json.dumps(suite))
    resolved = resolve_suite(path, "sample")
    assert resolved.task == "find a feature"
    assert resolved.corpus == corpus
    assert resolved.oracle == oracle
    (tmp_path / "oracle.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="digest"):
        resolve_suite(path, "sample")


def test_suite_rejects_path_escape_and_unknown_case(tmp_path):
    from sekr.evaluation_suite import resolve_suite

    suite = {"schema_version": 1, "ranking_policy": "legacy-v1",
             "corpus": {"path": "../external", "sha256": "a" * 64},
             "cases": {"test": {"task": "a", "oracle": {}}}}
    path = tmp_path / "suite.json"
    path.write_text(json.dumps(suite))
    with pytest.raises(ValueError, match="case"):
        resolve_suite(path, "missing")
    with pytest.raises(ValueError, match="path"):
        resolve_suite(path, "test")
