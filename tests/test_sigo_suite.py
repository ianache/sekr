import json
import hashlib
from pathlib import Path
import subprocess
import sys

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


def test_sigo_suite_runs_via_cli_and_rejects_tampered_corpus(tmp_path):
    source = Path("data/suites/sigo")
    for name in ("corpus.json", "oracle.json", "suite.json"):
        (tmp_path / name).write_bytes((source / name).read_bytes())
    def run():
        return subprocess.run(
            [sys.executable, "-m", "sekr.cli", "context", "evaluate",
             "--suite", str(tmp_path / "suite.json"), "--case", "installation"],
            capture_output=True, text=True, check=False,
        )
    good = run()
    assert good.returncode == 0, good.stdout
    report = json.loads(good.stdout)
    assert report["case"] == "installation"
    assert report["suite"]["corpus_sha256"] == hashlib.sha256((tmp_path / "corpus.json").read_bytes()).hexdigest()
    with (tmp_path / "corpus.json").open("ab") as output:
        output.write(b" ")
    bad = run()
    assert bad.returncode != 0
    assert json.loads(bad.stdout)["error"]["code"] == "INVALID_SUITE"


def test_missing_oracle_evidence_is_an_error_not_an_abstention(tmp_path):
    resolved = resolve_suite(Path("data/suites/sigo/suite.json"), "installation")
    fixture = json.loads(resolved.corpus)
    fixture["artifacts"] = [item for item in fixture["artifacts"] if item["id"] != "sigo.install"]
    fixture["relations"] = []
    source, db, oracle = (tmp_path / name for name in ("source.json", "kb.sqlite", "oracle.json"))
    source.write_text(json.dumps(fixture), encoding="utf-8")
    oracle.write_bytes(resolved.oracle)
    load_dataset(db, source)
    from sekr.errors import StructuredError
    import pytest
    with pytest.raises(StructuredError) as exc:
        evaluate_case(str(db), str(oracle), case="installation", budget=1, task=resolved.task)
    assert exc.value.code == "EVALUATION_UNAVAILABLE"


def test_synthetic_maintenance_cli_returns_relevant_item_at_one():
    result = subprocess.run(
        [sys.executable, "-m", "sekr.cli", "context", "evaluate",
         "--suite", "data/suites/sigo/suite.json", "--case", "maintenance",
         "--budget", "1"], capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout
    report = json.loads(result.stdout)
    assert report["case"] == "maintenance"
    assert report["compiler"]["criticalRecall"] == 1.0
    assert report["compiler"]["falsePositiveIds"] == []
