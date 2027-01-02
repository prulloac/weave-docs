---
type: specification
title: "Performance and Maintainability Optimization Specification"
description: "Continuous optimization program for Kumonosu time, space, startup, maintainability and user experience with benchmarks, budgets and regression gates."
tags:
  - "specification"
  - "performance"
  - "benchmarks"
  - "maintainability"
  - "v1"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-10-29T00:00:00Z"
status: stable
---

# Specification: Performance and Maintainability Optimization

This program was delivered in ordered slices through Wave 5. The 0.7 release did not depend on
closing the post-1.0 time and space budgets, and all measured 10k-corpus budgets now pass
(see [Performance baseline](../architecture/performance.md)).

## 1. Overview

This is a cross-cutting program, not a user-facing feature. It establishes measurements, budgets and
a repeatable workflow so time, space, startup, maintainability and user experience improve without
changing search ranking, the contract or storage semantics.

The program ships in slices ordered **maintainability → UX → benchmarks → time/space**. Every
time/space slice records a before/after number; every slice keeps the full verification gate green.

Non-goals:

- Changing ranking formulas, weights or calibration expectations.
- Rewriting the engine in another architecture.
- Premature concurrency or worker pools without measurements.
- GC tuning, `unsafe` or assembly hot paths.
- Changing the CLI contract for performance reasons.
- A UI or interactive editor; UX work stays CLI-first.

## 2. Contracts

### 2.1 Benchmark corpus

- `benchmarks/corpus/` generates deterministic bundles of 100, 1,000 and 10,000 documents.
- Each document has frontmatter (`type`, `keywords`), a short description, a 1–4 KiB body, and 0–5
  links to other generated documents.
- Generation is seeded and checked in as a script; the corpus itself is generated on demand and not
  committed.
- A calibration-like manifest pins document counts, average body size and link density.

### 2.2 Benchmark entry points

```sh
go test ./engine/okf -run '^$' -bench . -benchmem
go test ./engine/search -run '^$' -bench . -benchmem
go test ./storage/sqlite -run '^$' -bench . -benchmem
go test ./engine/compression -run '^$' -bench . -benchmem
go run ./cmd/bench -corpus benchmarks/corpus/10k -json
```

- `cmd/bench` drives end-to-end CLI-equivalent flows: ingest, sync, search per mode, explain, audit
  and export.
- Benchmarks must not depend on network, wall-clock time of day or random seeds beyond the pinned
  generator seed.

### 2.3 Budgets

Measured on the standard CI runner with the 10,000-document corpus unless noted:

| Dimension | Budget |
| --- | --- |
| Cold `kumonosu version` | < 50 ms |
| Parse 1,000 documents | < 2 s |
| Ingest 10,000 documents | < 30 s |
| Incremental sync, 1% changed | < 2 s |
| Keyword search, p95 | < 80 ms |
| Fuzzy search, p95 | < 120 ms |
| BM25 search, p95 | < 150 ms |
| Explain, p95 | < 150 ms |
| Search index memory | < 3× total body bytes |
| Stored binary bodies with zstd | < 60% of raw binary body bytes on the corpus |
| Release binary | < 25 MB |

- Budgets are goals for the program; each optimization slice must move at least one budget or remove
  a listed hotspot.
- A tracked benchmark regressing by more than **10%** fails the performance job once the baseline is
  committed. The committed `benchmarks/baseline/10k.json` gate runs in
  `.github/workflows/perf.yml` and remains non-blocking because it is not a required PR check.

### 2.4 Maintainability targets

- No Go source file above 1,200 lines; any file that grows past it must be split in the same PR.
  Completed hotspot splits target lower per-file limits, such as storage files at or below 600
  lines.
- Completed hotspot splits: `storage/sqlite` (`store`, `schema`, `write`, `sync`, `read`, `fts`,
  `enrichment`), `engine/operations` (`execute`, `read`, `write`, `search`, `extensions`, `multi`,
  `multi_read`, `multi_target`, `multi_write`, `export`, `helpers`) and `cmd/kumonosu` (`main`,
  `flags`, `output`, `request`, `sources`, `config`, `help`). `Executor.Execute` is table-driven.
- One shared CLI test harness for envelope decoding, temp bundles and DB inspection replaces
  duplicated per-feature helpers.
- Error mapping lives in one table per boundary (operations, CLI, MCP) instead of scattered switches.
- Dependency direction stays `contract -> okf/graph -> search/nav -> operations -> cmd/kumonosu`;
  `storage/sqlite` may import engine packages but never `cmd` or `mcp`.
- New packages require a package comment and at least one table-driven test.

### 2.5 User experience targets

- Recurring flags must be configurable once: global config file plus `KUMONOSU_*` environment variables
  (see [Configuration](configuration.md)).
- Setting up a bundle for daily use takes at most two commands after configuration: `ingest` then
  `search`.
- Every non-zero exit prints an actionable next step, not only the failure.
- `--help` lists global config keys and points to `kumonosu config show`.
- Errors name the offending flag, environment variable or file path.
- No UX change may make JSON output or exit codes less deterministic.

## 3. Behavior

### 3.1 O1 — Maintainability

Ordered first so later measurement and UX work land on a tractable codebase.

- Split hotspot files by responsibility without behavior changes; goldens, BDD and calibration must
  stay unchanged.
- Consolidate CLI test helpers and error-code assertions into one harness.
- Add CI static analysis (golangci-lint/staticcheck), vulnerability scanning and a coverage trend.
- Add an executable dependency-direction check (forbidden imports between packages).
- Consolidate error-code mapping per boundary and keep `kumonosu contract --json` in sync.
- Keep `go vet`, gofmt across every package, docs-lint and markdownlint in the required gate.
- Details and exit criteria: [Proposal: maintainability](../architecture/optimization/proposal-maintainability.md).

Delivered: hotspot file splits (including `mcp/server.go`, storage `write`/`schema`/`embeddings`,
operations `export`/`write`/`search`/`explain`, CLI `main`/`config`/`flags`/`output`/`workspace`,
contract type groups and docs-lint helpers; production files stay at or below 600 lines and tests
below the 1,200-line cap), the shared CLI test harness, dependency-direction guard, CI static
analysis/coverage/vulnerability gate, the table-driven operation dispatch, and one operations error
table plus one CLI error-policy table covering all 17 codes.

### 3.2 O2 — User experience

Global configuration is shipped; the remaining UX work precedes benchmarks because it changes the
commands and output the benchmarks exercise.

- Rewrite top-level and per-command help; add `kumonosu help <cmd>` and help topics; accept
  `--opt=value` and global flags before or after the command.
- Unify the error/exit contract: stable code, exit status, message and remediation hint in human and
  JSON modes; make empty-result exits consistent.
- Add `--dry-run` to write commands and `--no-input` for non-interactive confirmation failures.
- Finish configuration UX (platform paths, DB location decision, typed `config show`; project
  config deferred until after 1.0).
- Pin machine-output schemas and add `quiet`/`verbose`/`NO_COLOR` feedback controls.
- Improve onboarding, completion and local-first/privacy messaging.
- Details and exit criteria: [Proposal: UX](../architecture/optimization/proposal-ux.md).

Delivered so far: help/errors/safety, platform config and cache paths, `config get`, typed
provenance and goldens, `WatchEvent` JSONL, the additive schema gate, the
[database location decision](../architecture/adr/0002-config-paths-and-db-location.md), and
feedback controls (`--quiet`, `--verbose`, TTY progress, `--ascii`, `NO_COLOR`),
onboarding/completion (start screen, empty-state hints, shell scripts), and local-first trust
(`config paths`, extension search paths, no-telemetry statement and privacy diagnostics).

### 3.3 O3 — Benchmarks

Runs after the qualitative foundations so corpus, harness and command output are stable.

- Add benchmarks and `cmd/bench`, generate the corpus, and publish
  `architecture/performance.md` with the baseline table.
- Record CPU, allocations, DB size, index memory and binary size.
- No production behavior changes in this phase.
- Details and IDs: [Proposal: benchmarks](../architecture/optimization/proposal-benchmarks.md).

Delivered: the deterministic 100/1k/10k/dirty-10k corpus and manifest, 40 queries, the registry
and ID constants, package benchmarks for parser/search/storage, `cmd/bench`, the 10k baseline and
the `perf.yml` regression-gate workflow. Results and O4/O5 findings are in
[Performance baseline](../architecture/performance.md).

### 3.4 O4 — Time

Candidates, validated by profiles before implementation:

- Reuse zstd encoders with `sync.Pool` instead of allocating per document.
- Cache key resolution per bundle root and per command instead of reading `security.yaml` per concept.
- Merge `documentHashes` and `documentCodecs` into one query.
- Update FTS rows only for changed documents during sync instead of rebuilding the whole bundle.
- Decode bodies lazily for `list`, `audit`, `graph` and `relate`, which never need bodies.
- Avoid re-parsing the bundle for enrichment by passing the parsed concepts through.
- Reduce CLI startup work: defer DB and cache setup until the command needs it.

Delivered slices: keyword search answers from SQLite metadata, graph/search views are lazy, the
in-memory index dropped dead body/token projections and stores sorted compact postings without
copying stripped bodies, fuzzy/hybrid use persistent token postings (`search_tokens`, with the
vocabulary derived from its covering primary key), explain runs one shared persistent hybrid pass
and resolves target FTS evidence by rowid, keyword search prefilters metadata in SQL and matches
tokens without allocations, BM25 selects top-K from FTS before joining document metadata, sync is
incremental, zstd encoder/decoder state is pooled (C5), and parsed security key files are cached
with mtime/size invalidation while environment keys stay authoritative (C8). Wave 5 re-measurement
on the 10k corpus passes every budget: keyword 52 ms, fuzzy 72 ms, BM25 61 ms, hybrid 68 ms,
explain 116 ms, audit 0.19 s, no-op sync 0.24 s and 1% sync 1.37 s.

Each candidate PR includes `benchstat`-style before/after numbers and is reverted if it regresses a
tracked budget beyond the 10% gate. Details: [Proposal: time and space](../architecture/optimization/proposal-time-space.md).

### 3.5 O5 — Space

- Tune zstd level and window for the measured document size distribution; keep determinism.
- Remove duplicate index rows where FTS5 already covers a field.
- Evaluate compact postings (delta + varint) only after the search index refactor; posting compression
  stays out of scope until then.
- Report database size split by documents, FTS and edges in `cmd/bench`.
- Never trade correctness or privacy for size: ciphertext stays uncompressed and hashes stay salted.

Delivered: dropped the duplicate `search_vocabulary` table in schema v13 (vocabulary terms come from
the `search_tokens` covering index), added partial indexes for search document IDs and privacy alias
lookups, and encoded posting lists as delta-encoded unsigned varints. On the 10k corpus the database
is 107.05 MB (down from 115.17 MB before Wave 5) and the search index/body ratio is 0.87× (down
from 3.41×); the DB split stays reported by `cmd/bench` and zstd blob compression still meets its
60% budget.

### 3.6 O6 — Continuous gate

- Add a non-blocking GitHub Actions performance job on `main` that runs `cmd/bench` and uploads
  results.
- Commit the baseline JSON; the job fails on >10% regressions for tracked benchmarks.
- PRs touching `engine/`, `storage/` or `cmd/` may request the perf label to run the comparison.
- Release workflow (see [Release Automation](release-automation.md)) runs the functional gate, not
  the full benchmark, to keep release time bounded.

Delivered: `.github/workflows/perf.yml` runs on `main` pushes, manual dispatch and `perf`-labeled
PRs; the baseline gate fails the job on a >10% blocking regression, uploads artifacts even on
failure, and keeps its non-blocking required-check status. The release workflow does not run the
full benchmark.

## 4. Data Flow

```text
O1 maintainability (guards, splits, harness)
  -> O2 UX (help, errors, safety, config)
  -> O3 benchmarks/corpus -> cmd/bench -> baseline JSON + performance.md
  -> O4/O5 time/space optimization PRs -> CI perf job compares against baseline
```

## 5. Validation and Errors

| Condition | Behavior |
| --- | --- |
| Benchmark corpus missing | `cmd/bench` fails with usage exit `2` |
| Trace/profile unavailable | Report partial metrics, no failure |
| Regression >10% on a tracked benchmark | Perf job fails |
| Behavior change detected by goldens/BDD | PR blocked by the full gate |
| New file above 1,200 lines | Review blocker; split in the PR |

## 6. Testing

- Benchmark results are deterministic within a tolerance for the pinned corpus and Go version.
- `cmd/bench` smoke test on the 100-document corpus in `go test`.
- Baseline JSON schema validated.
- Goldens, conformance, calibration and BDD suites unchanged by refactors.
- Dependency-direction check has a failing fixture and a passing repository run.
- Configuration precedence, `config show/path/init` and remediation messages covered by CLI tests.
- UX changes keep goldens and JSON output stable.
- Race suite green for every optimization slice.

## 7. Acceptance Criteria

Delivered through Wave 5: all criteria below are met and the spec is stable.

- Benchmarks, baseline and budgets are published and reproducible.
- Every shipped optimization slice reports before/after measurements and moves at least one budget
  or removes a listed hotspot.
- `storage/sqlite/store.go`, `engine/operations/operations.go` and `cmd/kumonosu/main.go` are split
  below the line limit with no behavior change.
- The CLI test harness is shared across feature suites.
- Global configuration and environment variables replace recurring flags, with visible precedence and
  actionable errors.
- Ranking calibration, contract goldens and the full verification gate stay green.
- The performance CI job fails on regressions above 10% once the baseline is committed.

## Related Documents

- [Optimization research: maintainability](../architecture/optimization/research-maintainability.md)
- [Optimization research: UX](../architecture/optimization/research-ux.md)
- [Proposal: benchmarks](../architecture/optimization/proposal-benchmarks.md)
- [Proposal: time and space](../architecture/optimization/proposal-time-space.md)
- [Proposal: maintainability](../architecture/optimization/proposal-maintainability.md)
- [Proposal: UX](../architecture/optimization/proposal-ux.md)
- [Storage & Sync](storage-and-sync.md)
- [BM25 Ranking](bm25-ranking.md)
- [Compression](compression.md)
- [Extension Subprocess IPC](extension-ipc.md)
- [Release Automation](release-automation.md)
- [Configuration](configuration.md)
- [Architecture](../architecture/index.md)
- [ROADMAP](../ROADMAP.md)
