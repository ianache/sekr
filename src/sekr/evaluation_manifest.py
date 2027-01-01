"""Preflight checks for paired SEKR evaluation runs."""

import hashlib
import json
import re
from collections.abc import Mapping, Set


_SHARED_INPUTS = ("corpus_commit", "fixture_digest", "context_budget", "evidence_refs")


def _validated(manifest: Mapping[str, object], available_refs: Set[str]) -> dict:
    version = manifest.get("schema_version")
    if type(version) is not int or version != 1:
        raise ValueError("Unsupported schema_version")
    for key, pattern in (
        ("corpus_commit", r"(?:[0-9a-f]{40}|[0-9a-f]{64})"),
        ("fixture_digest", r"[0-9a-f]{64}"),
    ):
        value = manifest.get(key)
        if not isinstance(value, str) or not re.fullmatch(pattern, value):
            raise ValueError(f"Invalid {key}")
    budget = manifest.get("context_budget")
    if type(budget) is not int or budget < 1:
        raise ValueError("Invalid context_budget")
    refs = manifest.get("evidence_refs")
    if not isinstance(refs, list) or any(
        not isinstance(ref, str) or not ref.strip() for ref in refs
    ):
        raise ValueError("Invalid evidence_refs")
    missing = set(refs) - available_refs
    if missing:
        raise ValueError(f"Unresolved evidence_refs: {', '.join(sorted(missing))}")
    return {**manifest, "evidence_refs": frozenset(refs)}


def validate_comparison(
    baseline: Mapping[str, object],
    candidate: Mapping[str, object],
    available_refs: Set[str],
) -> None:
    """Reject unequal declared inputs or evidence absent from the loaded corpus.

    The caller supplies references from the loaded snapshot and is responsible
    for checking the declared digest against the fixture bytes.
    """
    left = _validated(baseline, available_refs)
    right = _validated(candidate, available_refs)
    mismatches = [key for key in _SHARED_INPUTS if left[key] != right[key]]
    if mismatches:
        raise ValueError(f"Incomparable manifests: {', '.join(mismatches)}")


def validate_fixture_comparison(baseline, candidate, fixture: bytes, budget: int) -> None:
    """Bind the comparison to the exact JSON bytes supplied to the dataset loader."""
    try:
        data = json.loads(fixture)
        source_commit = data["metadata"]["source_commit"]
        refs = {
            ref
            for section in ("artifacts", "relations", "facts")
            for record in data.get(section, [])
            for ref in record.get("evidence", [])
            if isinstance(ref, str)
        }
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise ValueError("Invalid evaluation fixture") from error
    validate_comparison(baseline, candidate, refs)
    for field, actual in (
        ("fixture_digest", hashlib.sha256(fixture).hexdigest()),
        ("corpus_commit", source_commit),
        ("context_budget", budget),
    ):
        if baseline[field] != actual:
            raise ValueError(f"Manifest {field} does not match evaluation inputs")
