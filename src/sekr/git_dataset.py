"""Build a SEKR dataset from a real Git repository at a pinned commit.

Every artifact is a tracked file at ``rev``: Python modules become ``symbol``
artifacts, ``test_*.py`` files become ``test`` artifacts, Markdown files become
``document`` artifacts and anything else that is text becomes a ``component``.
Relations come from Python imports only (``uses`` between modules and
``verified_by`` from a module to a test that imports it). Evidence is the
``path@sha`` the record was read from, so provenance is a real commit and
never a curated label. No code from the repository is executed.
"""

from __future__ import annotations

import ast
import re
import subprocess
from pathlib import Path, PurePosixPath

from sekr.errors import StructuredError

_SHA = re.compile(r"[0-9a-f]{40}")
_TEXT_SUFFIXES = {".py", ".md", ".toml", ".yml", ".yaml", ".json", ".ps1", ".cfg", ".ini", ".txt"}
_SKIPPED_PARTS = {"__pycache__", ".git", "node_modules"}
_MAX_DESCRIPTION = 600


def _git(repo: Path, *args: str) -> bytes:
    try:
        completed = subprocess.run(
            ["git", "-C", str(repo), *args], check=True, capture_output=True,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        raise StructuredError("DATASET_GIT_ERROR", "Git command failed", {"command": args[0]}) from error
    return completed.stdout


def resolve_commit(repo: Path, rev: str) -> str:
    sha = _git(repo, "rev-parse", "--verify", "--end-of-options", f"{rev}^{{commit}}").decode().strip()
    if not _SHA.fullmatch(sha):
        raise StructuredError("DATASET_GIT_ERROR", "Revision did not resolve to a commit", {"rev": rev})
    return sha


def list_files(repo: Path, sha: str) -> list[str]:
    raw = _git(repo, "ls-tree", "-r", "-z", "--name-only", sha)
    paths = [item.decode("utf-8", "replace") for item in raw.split(b"\0") if item]
    return sorted(
        path for path in paths
        if PurePosixPath(path).suffix in _TEXT_SUFFIXES
        and not _SKIPPED_PARTS.intersection(PurePosixPath(path).parts)
        and not any(part.endswith(".egg-info") for part in PurePosixPath(path).parts)
    )


def artifact_id(path: str) -> str:
    return "file:" + path


def artifact_type(path: str) -> str:
    pure = PurePosixPath(path)
    if pure.suffix == ".py":
        return "test" if pure.name.startswith("test_") or "tests" in pure.parts else "symbol"
    if pure.suffix == ".md":
        return "document"
    return "component"


def _module_name(path: str) -> str | None:
    pure = PurePosixPath(path)
    if pure.suffix != ".py":
        return None
    parts = list(pure.with_suffix("").parts)
    if parts and parts[0] == "src":
        parts = parts[1:]
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts) or None


def _describe_python(source: str) -> tuple[str, list[str]]:
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return "", []
    names = [
        node.name for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    ]
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            imports.append(node.module)
            imports.extend(f"{node.module}.{alias.name}" for alias in node.names)
    docstring = ast.get_docstring(tree) or ""
    return " ".join([docstring, *names]).strip(), imports


def _describe_markdown(source: str) -> tuple[str, str]:
    title = ""
    for line in source.splitlines():
        if line.startswith("#"):
            title = line.lstrip("#").strip()
            break
    headings = " ".join(line.lstrip("#").strip() for line in source.splitlines() if line.startswith("#"))
    return title, headings


def build_git_dataset(repo: str | Path, rev: str = "HEAD") -> dict[str, object]:
    """Return a dataset dict (same contract as ``data/*.json``) for ``rev``."""
    repo_path = Path(repo)
    sha = resolve_commit(repo_path, rev)
    committed_at = _git(repo_path, "show", "-s", "--format=%cI", sha).decode().strip()
    artifacts: list[dict[str, object]] = []
    imports_by_path: dict[str, list[str]] = {}
    modules: dict[str, str] = {}
    for path in list_files(repo_path, sha):
        source = _git(repo_path, "show", f"{sha}:{path}").decode("utf-8", "replace")
        kind = artifact_type(path)
        title = path
        description = ""
        if path.endswith(".py"):
            description, imports_by_path[path] = _describe_python(source)
            module = _module_name(path)
            if module:
                modules[module] = path
        elif path.endswith(".md"):
            heading, description = _describe_markdown(source)
            title = heading or path
        artifacts.append({
            "id": artifact_id(path),
            "artifact_type": kind,
            "title": title,
            "description": description[:_MAX_DESCRIPTION],
            "path": path,
            "evidence": [f"{path}@{sha}"],
            "confidence": "VERIFIED",
        })

    relations: list[dict[str, object]] = []
    seen: set[tuple[str, str]] = set()
    for path, imports in sorted(imports_by_path.items()):
        for imported in imports:
            target = modules.get(imported)
            if target is None or target == path or (path, target) in seen:
                continue
            seen.add((path, target))
            if artifact_type(path) == "test":
                source_id, target_id, relation = artifact_id(target), artifact_id(path), "verified_by"
            else:
                source_id, target_id, relation = artifact_id(path), artifact_id(target), "uses"
            relations.append({
                "id": f"rel:{relation}:{source_id}->{target_id}",
                "source_id": source_id,
                "target_id": target_id,
                "relation_type": relation,
                "evidence": [f"{path}@{sha}"],
                "confidence": "VERIFIED",
            })

    return {
        "metadata": {
            "version": "git-1",
            "source_commit": sha,
            "generated_at": committed_at,
            "description": "Dataset extracted from tracked files at a pinned commit; no curated task profiles.",
        },
        "artifacts": artifacts,
        "relations": sorted(relations, key=lambda record: record["id"]),
        "facts": [],
        "task_profiles": [],
    }
