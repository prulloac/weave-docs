---
type: specification
title: "In-Memory Read Cache"
description: "Bounded, generation-validated per-process caching of SQLite-derived read models for hot access, without becoming a persistence layer or fallback query backend."
tags:
  - "specification"
  - "cache"
  - "memory"
  - "sqlite"
  - "performance"
status: draft
---

# Specification: In-Memory Read Cache

## 1. Overview

This contract defines the optional in-memory read cache over the SQLite-authoritative persistence
layer. It makes hot reads faster for long-lived processes without changing storage semantics or
privacy boundaries. The decision is
[ADR 0022](../architecture/adr/0022-in-memory-read-cache.md); the persistence contract is
[SQLite-Authoritative Persistence](sqlite-authoritative-persistence.md).

The cache is not the existing parse cache (`cache`/`--no-cache`). The parse cache is an on-disk
parser optimization; this cache is an in-process read model over SQLite and has no persistent files.

## 2. Goals and Non-Goals

### Goals

- Avoid repeated loading and graph/search-structure construction for repeated reads in one process.
- Preserve SQLite snapshot visibility, including external writers and watch commits.
- Keep memory bounded and evictable without affecting correctness.
- Preserve per-request privacy and authorization behavior.
- Prove value with cold/warm measurements against the Wave 5 budgets.

### Non-Goals

- A cross-process cache, shared memory service or daemon.
- Persisting cache files or adding a second on-disk state store.
- Caching writes or becoming an authoring source of truth.
- Replacing SQLite fast paths, FTS, `vec0` or page cache.
- Changing search formulas, ranking or query result schemas.
- Caching decrypted sensitive bodies across requests.

## 3. Contracts

### 3.1 Cache model

A cache entry is a read model built from one committed SQLite snapshot for one bundle root. The
entry may contain the parsed bundle, graph, lazy search structures or similar derived objects. It
must not contain authored state or anything that cannot be rebuilt from SQLite.

Cache identity includes:

- database identity/path;
- normalized bundle root (or workspace source alias + root);
- schema version and derived-index version;
- tokenizer identity;
- committed generation or equivalent snapshot token.

Query-specific filters, top-K, scorer/reranker settings and per-request decryption are applied to
the cached read model; query responses are not cached as opaque result objects.

### 3.2 Coherence and invalidation

- Every cached read validates the current committed generation before serving an entry. The
  implementation may use SQLite `PRAGMA data_version` for external commits plus an explicit
  in-process generation for own writes, or an equivalent transaction/snapshot token.
- A validation mismatch evicts the entry and reloads from SQLite before answering.
- Own `ingest`, `rebuild`, `sync`, `store`, `mv`, workspace reconcile and watch commits invalidate
  affected entries before returning.
- Schema/derived-index version changes, tokenizer identity changes, database path changes and
  configuration/policy changes invalidate entries.
- A miss, eviction or database error goes to SQLite. The cache never parses Markdown as a fallback
  and never returns a result from a snapshot that failed validation.
- One request must not mix cached objects from two generations.

### 3.3 Bounds and eviction

- The cache is bounded by both entry count and approximate byte size; eviction is LRU or an
  equivalent deterministic policy.
- Proposed default budget: 16 entries and 64 MiB per process, with workspace source entries sharing
  the same budget. Final defaults are set from benchmark evidence (open question C1).
- Entries larger than the budget are not cached; a process with many workspace sources evicts
  entries rather than growing without bound.
- Eviction must be safe under concurrent reads: an in-flight reader keeps its own snapshot
  reference; eviction only removes the cache's ownership.
- Cache shutdown/process exit releases entries; no cleanup protocol is required.

### 3.4 Privacy and authorization

- Cache entries store the persisted representation (ciphertext for encrypted bodies, aliases for
  tokenized/hashed content, stored privacy metadata). They do not store decrypted plaintext.
- `--allow-sensitive` and other per-request projections are applied after loading the entry and are
  never cached across requests or policy states.
- Cache entries are per process and never shared between users, servers or separate MCP sessions.
- A failed privacy/key operation is not cached as a successful result.

### 3.5 Where it applies

- Long-lived MCP servers and watch loops are the primary beneficiaries.
- One-shot CLI commands may use a request-local cache only when it reduces duplicate work within
  the process; they do not create cross-invocation cache state.
- Workspace/multi-source reads cache per source root and apply existing merge/ambiguity rules
  outside the cache.
- Cache behavior is internal; no new `--json` fields or output contract are added unless a separate
  spec defines them. Benchmarks and verbose diagnostics may report internal hit/miss counts in
  tests only.

## Ownership

Product paths below are relative to the `kumonosu` repository. Documentation changes in `kumonosu-docs`
are controller-owned and serialized.

| Slice | Paths | Symbols | Notes |
| --- | --- | --- | --- |
| `cache-core` | `engine/cache/**` | new cache package: key, entry, LRU/byte accounting, generation validation | New package; no existing product package may be edited in this slice |
| `cache-integration` | `engine/operations/**`, `mcp/**` | integration hook and invalidation calls | `serialized: depends on SQLite-Authoritative Persistence and cache-core; do not dispatch with operations-read or mcp-persistence` |
| `cache-bench` | `cmd/bench/**` | cold/warm cache scenarios and baseline comparisons | `serialized: after cache-integration; tests for cache internals stay in engine/cache/**` |

## Design

### 5.1 Cache lifecycle

```text
request
  -> validate DB + bundle + derived-index version (SQLite)
  -> lookup cache entry by identity
  -> if hit: validate committed generation (data_version/generation)
       -> valid: serve read model
       -> stale: evict and reload from SQLite
  -> if miss: load committed snapshot from SQLite -> build read model -> insert if within budget
  -> apply per-request filters/scoring/decryption -> response
```

### 5.2 SQLite first

SQLite FTS5, `vec0`, partial indexes and SQLite page cache remain the primary fast paths for
keyword/BM25/fuzzy/semantic queries. The in-memory cache primarily avoids reconstructing loaded
bundles, graphs and lazy postings for repeated navigation/audit/explain reads. A cache must not
bypass SQLite query planning where SQLite can answer directly with lower memory cost.

### 5.3 Concurrency

Cache access is concurrency-safe under `go test -race`. Readers hold an immutable snapshot/read
model; writers invalidate by generation rather than mutating a shared model in place. A watcher or
external writer commit must be visible on the next validated read.

### 5.4 Implementation notes

The integrated implementation persists `bundles.generation` (schema v15) and increments it on
committed bundle writes; the validator re-reads committed SQLite state before serving a hit. Cached
paths are `openEngine` reads (parse/graph/list/show/backlinks/path/audit/relate/fuzzy explain/rerank
search), `searchHybridBM25`, semantic metadata lookup, scorer store lookups and export bundle
loading. Persistent search fast paths, embedding/extension-data queries, write preconditions and
dry-run validation remain direct SQLite queries. Cache budgets remain the package defaults (16
entries / 64 MiB) until benchmark evidence sets final values.

### 5.5 Measurements

Benchmarks compare uncached SQLite reads with cached hot reads for MCP-like repeated requests and
verify cold CLI latency does not regress. The Wave 5 10k budgets remain the regression floor:
keyword 80 ms p95, fuzzy 120 ms, BM25 150 ms, hybrid 180 ms, explain 150 ms, audit 5 s, 1% sync
2 s. Memory benchmarks record peak cache size and eviction counts.

## Testing

- Hit/miss parity: cached and uncached responses are byte-identical for all read tools.
- External writer test: open two store handles, commit in one, validate the other process/handle
  observes the change on the next read.
- Own-write test: `ingest`, `sync`, `store`, `mv`, `rebuild` and watch reconcile invalidate the
  affected bundle before returning.
- Workspace test: source change/removal/reconcile evicts only affected source entries; ambiguity and
  merge behavior are unchanged.
- Privacy test: encrypted bodies remain encrypted in the cache; `--allow-sensitive` does not leak a
  decrypted body into a later request without the flag; tokenized/hashed aliases remain stored
  forms.
- Bounds test: many large entries stay within entry/byte budgets and evict deterministically.
- Race test: concurrent readers, writer invalidations and eviction pass `go test -race`.
- Failure test: a cache miss with missing/unindexed/incomplete DB returns the SQLite persistence
  errors; no Markdown parsing fallback occurs.
- Benchmarks show warm repeated reads improve and cold CLI/SQLite budgets do not regress.

## Acceptance Criteria

1. SQLite remains the only source of truth; deleting the cache changes latency only.
2. No stale cache entry is served after an own write, watch commit or externally committed SQLite
   transaction.
3. Memory is bounded by documented entry and byte budgets; eviction and concurrent access are race
   free.
4. Cached entries never contain decrypted plaintext or cross-request sensitive projections.
5. Warm MCP-like reads improve or meet the measured target without regressing Wave 5 cold budgets.
6. The full verification and race suites pass with cache enabled and disabled.

## Open questions

- **C1 — default budgets:** confirm proposed 16 entries / 64 MiB per process after benchmark data;
  decide whether budgets are constants or internal config.
- **C2 — enablement:** decide whether the read cache is always on for long-lived processes or
  controlled by an internal/experimental switch during rollout.
- **C3 — naming:** confirm the existing `cache`/`--no-cache` parse-cache surface stays unchanged and
  this read cache has no user-facing flag initially.

## Related Documents

- [ADR 0022: In-Memory Read Cache](../architecture/adr/0022-in-memory-read-cache.md)
- [ADR 0021: SQLite as the Sole Persistence Layer](../architecture/adr/0021-sqlite-sole-persistence-layer.md)
- [SQLite-Authoritative Persistence](sqlite-authoritative-persistence.md)
- [Storage & Sync](storage-and-sync.md)
- [MCP Server](mcp-server.md)
- [Optimization Program](optimization.md)
- [ROADMAP](../ROADMAP.md)
