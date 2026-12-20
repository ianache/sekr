"""History-based retrieval benchmark: real commits as tasks, touched files as oracle.

For each selected commit ``C`` the knowledge snapshot is the repository at
``C^`` (built by :mod:`sekr.git_dataset`), the task is the commit subject
without its conventional-commit prefix, and the oracle is the set of
pre-existing files that ``C`` modified or deleted. Nobody picks the expected
answer by hand, and the oracle never enters the dataset, so the evaluation is
not circular. Added files are excluded because they cannot be retrieved from
the parent snapshot.
"""

from __future__ import annotations

import contextlib
import json
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator, Sequence

import sekr.compiler as compiler_module
from sekr.compiler import ContextCompiler, _text_baseline_ids
from sekr.db import KnowledgeRepository, load_dataset
from sekr.git_dataset import _git, artifact_id, build_git_dataset, resolve_commit

_PREFIX = re.compile(r"^[a-z]+(\([^)]*\))?!?:\s*", re.IGNORECASE)


@dataclass(frozen=True)
class BenchmarkCase:
    commit: str
    parent: str
    task: str
    oracle: tuple[str, ...]


def task_from_subject(subject: str) -> str:
    return _PREFIX.sub("", subject).strip()


def select_cases(repo: str | Path, rev_range: str, *, min_oracle: int = 2) -> list[BenchmarkCase]:
    """Non-merge commits in ``rev_range`` whose oracle has at least ``min_oracle`` files."""
    repo_path = Path(repo)
    raw = _git(repo_path, "rev-list", "--reverse", "--no-merges", rev_range).decode().split()
    cases: list[BenchmarkCase] = []
    for commit in raw:
        parents = _git(repo_path, "rev-list", "--parents", "-n", "1", commit).decode().split()[1:]
        if len(parents) != 1:
            continue
        subject = _git(repo_path, "show", "-s", "--format=%s", commit).decode().strip()
        status = _git(repo_path, "diff", "--name-status", "--no-renames", "-z", parents[0], commit)
        fields = [item.decode("utf-8", "replace") for item in status.split(b"\0") if item]
        touched = [path for code, path in zip(fields[::2], fields[1::2]) if code[0] in {"M", "D"}]
        cases.append(BenchmarkCase(commit, parents[0], task_from_subject(subject), tuple(sorted(artifact_id(p) for p in touched))))
    return [case for case in cases if len(case.oracle) >= min_oracle]


@contextlib.contextmanager
def _ablation(name: str) -> Iterator[None]:
    relevance = dict(compiler_module._ARTIFACT_RELEVANCE)
    verbs = dict(compiler_module._VERB_NORMALIZATION)
    concepts = set(compiler_module._ACTIVE_CONCEPTS)
    proximity = compiler_module.RELATION_PROXIMITY_WEIGHT
    try:
        if name == "no_graph":
            compiler_module.RELATION_PROXIMITY_WEIGHT = 0.0
        if name in {"no_type_prior", "no_priors"}:
            for key in compiler_module._ARTIFACT_RELEVANCE:
                compiler_module._ARTIFACT_RELEVANCE[key] = 1.0
        if name in {"no_verb_rules", "no_priors"}:
            compiler_module._VERB_NORMALIZATION.clear()
            compiler_module._ACTIVE_CONCEPTS.clear()
        yield
    finally:
        compiler_module.RELATION_PROXIMITY_WEIGHT = proximity
        compiler_module._ARTIFACT_RELEVANCE.clear()
        compiler_module._ARTIFACT_RELEVANCE.update(relevance)
        compiler_module._VERB_NORMALIZATION.clear()
        compiler_module._VERB_NORMALIZATION.update(verbs)
        compiler_module._ACTIVE_CONCEPTS.clear()
        compiler_module._ACTIVE_CONCEPTS.update(concepts)


def _compiler_ids(db: str, task: str, budget: int, ablation: str = "none") -> tuple[str, ...]:
    with _ablation(ablation):
        return tuple(item.id for item in ContextCompiler(KnowledgeRepository(db)).compile(task, budget).items)


METHODS: dict[str, Callable[[str, str, int], tuple[str, ...]]] = {
    "compiler": lambda db, task, k: _compiler_ids(db, task, k),
    "compiler_no_type_prior": lambda db, task, k: _compiler_ids(db, task, k, "no_type_prior"),
    "compiler_no_priors": lambda db, task, k: _compiler_ids(db, task, k, "no_priors"),
    "compiler_no_graph": lambda db, task, k: _compiler_ids(db, task, k, "no_graph"),
    "text_baseline": lambda db, task, k: _text_baseline_ids(db, task, k),
}


def _score(selected: Sequence[str], oracle: Sequence[str]) -> dict[str, float]:
    hits = len(set(selected) & set(oracle))
    return {
        "precision": hits / len(selected) if selected else 0.0,
        "recall": hits / len(oracle) if oracle else 0.0,
        "hit": 1.0 if hits else 0.0,
    }


def run_benchmark(repo: str | Path, rev_range: str, *, budget: int = 8, min_oracle: int = 2) -> dict[str, object]:
    repo_path = Path(repo)
    cases = select_cases(repo_path, rev_range, min_oracle=min_oracle)
    results: list[dict[str, object]] = []
    with tempfile.TemporaryDirectory() as scratch:
        for index, case in enumerate(cases):
            dataset = build_git_dataset(repo_path, case.parent)
            universe = {record["id"] for record in dataset["artifacts"]}
            oracle = tuple(item for item in case.oracle if item in universe)
            if len(oracle) < min_oracle:
                continue
            source = Path(scratch) / f"dataset-{index}.json"
            db = str(Path(scratch) / f"knowledge-{index}.sqlite")
            source.write_text(json.dumps(dataset), encoding="utf-8")
            load_dataset(db, source)
            per_method = {}
            for name, method in METHODS.items():
                selected = method(db, case.task, budget)
                per_method[name] = {"selected": list(selected), **_score(selected, oracle)}
            results.append({
                "commit": case.commit, "parent": case.parent, "task": case.task,
                "oracle": list(oracle), "candidateCount": len(universe), "methods": per_method,
            })
    summary = {
        name: {
            metric: (sum(result["methods"][name][metric] for result in results) / len(results)) if results else 0.0
            for metric in ("precision", "recall", "hit")
        }
        for name in METHODS
    }
    wins = {
        "compiler_better_recall": sum(r["methods"]["compiler"]["recall"] > r["methods"]["text_baseline"]["recall"] for r in results),
        "baseline_better_recall": sum(r["methods"]["compiler"]["recall"] < r["methods"]["text_baseline"]["recall"] for r in results),
        "ties": sum(r["methods"]["compiler"]["recall"] == r["methods"]["text_baseline"]["recall"] for r in results),
    }
    return {
        "repository_head": resolve_commit(repo_path, rev_range.split("..")[-1] or "HEAD"),
        "range": rev_range,
        "budget": budget,
        "minOracle": min_oracle,
        "caseCount": len(results),
        "summary": summary,
        "compilerVsBaseline": wins,
        "cases": results,
    }
