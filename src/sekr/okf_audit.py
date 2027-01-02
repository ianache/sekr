"""Audit selected OKF metadata at an immutable Git revision, without checkout.

This is a limited metadata audit, not a full OKF conformance validator.
Install the optional ``sekr[okf]`` dependency to use it.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path, PurePosixPath

import yaml

from sekr.git_dataset import _git, list_files, resolve_commit


class DuplicateKeyError(yaml.YAMLError):
    pass


class UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            try:
                duplicate = key in result
            except TypeError as exc:
                raise yaml.YAMLError("Unhashable mapping key") from exc
            if duplicate:
                raise DuplicateKeyError(f"Duplicate key: {key}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def audit_markdown(text: str) -> dict[str, object]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {"issues": ["missing_frontmatter"], "metadata": {}}
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return {"issues": ["invalid_frontmatter"], "metadata": {}}
    try:
        metadata = yaml.load("\n".join(lines[1:end]), Loader=UniqueLoader)
    except DuplicateKeyError:
        return {"issues": ["duplicate_key"], "metadata": {}}
    except yaml.YAMLError:
        return {"issues": ["invalid_yaml"], "metadata": {}}
    if not isinstance(metadata, dict) or any(not isinstance(k, str) for k in metadata):
        return {"issues": ["invalid_metadata"], "metadata": {}}
    issues = []
    if not isinstance(metadata.get("type"), str) or not metadata["type"].strip():
        issues.append("missing_type")
    status = metadata.get("status")
    if status is not None and status not in ("draft", "stable", "deprecated"):
        issues.append("unknown_status")
    # Return only the fields used by this audit, ensuring JSON-safe output.
    return {"issues": issues, "metadata": {k: metadata[k] for k in ("type", "status", "verified") if k in metadata and isinstance(metadata[k], (str, bool, int, float, type(None)))}}


def audit_git(repo: str | Path, rev: str, scope: str) -> dict[str, object]:
    scope_path = PurePosixPath(scope)
    if scope_path.is_absolute() or ".." in scope_path.parts or not scope_path.parts:
        raise ValueError("scope must be a relative directory within the repository")
    root = scope_path.as_posix().rstrip("/")
    sha = resolve_commit(Path(repo), rev)
    paths = [p for p in list_files(Path(repo), sha) if p.startswith(root + "/") and p.lower().endswith(".md")]
    if not paths:
        raise ValueError("scope contains no tracked Markdown files at the requested revision")
    records = []
    reserved = []
    for path in paths:
        if PurePosixPath(path).name in {"index.md", "log.md"}:
            reserved.append(path)
            continue
        raw = _git(Path(repo), "show", f"{sha}:{path}")
        try:
            result = audit_markdown(raw.decode("utf-8"))
        except UnicodeDecodeError:
            result = {"issues": ["invalid_utf8"], "metadata": {}}
        records.append({"path": path, **result})
    counts = Counter(issue for record in records for issue in record["issues"])
    return {"commit": sha, "scope": root, "markdown_count": len(paths), "reserved": reserved,
            "concept_count": len(records), "issue_counts": dict(sorted(counts.items())), "documents": records,
            "limitations": "Selected metadata checks only; not full OKF conformance."}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--rev", default="HEAD")
    parser.add_argument("--scope", required=True)
    args = parser.parse_args()
    print(json.dumps(audit_git(args.repo, args.rev, args.scope), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
