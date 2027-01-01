import json

from sekr.compiler import evaluate_case
from sekr.db import load_dataset


def test_explicit_task_supports_non_tenant_case(tmp_path):
    fixture = json.load(open("data/coder_activation.json", encoding="utf-8"))
    db = tmp_path / "data.sqlite"
    source = tmp_path / "data.json"
    oracle = tmp_path / "oracle.json"
    source.write_text(json.dumps(fixture), encoding="utf-8")
    oracle.write_text(json.dumps({"expected_artifact_ids": ["endpoint.coder_values"],
                                  "critical_artifact_ids": ["endpoint.coder_values"]}))
    load_dataset(db, source)
    report = evaluate_case(str(db), str(oracle), case="any-domain", budget=6,
                           task="coder values API")
    assert report.case == "any-domain"
