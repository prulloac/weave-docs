---
type: Architecture Decision Record
title: "ADR 0021: SQLite as the Sole Persistence Layer"
description: "Every knowledge operation uses a physical SQLite database; the in-memory engine is limited to a bounded read cache and write-build pipeline, and the no-database operating mode is retired."
tags:
  - "architecture"
  - "sqlite"
  - "storage"
  - "persistence"
  - "cli"
  - "mcp"
status: accepted
---

# ADR 0021: SQLite as the Sole Persistence Layer

## Context

Kumonosu currently has two operating models for knowledge:

- a persistent SQLite store at `~/.kumonosu/index.db`, `--db`, `KUMONOSU_DB`, config `db` or a workspace
  manifest index; and
- an in-memory mode selected by `--no-db`, `KUMONOSU_NO_DB`, config `no_db`, or an MCP server started
  without `--db`.

The in-memory path is not merely a cache. It exposes different capabilities: BM25 and semantic
search are unavailable, blobs and inline documents are invisible, privacy transforms are not
materialized, tokenizers fall back to the built-in implementation, and persistent search can fall
back to in-memory scoring when `search_tokens` is missing. That divergence makes behavior depend on
how a process was started, complicates privacy guarantees, hides incomplete indexes and forces every
feature to be tested and documented twice.

The owner's direction is that SQLite should always be the physical persistence layer and memory
should be a cache for hot access. The same decision removes the alternative query backend and makes
the persisted index the complete read model.

## Decision

1. **SQLite is the only knowledge persistence and query backend.** Every knowledge-bearing command
   and MCP tool/resource reads from and writes to a physical SQLite database. Markdown files remain
   the authoring source of truth for file-origin documents; SQLite is their persisted index and the
   sole source of truth for inline documents.
2. **Retire the no-database operating mode.** `--no-db`, `KUMONOSU_NO_DB`, config `no_db` and the
   operation-layer `NoDB` request field are removed through the breaking interface migration in the
   companion specification. MCP servers must be backed by SQLite; there is no in-memory MCP mode.
   `--no-db` is not silently reinterpreted.
3. **Persist every derived structure needed to answer reads.** FTS rows, search tokens, keyword
   indexes, graph edges, artifacts, embeddings and privacy-bearing representations are written in
   the same transaction as documents. Persistent search never falls back to parsing Markdown or to
   in-memory scoring. Missing or outdated derived data produces an actionable error and rebuild
   hint, or a migration that requires rebuild; reads do not mutate the database.
4. **In-memory structures are a cache and a build pipeline only.** Parsed bundles, graphs and search
   structures may exist in process memory during a write or as a bounded read-through cache loaded
   from SQLite, but they are never an alternate persistence layer or a fallback query backend.
   Cache policy is recorded in [ADR 0022](0022-in-memory-read-cache.md).
5. **Privacy and index correctness are prerequisites.** Before fallback removal, inline-only and
   mixed privacy directives must populate and filter persisted search structures safely; encrypted
   documents stay excluded, tokenized and hashed content stays irreversible, and persistent
   fuzzy/hybrid/explain results must not leak or misalign protected content.
6. **Breaking interface change with an explicit migration.** Removing the no-database surface is a
   breaking pre-1.0 change with release notes, updated CLI/help/completion, config rejection and a
   documented CI/operator migration. The migration contract is in
   [Mandatory SQLite Interface Migration](../../specs/mandatory-sqlite-interface-migration.md).

## Consequences

**Positive**

- One storage model, one search path and one privacy model across CLI, MCP, workspaces and
  extensions.
- Inline documents, blobs, BM25, semantic search, tokenizer identity and privacy behavior are
  available uniformly whenever the database is present.
- Incomplete indexes fail visibly instead of silently changing latency, ranking or privacy behavior.
- The in-memory MCP disclosure of raw inline/mixed bodies disappears with the in-memory server mode.
- SQLite's WAL, page cache and query planner provide the baseline hot path; an optional cache can be
  added without changing persistence semantics.

**Negative / risks**

- Every knowledge read requires a SQLite database; users can no longer inspect an unindexed working
  tree with `parse`/`audit --no-db` or run an in-memory MCP server.
- Existing scripts, CI jobs, MCP configurations, completion scripts and tests using `--no-db` or
  `no_db` break and need migration.
- Privacy correctness in persisted `search_tokens` becomes a release blocker rather than a
  fallback-covered caveat.
- Database lifecycle, permissions, backups, disk footprint and read-only deployment become more
  important; inline knowledge has no file copy unless exported.
- Removing a contract field/flag is a compatibility break that needs release-note handling and may
  require contract v2 if 1.0 has already shipped.

## Alternatives Considered

| Alternative | Decision |
| --- | --- |
| Keep `--no-db` as an in-memory fallback | Rejected: preserves divergent search, privacy and capability behavior |
| Make SQLite optional and keep in-memory as the default for some commands | Rejected: the owner requires SQLite persistence everywhere |
| Use SQLite `:memory:` for no-database commands | Rejected: it is not a physical persistence layer and would still create a separate operating mode |
| Keep persistent fallback to in-memory scoring when indexes are incomplete | Rejected: masks index defects and can change ranking and privacy behavior |
| Require SQLite only for writes and MCP, leaving read commands dual-mode | Rejected: read behavior and privacy would still diverge |
| Add a temporary SQLite file for unindexed validation workflows | Conditional option recorded in the persistence spec; it uses the same SQLite path, not an in-memory backend |

## Revisit criteria

Reopen this decision only if a measured platform constraint makes physical SQLite persistence
unusable for a supported deployment (for example an environment that cannot provide any writable or
read-only SQLite-capable filesystem) and an explicit product decision accepts a second persistence
backend. Performance alone is addressed through SQLite fast paths and the cache decision, not by
reintroducing a query backend.

## Related Documents

- [ADR 0022: In-Memory Read Cache](0022-in-memory-read-cache.md)
- [SQLite-Authoritative Persistence](../../specs/sqlite-authoritative-persistence.md)
- [In-Memory Read Cache](../../specs/in-memory-read-cache.md)
- [Mandatory SQLite Interface Migration](../../specs/mandatory-sqlite-interface-migration.md)
- [ADR 0002: Configuration Paths, Database Location and Machine Output](0002-config-paths-and-db-location.md)
- [ROADMAP](../../ROADMAP.md)
