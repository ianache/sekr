# SkillVault OKF pilot: source audit

Status: preliminary, not a compliant-OKF certification or benchmark result.

## Frozen source

Repository: https://github.com/ianache/skillvault
Commit: c5e102042443b21e9964025a5dc7780f319514a3
Scope: knowledge-base/ Markdown documents only.
The initial inspection counted 56 Markdown files in a downloaded master archive. Recount on the pinned commit before drawing conclusions.

## Candidate records (Git blob IDs)

| Path | Blob | Observed metadata |
| --- | --- | --- |
| knowledge-base/requirements/context-packs/RCP-2026-10-05-skills-packages.md | 8e7395777b3ea85ef6327cc037b9c53fc4fd8b27 | draft, verified false |
| knowledge-base/requirements/user-stories/US-001-catalogo-de-paquetes-de-skills.md | 1fe284e6f8f55bddcfef9f89fe29148b6bea390a | draft, verified false |
| knowledge-base/architecture/adrs/ADR-002-doble-control-en-aprobacion-de-skills.md | 6777ff75fbd067c8c7b7ac93ab64d43e320f7c59 | draft, ADR proposed |
| knowledge-base/architecture/adrs/ADR-004-nextjs-react-frontend-web.md | 928fe9ad63d41b287aa3bbad2b9ed0bbae1227fe | draft, verified true, ADR accepted |

The blob IDs identify source bytes; they do not validate the document claims. Draft and verified are independent properties. Never promote a proposed ADR to an approved decision based on text similarity.

## Baseline limitations

SEKR's current Git dataset extractor classifies Markdown generically as document, extracts Markdown descriptions, and derives graph relations from Python imports. It does not establish Google OKF v0.2 conformance or resolve all Markdown cross-references. The SEKR dataset schema does not currently expose the full OKF status/verified fields on artifacts. Do not flatten these away and claim status-aware retrieval.

## Proposed benchmark gate

1. Count and audit the pinned tree against the actual Google OKF v0.2 specification and approved COMSATEL standard; record missing fields and ambiguous references without silently normalizing them.
2. Keep the source bytes and revision immutable; separately model per-document status, verification and source spans in a versioned adapter contract.
3. Prepare 15–20 candidate tasks from RCP, user stories, ADRs and UX. Independently review answerability and evidence with AF/QA; separate tuning and held-out examples by underlying fact.
4. Compare current compiler with the current token-overlap baseline using the same snapshot and budget. Report evidence coverage, context precision, stale/proposed status handling, latency and bytes separately. The current baseline is not Qdrant or FTS5.
5. Until the corpus is reviewed and its mapping is implemented, do not publish retrieval-quality scores or call the corpus approved knowledge.
