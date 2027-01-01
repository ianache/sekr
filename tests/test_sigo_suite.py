import json
from pathlib import Path

from sekr.compiler import ContextCompiler, evaluate_case
from sekr.db import KnowledgeRepository, load_dataset
from sekr.evaluation_suite import resolve_suite


def test_synthetic_sigo_oracle_does_not_influence_retrieval(tmp_path):
    resolved = resolve_suite(Path("data/suites/sigo/suite.json"), "installation")
    fixture, oracle, database = (tmp_path / name for name in ("corpus.json", "oracle.json", "kb.sqlite"))
    fixture.write_bytes(resolved.corpus)
    oracle.write_bytes(resolved.oracle)
    load_dataset(database, fixture)
    compiler = ContextCompiler(KnowledgeRepository(database))
    first = compiler.compile(resolved.task, 1).to_dict()
    original = evaluate_case(str(database), str(oracle), case="installation", budget=1, task=resolved.task).to_dict()
    selected = first["items"][0]["id"]
    different = next(item for item in ("sigo.install", "sigo.contract", "sigo.maintenance") if item != selected)
    oracle.write_text(json.dumps({"expected_artifact_ids": [different], "critical_artifact_ids": [different]}))
    changed = evaluate_case(str(database), str(oracle), case="installation", budget=1, task=resolved.task).to_dict()
    assert compiler.compile(resolved.task, 1).to_dict() == first
    assert original["compiler"]["precisionAtK"] != changed["compiler"]["precisionAtK"]
