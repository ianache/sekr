"""Resolve and verify declarative evaluation inputs."""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ResolvedCase:
    task: str
    corpus: bytes
    oracle: bytes
    suite_digest: str
    corpus_digest: str
    oracle_digest: str
    ranking_policy: str


def _read_verified(root: Path, descriptor: object) -> tuple[bytes, str]:
    if not isinstance(descriptor, dict):
        raise ValueError("Invalid file descriptor")
    relative, digest = descriptor.get("path"), descriptor.get("sha256")
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise ValueError("Invalid path")
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Invalid path outside suite directory")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Invalid digest")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Input digest mismatch")
    return data, digest


def resolve_suite(path: Path, case_id: str) -> ResolvedCase:
    raw = Path(path).read_bytes()
    try:
        suite = json.loads(raw)
        if not isinstance(suite, dict) or type(suite.get("schema_version")) is not int or suite["schema_version"] != 1:
            raise ValueError("Invalid suite version")
        if suite.get("ranking_policy") != "legacy-v1":
            raise ValueError("Unsupported ranking policy")
        cases = suite.get("cases")
        if not isinstance(cases, dict) or case_id not in cases or not isinstance(cases[case_id], dict):
            raise ValueError("Unknown case")
        case = cases[case_id]
        task = case.get("task")
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Invalid case task")
        root = Path(path).resolve().parent
        corpus, corpus_digest = _read_verified(root, suite.get("corpus"))
        oracle, oracle_digest = _read_verified(root, case.get("oracle"))
        return ResolvedCase(task, corpus, oracle, hashlib.sha256(raw).hexdigest(),
                            corpus_digest, oracle_digest, "legacy-v1")
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("Invalid suite JSON") from error
