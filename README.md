# SEKR Context Compiler

SEKR is a local, deterministic **context compiler and retrieval-evaluation proof of concept**. Given a task and a validated knowledge dataset in SQLite, it ranks artifacts and compiles a bounded context package with provenance, facts, confidence and warnings. It is intended to investigate how software-engineering agents can retrieve useful evidence; it is not an autonomous knowledge authority or a production-ready multi-tenant service.

The compiler accepts task text independently of a product. Tenant/Coder is the established curated regression example; the separate SIGO suite is **synthetic**, not verified product knowledge. Generalization to other corpora and roles remains an experimental question. The current ranking includes fixed type weights and a test-specific graph expansion; changing datasets alone does not establish retrieval quality.

## Capabilities and use cases

- **Compile task context:** load a validated JSON knowledge dataset into SQLite, rank candidates and return a bounded package of artifacts and attached facts. Use it to prototype evidence-backed context for a development task.
- **Evaluate retrieval:** compare the compiler with a deterministic token-overlap baseline using a separate oracle, or run a hash-pinned declarative suite. These metrics evaluate retrieval; they do not establish answer correctness, semantic entailment, abstention, or authorization.
- **Inspect change:** generate a deterministic Git delta and compare knowledge snapshots for structural violations and drift. The history benchmark uses changed files as a proxy oracle, not human relevance judgments.
- **Expose local tools:** the optional MCP server exposes `compile_context` over stdio against its configured SQLite database. It is not a remotely authenticated gateway.
- **Project a graph:** optionally validate and project a dataset to Neo4j; the default compiler does not require Neo4j.

SQLite is the current local storage mechanism. This repository does not yet implement a production SQLite FTS5 + Qdrant hybrid retrieval pipeline or enterprise identity and tenant enforcement. Do not expose the local MCP server to untrusted users as a substitute for those controls.

## Setup

Requires Python 3.11 or later. Create an environment, install the project with its test, MCP, and optional Neo4j dependencies, and load the curated fixture:

```powershell
python -m pip install -e ".[test,mcp,neo4j]"
New-Item -ItemType Directory -Force .sekr
sekr dataset load --db .sekr/knowledge.sqlite --source data/coder_activation.json
```

## Dataset format

`data/coder_activation.json` has metadata plus `artifacts`, `relations`, `facts`, and `task_profiles`. Metadata requires non-blank `version`, `source_commit`, and `generated_at` strings. Evidence entries and task-profile terms/references must be non-blank strings in arrays; referenced artifacts must exist. Evidence-free records are allowed only with `UNKNOWN` or `CONFLICTED` confidence. These checks apply both when loading JSON and when validating SQLite, including validation inside the public `ContextCompiler.compile()` method.

Every returned artifact retains its own evidence and confidence. Its `facts` array preserves each attached fact's ID, statement, source, evidence, confidence, freshness, source version, validity, scope, and owner. In `requirements`, artifact references remain strings and fact statements are now structured fact objects. Consumers of the previous string-only section must handle these objects. Evidence-free selected facts generate `missing_evidence` even when their artifact has evidence.

Ranking averages confidence quality and evidence presence across an artifact and its attached facts. Freshness uses the fraction of attached facts marked `current` (zero for no facts). The fixed component weights remain in `whyIncluded`. All attached facts contribute because they are included in the candidate's context. Scoring uses the loaded fact batch, including an empty batch; calling `score()` without a fact mapping scores artifact quality only and performs no fact queries.

The evaluation oracle at `data/oracle/coder_activation.json` is intentionally separate: it contains only expected artifact IDs and critical-artifact IDs, and compilation never reads it.

## Commands

Load or replace a local knowledge database from a curated dataset:

```powershell
sekr dataset load --db .sekr/knowledge.sqlite --source data/coder_activation.json
```

Validate the loaded dataset:

```powershell
python -m sekr.cli dataset validate --db .sekr/knowledge.sqlite
```

Compile task context:

```powershell
python -m sekr.cli context compile --db .sekr/knowledge.sqlite --task "activate coder values" --budget 6
```

Evaluate the compiler against the deterministic normalized-token-overlap text baseline:

```powershell
python -B -m sekr.cli context evaluate --case coder-activation --budget 6
```

Run the synthetic SIGO declarative suite using the same evaluator:

```powershell
python -m sekr.cli context evaluate --suite data/suites/sigo/suite.json --case installation --budget 6
```

Suite version 1 pins the corpus and per-case oracle with SHA-256 and declares the fixed `legacy-v1` ranking policy. Paths resolve beneath the suite directory. The suite mode loads verified bytes into temporary SQLite, reports input digests, and must not be combined with explicit legacy database, oracle, fixture, or manifest options. The oracle is used for scoring, not as input to compilation.

### Knowledge delta

Compare two commits in the current Git repository with:

```powershell
sekr delta --base REF --head REF [--output PATH]
```

`REF` values use normal Git commit-ref semantics (for example, `HEAD~1`,
`HEAD`, a branch name, or a commit ID). Both refs must resolve to commits in
the current repository. The comparison reports changes reachable from `head`
that are not reachable from `base`; it does not change the working tree or
any SEKR database. From a checkout without installing the console script, use
the equivalent module command:

```powershell
python -m sekr.cli delta --base HEAD~1 --head HEAD
```

Without `--output`, the command writes one canonical JSON document to stdout,
which is suitable for a pipeline:

```powershell
sekr delta --base HEAD~1 --head HEAD
```

```json
{
  "base": "HEAD~1",
  "head": "HEAD",
  "files": {"added": [], "modified": ["src/sekr/example.py"], "deleted": []},
  "symbols": {"added": [], "modified": [], "deleted": []},
  "impact": [],
  "commits": []
}
```

The top-level fields are `base`, `head`, `files`, `symbols`, `impact`, and
`commits`. `files` groups repository-relative POSIX paths by added, modified,
and deleted status. `symbols` uses the same groups; each Python symbol has
`path`, `qualified_name`, `kind`, and `signature`. `impact` records `source`,
`target`, `relation` (`imports` or `calls`), and `path`. `commits` contains
the `id`, `author`, `subject`, and `timestamp` for commits in the range. All
arrays are deterministically sorted.

To write the exact same UTF-8 JSON bytes to a file, provide `--output`. In
this mode stdout remains empty and stderr only confirms the destination:

```powershell
sekr delta --base HEAD~1 --head HEAD --output .sekr/knowledge-delta.json
# stderr: Wrote knowledge delta to .sekr/knowledge-delta.json
```

Invalid refs and other delta failures produce structured JSON on stdout with
a stable error code such as `DELTA_INVALID_REF`, rather than a traceback. The
error response does not include full local repository paths.

The command reads Git objects with argument-array subprocess calls and never
executes code from either ref. It reports file changes for all paths, but
symbol extraction and import/call impact analysis apply only to parseable
Python files. It does not infer natural-language semantics, update SQLite or
Neo4j, or expose the delta through MCP.

### Knowledge checks

Validate a knowledge snapshot against a deterministic baseline:

```powershell
sekr knowledge-check --input knowledge.json --baseline knowledge-baseline.json
sekr knowledge-check --input knowledge.json --baseline knowledge-baseline.json `
  --output .sekr/knowledge-check.json
```

The input and baseline can be canonical snapshots with `nodes` and
`relationships`, or validated SEKR dataset JSON files. The report identifies
added, removed, and changed records and checks duplicate node/relationship
keys plus orphan relationship endpoints in both snapshots. The command exits
`0` only when the knowledge is structurally valid and identical to the
baseline; drift or integrity violations return `1`.

Generate an approved baseline deterministically with:

```powershell
sekr knowledge-snapshot --input data/coder_activation.json `
  --output data/knowledge-baseline.json
```

The generated file is versioned and reviewed like source code. For GitLab CI,
the repository includes a blocking `knowledge-check` job in `.gitlab-ci.yml`.
It compares the input with `data/knowledge-baseline.json` and publishes
`.sekr/knowledge-check.json` as an artifact for one week. Configure
`SEKR_KNOWLEDGE_INPUT` and `SEKR_KNOWLEDGE_BASELINE` as CI/CD variables when
using a different project or environment baseline.

The GitLab workflow runs the blocking check only for Merge Request pipelines
and the default branch. The `knowledge-baseline-propose` job is manual and
non-blocking: it writes `.sekr/proposed-knowledge-baseline.json` as an
artifact and never overwrites `data/knowledge-baseline.json`. To approve a
change, review the artifact, replace the versioned baseline in a separate
commit, and let the blocking check validate that commit.

The enforcement policy is stored in `.sekr/knowledge-policy.json`. Its
default `strict` mode blocks all drift. `report-only` preserves the report but
allows the job to succeed, while `allowlist` permits only exact records listed
under `allowlist.nodes` or `allowlist.relationships`.

Evaluation output reports precision at K, critical recall, context size, false-positive rate and IDs, plus reproducibility. It never emits the oracle itself.

The candidate universe is **all artifacts in the validated dataset**, including artifacts retrieval does not return. Oracle expected IDs define the positives; all remaining dataset IDs are negatives. `falsePositiveRate = FP / (FP + TN)`, with 0.0 defined when there are no negative candidates. `candidateCount` reports the universe size; `trueNegativeCount` reports negatives not selected. Oracle IDs must belong to the dataset, and critical IDs must be expected IDs. Precision is selected positives / selected items; critical recall is selected critical IDs / all critical IDs; either is 0.0 for an empty denominator.

`contextSize` retains the selected artifact count. `contextSizeBytes` measures compact JSON serialized with sorted keys, `ensure_ascii=False`, separators `(',', ':')`, encoded as UTF-8 without a trailing newline. It measures the full compiler `ContextPackage` (including facts, sections, and explanations), versus the baseline's ordered array of selected artifact records (ID, artifact type, title, description, path, evidence, confidence). These payloads contain different information; the byte counts are not evidence that the compiler returns a smaller context. They exclude CLI pretty spacing and transport overhead.

With the curated fixture and budget 6, the compiler retrieves all four critical artifacts. The baseline misses the active-filter regression test and selects `repository.tenant_coder_repository`, which is outside the oracle's seven expected artifacts. Of the nine dataset artifacts, two are negatives, so the baseline FPR is 1 / (1 + 1) = 0.5.

```json
{
  "baseline": {
    "candidateCount": 9,
    "contextSize": 6,
    "contextSizeBytes": 1941,
    "criticalRecall": 0.75,
    "falsePositiveIds": ["repository.tenant_coder_repository"],
    "falsePositiveRate": 0.5,
    "precisionAtK": 0.8333333333333334,
    "trueNegativeCount": 1
  },
  "case": "coder-activation",
  "compiler": {
    "candidateCount": 9,
    "contextSize": 6,
    "contextSizeBytes": 6723,
    "criticalRecall": 1.0,
    "falsePositiveIds": [],
    "falsePositiveRate": 0.0,
    "precisionAtK": 1.0,
    "trueNegativeCount": 2
  },
  "reproducible": true,
  "warnings": []
}
```

Run the tests:

```powershell
pytest -q
```

## History-based benchmark

Extract a dataset from any Git repository at a pinned commit, with `path@sha`
evidence and import relations, and no curated task profiles:

```powershell
sekr dataset from-git --rev HEAD --output .sekr/dataset-head.json
```

Benchmark the compiler against the text baseline on real commits: each commit
subject is a task and the files the commit modified are its oracle, looked up
in the snapshot of its parent commit. Requires full history.

```powershell
sekr benchmark git --range HEAD --budget 8 --output .sekr/benchmark.json
```

Results: `experiment-pack/v0.2/` (graph proximity hurt retrieval, PIVOT) and
`experiment-pack/v0.3/` (seed-expansion fix, validated on held-out commits).

## MCP server

Install the MCP extra when the server is the only optional feature you need:

```powershell
python -m pip install -e ".[mcp]"
```

Start the stdio server against a validated local database:

```powershell
sekr mcp serve --db .sekr/knowledge.sqlite
```

The server exposes one tool, `compile_context`, with this input schema:

```json
{
  "type": "object",
  "properties": {
    "task": {"type": "string", "minLength": 1},
    "budget": {"type": "integer", "minimum": 0},
    "db": {"type": "string", "minLength": 1}
  },
  "required": ["task", "budget", "db"],
  "additionalProperties": false
}
```

This executable Python example starts the server and calls the tool through the dependency-light harness:

```python
import json

from sekr.mcp_harness import MCPHarness

db = ".sekr/knowledge.sqlite"
with MCPHarness(db) as client:
    client.initialize()
    result = client.call_tool(
        "compile_context",
        {"task": "activate coder values", "budget": 6, "db": db},
    )

print(json.dumps(result, indent=2, sort_keys=True))
```

The `db` tool argument is required and validated, but it cannot redirect the server to another database. Compilation always uses the database configured when the server starts with `sekr mcp serve --db ...` (or when `MCPHarness(db)` starts it); clients should pass that configured path as `db`. A successful call returns the same JSON object as `ContextCompiler.compile(...).to_dict()` and is deterministic for the same configured database and arguments. Invalid task, budget, or database inputs return an MCP tool error whose JSON text is `{"error": {"code": "...", ...}}`.

MCP traffic uses stdout exclusively: do not print banners, logs, or diagnostics there, because stdout is the JSON-RPC transport. The server emits no application diagnostics to stderr during normal operation. The CLI's pre-server failures (for example, a missing MCP installation) remain structured JSON on stdout with a non-zero exit code.

Run the real subprocess harness, which starts the server over stdio and compares it to the direct compiler:

```powershell
python -m pytest tests/test_mcp_harness.py -q
```

The harness verifies direct compiler equivalence, repeat-call determinism, structured invalid requests, and that compile output contains no evaluation-oracle fields.

## Neo4j projection

P2 projects the validated JSON fixture into Neo4j; it does not replace the SQLite compiler. Preview the projection without connecting to Neo4j:

```powershell
python -m sekr.cli ingest neo4j --source data/coder_activation.json --dry-run
```

For a live ingestion, provide the Neo4j connection through environment variables:

```powershell
$env:SEKR_NEO4J_URI = "bolt://localhost:7687"
$env:SEKR_NEO4J_USER = "neo4j"
$env:SEKR_NEO4J_PASSWORD = "your-password"
python -m sekr.cli ingest neo4j --source data/coder_activation.json
```

The graph uses `Dataset`, `Artifact`, `Fact`, and `TaskProfile` labels. Every relationship has the fixed type `RELATES_TO` and stores its semantic value in the `relation_type` property. Stable IDs and parameterized `MERGE` statements make repeated ingestion idempotent for the same projection.

The live Neo4j test runs twice against the configured endpoint and compares both summaries. It is skipped when `SEKR_NEO4J_URI`, `SEKR_NEO4J_USER`, or `SEKR_NEO4J_PASSWORD` is absent, so credentials and an external service are not required in CI.

## Scope boundaries

This PoC is local and deterministic for fixed inputs. Tenant/Coder and synthetic SIGO are examples, not evidence of validated performance across arbitrary domains. External source services, automatic oracle generation, live source ingestion, production authorization, Qdrant hybrid retrieval and further retrieval features remain deferred.
