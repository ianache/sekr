# Audit OKF metadata at a Git revision

This optional, read-only tool inventories Markdown concept frontmatter in a
repository directory at a specific commit. It does not execute repository code
or require a checkout of that commit. The output records the resolved commit,
relative paths, individual findings, and summary counts.

Install from the SEKR repository:

```sh
python -m pip install -e '.[okf]'
```

For example, after cloning SkillVault:

```sh
python -m sekr.okf_audit --repo /path/to/skillvault --rev c5e102042443b21e9964025a5dc7780f319514a3 --scope knowledge-base > audit.json
```

The revision must be available in the local Git repository. The working tree
is not inspected, so uncommitted edits are not included. Run this on trusted
repositories and avoid publishing reports if paths or metadata are sensitive.

The audit checks UTF-8, frontmatter delimiters, YAML syntax, duplicate keys,
the required nonempty `type`, and whether `status` is one of `draft`, `stable`,
or `deprecated`. Unknown status values are warnings, not a reason to reject a
document. Arbitrary concept types are supported. `index.md` and `log.md` are
counted separately as reserved files; their internal structure is not checked.
Duplicate YAML keys are reported conservatively, including mapping merges.

This is **not a complete OKF v0.2 validator**: it does not check reserved-file
structure, links, sources, trust/verification semantics, attestation, or the
factual accuracy of the content. A zero-findings result is not a conformance
certification or a human approval. Output is a report, not a pass/fail gate.

Reference: [Open Knowledge Format v0.2](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/62432a095456147ee71e70ac6e4dc0d2dea3ac30/okf/SPEC.md).
