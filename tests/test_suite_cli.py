import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def test_suite_cli_runs_pinned_case_and_rejects_ambiguous_options(tmp_path):
    corpus = Path("data/coder_activation.json").read_bytes()
    oracle = Path("data/oracle/coder_activation.json").read_bytes()
    (tmp_path / "corpus.json").write_bytes(corpus)
    (tmp_path / "oracle.json").write_bytes(oracle)
    def descriptor(path, data):
        return {"path": path, "sha256": hashlib.sha256(data).hexdigest()}
    suite = {"schema_version": 1, "ranking_policy": "legacy-v1",
             "corpus": descriptor("corpus.json", corpus),
             "cases": {"custom": {"task": "activate coder values",
                                  "oracle": descriptor("oracle.json", oracle)}}}
    path = tmp_path / "suite.json"
    path.write_text(json.dumps(suite))
    def run(*extra):
        return subprocess.run([sys.executable, "-m", "sekr.cli", "context", "evaluate",
                               "--suite", str(path), "--case", "custom", *extra],
                              text=True, capture_output=True, env=os.environ.copy())
    result = run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout)["case"] == "custom"
    assert json.loads(result.stdout)["suite"]["ranking_policy"] == "legacy-v1"
    result = run("--oracle-path", str(tmp_path / "oracle.json"))
    assert result.returncode != 0
    assert json.loads(result.stdout)["error"]["code"] == "INVALID_SUITE"
    result = run("--db", ".sekr/knowledge.sqlite")
    assert result.returncode != 0
    assert json.loads(result.stdout)["error"]["code"] == "INVALID_SUITE"
