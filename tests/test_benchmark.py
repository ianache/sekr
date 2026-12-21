import json
import os
import subprocess
from pathlib import Path

import pytest

from sekr.benchmark import run_benchmark, select_cases, task_from_subject
from sekr.cli import main
from sekr.db import validate_dataset_json
from sekr.git_dataset import build_git_dataset


def _git(repo: Path, *args: str) -> str:
    environment = os.environ | {
        "GIT_AUTHOR_NAME": "Bench", "GIT_AUTHOR_EMAIL": "bench@example.test",
        "GIT_COMMITTER_NAME": "Bench", "GIT_COMMITTER_EMAIL": "bench@example.test",
    }
    completed = subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True, env=environment
    )
    return completed.stdout.strip()


def _write(repo: Path, path: str, text: str) -> None:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


@pytest.fixture
def history(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _write(repo, "src/app/billing.py", '"""Invoice billing totals."""\n\ndef invoice_total():\n    return 1\n')
    _write(repo, "src/app/users.py", '"""User accounts."""\nfrom app.billing import invoice_total\n\ndef user_name():\n    return "x"\n')
    _write(repo, "tests/test_billing.py", "from app.billing import invoice_total\n\ndef test_total():\n    assert invoice_total() == 1\n")
    _write(repo, "docs/billing.md", "# Billing guide\n\n## Invoice totals\n")
    _write(repo, "src/app/__pycache__/billing.cpython-312.pyc", "binary")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "chore: initial layout")
    _write(repo, "src/app/billing.py", '"""Invoice billing totals."""\n\ndef invoice_total():\n    return 2\n')
    _write(repo, "tests/test_billing.py", "from app.billing import invoice_total\n\ndef test_total():\n    assert invoice_total() == 2\n")
    _write(repo, "src/app/new_module.py", "X = 1\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "fix(billing): correct invoice total")
    return repo


def test_dataset_is_extracted_from_pinned_commit_with_real_provenance(history: Path):
    head = _git(history, "rev-parse", "HEAD")
    dataset = build_git_dataset(history, "HEAD~1")
    validate_dataset_json(dataset)

    parent = _git(history, "rev-parse", "HEAD~1")
    assert dataset["metadata"]["source_commit"] == parent != head
    assert dataset["task_profiles"] == []
    by_id = {record["id"]: record for record in dataset["artifacts"]}
    assert set(by_id) == {
        "file:docs/billing.md", "file:src/app/billing.py", "file:src/app/users.py", "file:tests/test_billing.py",
    }
    assert by_id["file:src/app/billing.py"]["artifact_type"] == "symbol"
    assert by_id["file:tests/test_billing.py"]["artifact_type"] == "test"
    assert by_id["file:docs/billing.md"]["title"] == "Billing guide"
    assert by_id["file:src/app/billing.py"]["evidence"] == [f"src/app/billing.py@{parent}"]
    assert "invoice_total" in by_id["file:src/app/billing.py"]["description"]
    relations = {(r["source_id"], r["relation_type"], r["target_id"]) for r in dataset["relations"]}
    assert relations == {
        ("file:src/app/users.py", "uses", "file:src/app/billing.py"),
        ("file:src/app/billing.py", "verified_by", "file:tests/test_billing.py"),
    }


def test_cases_use_modified_files_as_oracle_and_strip_commit_prefix(history: Path):
    cases = select_cases(history, "HEAD~1..HEAD")
    assert len(cases) == 1
    assert cases[0].task == "correct invoice total"
    assert cases[0].oracle == ("file:src/app/billing.py", "file:tests/test_billing.py")
    assert task_from_subject("feat!: drop python 3.10") == "drop python 3.10"


def test_benchmark_is_deterministic_and_keeps_oracle_out_of_dataset(history: Path):
    first = run_benchmark(history, "HEAD~1..HEAD", budget=2)
    second = run_benchmark(history, "HEAD~1..HEAD", budget=2)
    assert first == second
    assert first["caseCount"] == 1
    case = first["cases"][0]
    assert set(case["methods"]) == {
        "compiler", "compiler_no_type_prior", "compiler_no_priors", "compiler_no_graph", "text_baseline",
    }
    for result in case["methods"].values():
        assert len(result["selected"]) <= 2
        assert 0.0 <= result["recall"] <= 1.0


def test_cli_writes_dataset_and_benchmark_files(history: Path, tmp_path: Path, capsys):
    dataset_path = tmp_path / "dataset.json"
    assert main(["dataset", "from-git", "--repo", str(history), "--rev", "HEAD", "--output", str(dataset_path)]) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["counts"]["artifacts"] == 5
    assert json.loads(dataset_path.read_text(encoding="utf-8"))["metadata"]["source_commit"] == summary["source_commit"]

    report_path = tmp_path / "bench.json"
    assert main([
        "benchmark", "git", "--repo", str(history), "--range", "HEAD~1..HEAD",
        "--budget", "2", "--output", str(report_path),
    ]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert "cases" not in printed and printed["caseCount"] == 1
    assert json.loads(report_path.read_text(encoding="utf-8"))["cases"][0]["task"] == "correct invoice total"


def test_graph_expansion_promotes_tests_of_top_matches_not_import_hubs(tmp_path: Path):
    from sekr.compiler import ContextCompiler
    from sekr.db import KnowledgeRepository, load_dataset

    def artifact(identifier: str, kind: str, title: str) -> dict[str, object]:
        return {"id": identifier, "artifact_type": kind, "title": title, "description": "", "path": identifier,
                "evidence": [identifier], "confidence": "VERIFIED"}

    def relation(source: str, target: str, kind: str) -> dict[str, object]:
        return {"id": f"{source}->{target}", "source_id": source, "target_id": target, "relation_type": kind,
                "evidence": [source], "confidence": "VERIFIED"}

    dataset = {
        "metadata": {"version": "t", "source_commit": "t", "generated_at": "t"},
        "artifacts": [
            artifact("billing", "symbol", "invoice billing totals"),
            artifact("hub", "symbol", "shared errors"),
            artifact("test_billing", "test", "checks"),
            artifact("test_hub", "test", "checks"),
            artifact("docs", "document", "invoice guide"),
        ],
        "relations": [
            relation("billing", "hub", "uses"),
            relation("billing", "test_billing", "verified_by"),
            relation("hub", "test_hub", "verified_by"),
        ],
        "facts": [],
        "task_profiles": [],
    }
    source = tmp_path / "dataset.json"
    source.write_text(json.dumps(dataset), encoding="utf-8")
    db = tmp_path / "k.sqlite"
    load_dataset(db, source)

    package = ContextCompiler(KnowledgeRepository(db)).compile("fix invoice totals", 3)
    selected = [item.id for item in package.items]
    assert selected[:2] == ["billing", "test_billing"]
    assert "hub" not in selected and "test_hub" not in selected
