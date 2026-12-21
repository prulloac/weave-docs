---
type: Architecture Decision Record
title: "ADR 0022: In-Memory Read Cache over SQLite"
description: "Keep parsed bundles, graphs and search structures in memory only as a bounded, generation-validated per-process read-through cache and write-build pipeline over SQLite."
tags:
  - "architecture"
  - "cache"
  - "memory"
  - "sqlite"
  - "performance"
status: proposed
---

# ADR 0022: In-Memory Read Cache over SQLite

## Context

[ADR 0021](0021-sqlite-sole-persistence-layer.md) makes physical SQLite the only persistence and
query backend. That removes the in-memory fallback but does not remove the need for fast reads:
loading a parsed bundle, graph and lazy search structures from SQLite on every call is unnecessary
for long-lived MCP servers, watch loops and repeated in-process queries. The existing Wave 5
benchmarks show that persistent SQLite fast paths meet the current latency budgets; a cache must
improve hot access without reintroducing stale reads, unbounded memory or a second source of truth.

A one-shot CLI process cannot share a process cache across invocations. SQLite WAL, the SQLite page
cache and the operating-system page cache are the primary hot path for that case. A second
cross-process cache or daemon would add invalidation and operational complexity for little gain.

## Decision

1. **Cache only derived read models.** A cache entry holds a read model built from a committed
   SQLite snapshot, such as a loaded bundle, graph and lazy search structures. It never holds
   authored state, writes, or data that is absent from SQLite. SQLite remains the source of truth;
   evicting or losing the cache changes latency only.
2. **Per-process, bounded and disposable.** The cache is in memory inside one process, bounded by
   entry and byte budgets, and has no persistent cache file, daemon or cross-process sharing. It is
   cleared on process exit.
3. **Validate coherence on every read.** Each entry is keyed by database identity, bundle root,
   schema and derived-index version, tokenizer identity and committed generation. A read validates
   the current committed generation (for example with SQLite `PRAGMA data_version` or an explicit
   generation/transaction snapshot) before serving an entry. Own writes, rebuilds, watch commits,
   schema changes and configuration/policy changes invalidate affected entries immediately; external
   writers become visible on the next validation.
4. **Misses and errors go to SQLite, never to Markdown parsing.** A cache miss or invalid entry loads
   the committed SQLite snapshot. A database error is returned; the cache does not fall back to the
   in-memory parser as a query backend.
5. **Keep privacy boundaries intact.** Cache entries hold stored representations, including encrypted
   bodies or tokenized/hashed aliases. Decrypted plaintext and per-request `--allow-sensitive`
   projections are never reused across requests. Cache contents are per process and never shared
   between servers or users.
6. **Measure, do not guess.** Cold CLI latency, warm MCP latency, cache hit ratio, eviction behavior
   and peak memory are measured against the Wave 5 budgets. The cache is enabled for long-lived
   processes where it demonstrably helps; exact default budgets are fixed in the cache spec.

## Consequences

**Positive**

- Long-lived MCP and watch processes avoid repeated full graph and bundle materialization while
  retaining SQLite as the single persistence source.
- SQLite query fast paths and page cache remain the baseline; cache failures affect latency, not
  correctness.
- Cache invalidation is explicit and testable across processes, watch commits and writes.

**Negative / risks**

- Every cached read pays a cheap coherence check; a bad key or missed invalidation can serve stale
  results.
- Memory is bounded by policy rather than by OS page cache; large workspace source sets need
  per-source eviction and budgets.
- Cache bugs are subtle under concurrency and watch/external-writer interleavings; race and
  invalidation tests are mandatory.
- The existing `cache`/`--no-cache` configuration is the parse cache, not this read cache; naming
  and documentation must keep the two caches distinct.

## Alternatives Considered

| Alternative | Decision |
| --- | --- |
| No application cache; rely only on SQLite fast paths and page cache | Safe baseline; may leave long-lived MCP graph reads slower, so cache is optional and measured |
| Cross-process cache daemon | Rejected: adds a second service, invalidation protocol and failure domain |
| Persistent cache files beside SQLite | Rejected: duplicates persistence and creates another stale-state source |
| Cache raw query responses | Rejected: high invalidation surface and weak reuse compared with caching loaded read models |
| Keep the old in-memory engine as a fallback | Rejected by ADR 0021: it is a second query backend and privacy/capability divergence |
| Cache decrypted sensitive bodies | Rejected: breaks per-request authorization and privacy boundaries |

## Revisit criteria

Revisit only if measurements show the per-process cache cannot meet a published latency budget
without a different persistence or process model, or if a cross-process read cache becomes a product
requirement with an explicit coherence and security design.

## Related Documents

- [ADR 0021: SQLite as the Sole Persistence Layer](0021-sqlite-sole-persistence-layer.md)
- [In-Memory Read Cache Specification](../../specs/in-memory-read-cache.md)
- [SQLite-Authoritative Persistence](../../specs/sqlite-authoritative-persistence.md)
- [Performance and Maintainability Optimization](../../specs/optimization.md)
