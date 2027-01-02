---
type: report
title: "Kumonosu Performance Baseline"
description: "Deterministic 10k corpus, end-to-end scenarios, microbenchmarks and the initial budget results that drive O4/O5."
tags:
  - "performance"
  - "benchmarks"
  - "optimization"
  - "baseline"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-10-31T00:00:00Z"
status: stable
---

# Kumonosu Performance Baseline

## Status

B0 (local harness), B1 commitments (baseline) and the `.github/workflows/perf.yml` regression gate
are delivered; the workflow generates the corpus, runs microbenchmarks, builds `kumonosu`, runs
`cmd/bench` against the committed baseline and uploads artifacts even on failure. The job is
non-blocking as a required check and fails on a >10% blocking regression. Wave 5 closed the remaining
latency, index-memory and space budgets; the Linux baseline table below remains the regression-gate
reference, and the Wave 5 section records the current measurements.

## Environment

| Field | Value |
| --- | --- |
| Runner | `linux/amd64` |
| CPU | AMD Ryzen 9 6900HX |
| Go | `go1.27.3` |
| GOMAXPROCS | 16 (local); CI pins 4 |
| GOGC | 100 |
| Commit | `28046fa` (O4 slice on top) |
| Seed | `20261031` |

## Corpus

The generator lives in `benchmarks/corpus/gen`; generated bundles are gitignored and pinned by
`benchmarks/corpus/manifest.json`.

| Profile | Documents | Body bytes | Edges | Keywords | SHA-256 |
| --- | ---: | ---: | ---: | ---: | --- |
| 100 | 100 | 274,728 | 210 | 149 | `2fb0abf9…f7ffd` |
| 1k | 1,000 | 2,734,807 | 2,116 | 431 | `50f974b1…077c` |
| 10k | 10,000 | 27,269,314 | 21,689 | 500 | `b1e3aaf4…338fe` |
| dirty-10k | 10,000 | 27,269,314 | 21,689 | 500 | `7f01c967…a4a6d` |

`go run ./benchmarks/corpus/gen -out benchmarks/corpus -verify` regenerates twice and compares the
committed manifest.

## Budget results

`n=1` for the 10k baseline on the developer machine; slow CLI scenarios take ~8 s per invocation.
CI refreshes the baseline on the pinned runner with higher sample counts.

| ID | Aggregate | Baseline | Budget | Status |
| --- | --- | ---: | ---: | --- |
| `KUMONOSU-B-OKF-PARSE-10K` | p95 | 0.194 s | 20 s | pass |
| `KUMONOSU-B-OKF-PARSE-10K-COLD` | p95 | 0.194 s | 20 s | pass |
| `KUMONOSU-B-OKF-PARSE-10K-WARM` | p95 | 0.206 s | — | baseline |
| `KUMONOSU-B-STORE-INGEST-10K` | p50 | 7.308 s | 30 s | pass |
| `KUMONOSU-B-STORE-LOAD-10K` | p50 | 816.918 ms | — | baseline |
| `KUMONOSU-B-STORE-BM25-10K` | p95 | 61.306 ms | — | baseline |
| `KUMONOSU-B-STORE-EXPLAIN-10K` | p95 | 161.941 ms | — | baseline |
| `KUMONOSU-B-STORE-SYNC-10K-NONE` | p50 | 0.140 s | — | baseline |
| `KUMONOSU-B-STORE-SYNC-10K-1PCT` | p50 | 1.255 s | 2 s | **pass** |
| `KUMONOSU-B-CLI-VERSION-COLD` | p95 | 4.249 ms | 50 ms | pass |
| `KUMONOSU-B-CLI-SEARCH-KEYWORD-10K` | p95 | 62.217 ms | 80 ms | pass |
| `KUMONOSU-B-CLI-SEARCH-FUZZY-10K` | p95 | 180.444 ms | 120 ms | **fail** |
| `KUMONOSU-B-CLI-SEARCH-BM25-10K` | p95 | 77.682 ms | 150 ms | pass |
| `KUMONOSU-B-CLI-SEARCH-HYBRID-10K` | p95 | 101.124 ms | 180 ms | pass |
| `KUMONOSU-B-CLI-EXPLAIN-10K` | p95 | 422.175 ms | 150 ms | **fail** |
| `KUMONOSU-B-CLI-AUDIT-10K` | p95 | 0.990 s | 5 s | pass |
| `KUMONOSU-B-CLI-EXPORT-RAW-10K` | p95 | 1.384 s | 30 s | pass |

## Wave 5 re-measurement (2026-12-19)

The same 10k corpus (`b1e3aaf4…338fe`) on a developer machine after the Wave 5 optimizations:

| Field | Value |
| --- | --- |
| Runner | `darwin/arm64` (Apple M1 Pro, 10 cores) |
| Go | `go1.27.5` |
| GOMAXPROCS | default (10) |
| GOGC | 100 |
| Command | `go run ./cmd/bench -corpus benchmarks/corpus/10k -scenario all -samples 3 -kumonosu /tmp/kumonosu -baseline=` |
| Commit | Wave 5 changes on `main` |

| ID | Value | Budget | Status |
| --- | ---: | ---: | --- |
| `KUMONOSU-B-OKF-PARSE-10K` | 0.186 s | 20 s | pass |
| `KUMONOSU-B-OKF-PARSE-10K-COLD` | 0.186 s | 20 s | pass |
| `KUMONOSU-B-OKF-PARSE-10K-WARM` | 0.175 s | — | baseline |
| `KUMONOSU-B-STORE-INGEST-10K` | 2.747 s | 30 s | pass |
| `KUMONOSU-B-STORE-LOAD-10K` | 130.460 ms | — | baseline |
| `KUMONOSU-B-STORE-BM25-10K` | 47.645 ms | — | baseline |
| `KUMONOSU-B-STORE-EXPLAIN-10K` | 52.596 ms | — | baseline |
| `KUMONOSU-B-STORE-SYNC-10K-NONE` | 0.242 s | — | baseline |
| `KUMONOSU-B-STORE-SYNC-10K-1PCT` | 1.368 s | 2 s | pass |
| `KUMONOSU-B-CLI-VERSION-COLD` | 30.169 ms | 50 ms | pass |
| `KUMONOSU-B-CLI-SEARCH-KEYWORD-10K` | 52.112 ms | 80 ms | pass |
| `KUMONOSU-B-CLI-SEARCH-FUZZY-10K` | 71.545 ms | 120 ms | pass |
| `KUMONOSU-B-CLI-SEARCH-BM25-10K` | 60.575 ms | 150 ms | pass |
| `KUMONOSU-B-CLI-SEARCH-HYBRID-10K` | 67.709 ms | 180 ms | pass |
| `KUMONOSU-B-CLI-EXPLAIN-10K` | 116.489 ms | 150 ms | pass |
| `KUMONOSU-B-CLI-AUDIT-10K` | 0.186 s | 5 s | pass |
| `KUMONOSU-B-CLI-EXPORT-RAW-10K` | 1.095 s | 30 s | pass |

| Space and memory metric | Before Wave 5 (same harness) | After Wave 5 | Budget | Status |
| --- | ---: | ---: | ---: | --- |
| SQLite database | 115.172 MB | 107.051 MB | — | baseline |
| Documents table | 41.504 MB | 41.504 MB | — | baseline |
| FTS tables | 47.316 MB | 47.316 MB | — | baseline |
| Edges table | 2.387 MB | 2.387 MB | — | baseline |
| Free pages | 0.508 MB | 0.508 MB | — | baseline |
| WAL after close | 0.000 MB | 0.000 MB | — | baseline |
| Index / body ratio | 3.411× | 0.867× | < 3.0× | pass |
| Release binary | 17.967 MB | 17.967 MB | < 25 MB | pass |

`KUMONOSU-B-SPACE-ZSTD-RATIO` reports 0.000 on the pure-Markdown 10k corpus (no binary bodies); blob
compression remains covered by the 0.245 baseline fixture in the Space and memory table above.

## Microbenchmarks

`benchmarks/baseline/micro.txt` is the raw `-benchtime=1x -benchmem` capture.

| Benchmark | Time | Allocated |
| --- | ---: | ---: |
| `ParseCorpus/corpus=1k/cache=off` | 37.2 ms | 41.7 MB |
| `ParseCorpus/corpus=1k/cache=on` | 21.1 ms | 14.3 MB |
| `ParseCorpus/corpus=10k/cache=off` | 300.9 ms | 383.2 MB |
| `ParseCorpus/corpus=10k/cache=on` | 199.4 ms | 144.2 MB |
| `SearchCorpus/mode=keyword` | 27.9 ms | 25.6 MB |
| `SearchCorpus/mode=fuzzy` | 228.7 ms | 49.6 MB |
| `SearchCorpus/mode=hybrid` | 218.8 ms | 49.6 MB |
| `SearchBuild10K` | 1.43 s | 893.6 MB |
| `Navigation10K/list` | 4.1 ms | 5.7 MB |
| `Navigation10K/show` | 0.05 ms | 1.1 KB |
| `Navigation10K/backlinks` | 0.04 ms | 0.9 KB |
| `Navigation10K/relate` | 0.19 ms | 49.6 KB |
| `IngestCorpus` | 7.52 s | 19.2 GB |
| `LoadCorpus` | 845 ms | 425 MB |
| `BM25Corpus` | 90.3 ms | 7.8 KB |
| `FuzzyHitsCorpus` | 125.7 ms | 36.3 MB |
| `SyncNoChangeCorpus` | 0.167 s | 44.2 MB |
| `Sync1PctCorpus` | 1.383 s | 693.7 MB |

## Space and memory

| Metric | Baseline | Budget | Status |
| --- | ---: | ---: | --- |
| SQLite database | 88.121 MB | — | baseline |
| Documents table | 17.230 MB | — | baseline |
| FTS tables | 47.195 MB | — | baseline |
| Edges table | 2.082 MB | — | baseline |
| Free pages | 0.508 MB | — | baseline |
| WAL after close | 0.000 MB | — | baseline |
| Stored / raw body ratio (zstd) | 0.245 | < 0.60 | pass |
| Release binary | 14.488 MB | < 25 MB | pass |
| Index / body ratio | 3.411× | < 3.0× | **fail** |
| Peak RSS during ingest | 462.387 MB | — | baseline |

## Scorer overhead

`--scorer` adds bounded context construction, score blending and one subprocess invocation. The
in-process overhead at the first-slice cap (`candidate_k = 100`) on the environment above:

| Benchmark | Time | Memory | Allocs |
| --- | ---: | ---: | ---: |
| `BenchmarkScorerCandidates100` | ~69 µs | 76 KiB | 412 |
| `BenchmarkScorerBlend100` | ~6.6 µs | 19 KiB | 104 |
| `BenchmarkScorerRequestMarshal100` | ~167 µs | 82 KiB | 3 |

The extension process dominates end-to-end latency; these numbers cover core context building,
blending and request encoding. Reproduce with:

```sh
go test ./engine/operations ./engine/extensions -run '^$' -bench Scorer -benchmem
```

## Findings for O4/O5

- **O4 — time (Wave 5 closed all budgets).** Fuzzy search moved from 180 ms to 72 ms and explain
  from 422 ms to 116 ms; keyword is 52 ms, hybrid 68 ms, BM25 61 ms, and store-level BM25/explain
  are 48 ms/53 ms. The fast paths keep ranking and response bytes unchanged:
  - fuzzy loads candidate postings in bounded `IN` batches, caches token similarity across fields,
    scores with flat arrays instead of per-document maps, and fetches only top-K document metadata
    and snippets;
  - keyword search applies a conservative SQL metadata prefilter for ASCII tokens and uses an
    allocation-free keyword matcher over `search_keywords_json`;
  - BM25 selects the ranked top-K from FTS5 before joining documents, and explain resolves target
    evidence by rowid; the hybrid explain path loads lexical and fuzzy data once and reuses the
    same hits/explanations for the target;
  - the in-memory index stores compact sorted `int32` postings, keeps raw bodies by reference
    instead of copying stripped Markdown, and computes snippets only for retained top-K hits.
- **O5 — space (Wave 5 closed the remaining tuning).** On the same 10k harness the SQLite database
  shrank from 115.172 MB to 107.051 MB (-8.121 MB, -7.0%) by dropping the duplicate
  `search_vocabulary` table in schema v13 (vocabulary terms come from the `search_tokens` primary
  index), delta-varint encoding posting lists, and adding partial indexes for search document IDs
  and privacy alias lookups. FTS (47.3 MB) and documents (41.5 MB) still dominate the file; the
  search index/body ratio fell from 3.411× to 0.867×, comfortably under the 3.0× budget.
- **Keep.** Parse, ingest, BM25, keyword, fuzzy/hybrid search, explain, incremental sync,
  audit, export, cold version, zstd ratio and binary size all meet their budgets.

## Reproduce

```sh
go run ./benchmarks/corpus/gen -out benchmarks/corpus
go run ./cmd/bench -corpus benchmarks/corpus/10k -scenario all \
  -samples 1 -kumonosu /tmp/kumonosu -baseline= -json > benchmarks/baseline/10k.json || true
go test -run '^$' -bench 'BenchmarkParseCorpus|BenchmarkSearchCorpus' \
  -benchtime=1x -benchmem ./engine/okf ./engine/search
```

The CI gate compares blocking IDs against `benchmarks/baseline/10k.json` and fails on a >10%
regression. Baselines change only through a `perf:` PR.

## History

| Date | Commit | Change |
| --- | --- | --- |
| 2026-10-31 | `c31dbc6` | Initial B0 corpus, harness, microbenchmarks and baseline |
| 2026-10-31 | O4 slice | Metadata keyword search, lazy search, slimmer index; keyword and audit budgets pass |
| 2026-10-31 | O4 slice 2 | Persistent token postings and compact fuzzy/hybrid; hybrid budget passes |
| 2026-10-31 | O4 slice 3 | Persistent explain evidence; explain 3.05 s → 472 ms |
| 2026-10-31 | O4 slice 4 | Incremental sync; no-op 148 ms, 1% 1.24 s, both budgets pass |
| 2026-10-31 | O4 slice 5 | Vocabulary-prefiltered fuzzy; hybrid 101 ms, fuzzy 180 ms |
| 2026-12-19 | Wave 5 | Compact index postings, shared explain pass, keyword/FTS fast paths; fuzzy 72 ms, explain 116 ms, keyword 52 ms, BM25 61 ms |
| 2026-12-19 | Wave 5 | Schema v13 drops duplicate vocabulary, delta-varint postings and partial indexes; DB 115.172 → 107.051 MB, index ratio 3.411× → 0.867× |

## Related Documents

- [Optimization specification](../specs/optimization.md)
- [Benchmark proposal](optimization/proposal-benchmarks.md)
- [Time/space proposal](optimization/proposal-time-space.md)
- [Benchmark registry](https://github.com/prulloac/kumonosu/blob/main/benchmarks/registry.json)
- [Benchmark queries](https://github.com/prulloac/kumonosu/blob/main/benchmarks/queries.json)
