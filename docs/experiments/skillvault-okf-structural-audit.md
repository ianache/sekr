# SkillVault OKF structural audit — preliminary

- Source: `ianache/skillvault`, commit `c5e102042443b21e9964025a5dc7780f319514a3`, Markdown under `knowledge-base/`.
- Reference: GoogleCloudPlatform/knowledge-catalog `okf/SPEC.md`, version 0.2, Git blob `c06e3eede0c910d0ecf12524c34204156f8795ac`.
- COMSATEL STD-OKF-001 was not available for this audit; no claim is made against that standard.

## Observed counts

56 Markdown files; one reserved `index.md`; 55 other files parsed as YAML-frontmatter mappings in this inventory. Of the 55, 25 lack a nonblank string `type`; 3 have boolean `verified: true`. Status values: `draft` 33, `REQUIRES_REVIEW` 19, `READY_FOR_DEV` 3.

These are preliminary structural checks, not complete OKF conformance validation. Reserved filenames are excluded from the concept denominator. The source spec identifies `type` as the single always-required concept key, allows unknown type values, and documents lifecycle values draft/stable/deprecated. Status values outside those lifecycle values must be flagged for human mapping; do not silently coerce them or infer approval. The inventory did not validate uniqueness of YAML keys, every metadata shape, references, links, body semantics, attestation, or encoding edge cases.

## Next steps

1. Implement a reproducible, version-pinned auditor with explicit duplicate-key handling and tests; validate references and record source bytes and scope.
2. Obtain STD-OKF-001 and separately report Google OKF versus organizational policy findings.
3. Hold invalid or uncertain artifacts out of any approved benchmark; distinguish malformed metadata from missing document evidence.
4. Review expected answers and splits independently before reporting retrieval quality.
