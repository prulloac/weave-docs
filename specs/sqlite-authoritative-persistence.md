---
type: specification
title: "SQLite-Authoritative Persistence"
description: "Every knowledge operation uses a physical SQLite database as its only persistence and query backend; the in-memory engine is limited to a build pipeline and optional bounded read cache."
tags:
  - "specification"
  - "sqlite"
  - "persistence"
  - "storage"
  - "search"
  - "mcp"
status: draft
---

# Specification: SQLite-Authoritative Persistence

## 1. Overview

This contract makes SQLite the only persistence and query layer for Kumonosu knowledge. Every
knowledge-bearing CLI command, MCP tool and resource reads or writes a physical SQLite database.
Markdown remains the authoring source of truth for file-origin documents; SQLite is their complete
indexed read model and the sole store for inline documents.

The decision and rationale are in
[ADR 0021](../architecture/adr/0021-sqlite-sole-persistence-layer.md). The cache contract is in
[In-Memory Read Cache](in-memory-read-cache.md); removing the old CLI/config/contract surface is in
[Mandatory SQLite Interface Migration](mandatory-sqlite-interface-migration.md).

## 2. Goals and Non-Goals

### Goals

- Remove the in-memory query backend and every behavioral difference caused by starting without a
  database.
- Make every persisted derived structure complete enough to answer every read without parsing
  Markdown or falling back to in-memory scoring.
- Make privacy-bearing indexes safe under persistent fuzzy, hybrid and explain queries.
- Give missing, unindexed and incomplete databases one deterministic error and recovery model.
- Keep file-origin source semantics and existing SQLite schema behavior where possible.

### Non-Goals

- Replacing Markdown as the authoring source of truth for file-origin documents.
- Moving config, trust, workspace manifests, source snapshots or the parse cache into SQLite.
- Changing search formulas, scoring calibration, ranking defaults or output shapes other than the
  migration contract.
- Designing the cache implementation; that belongs to
  [In-Memory Read Cache](in-memory-read-cache.md).
- Supporting a second persistence backend or a permanent compatibility shim for `--no-db`.
- Changing extension protocols, MCP transport/auth, workspace reconciliation or privacy keys.

## 3. Contracts

### 3.1 Scope and database resolution

SQLite is required for every operation that reads or writes bundle knowledge:

- reads: `parse`, `graph`, `search`, `list`, `show`, `backlinks`, `path`, `relate`, `explain`,
  `audit`;
- writes and maintenance: `ingest`, `rebuild`, `sync`, `mv`, `store`, `export`, embeddings,
  extension-data import/list/get/gc, workspace source indexing and watch reconciliation;
- MCP tools and resources backed by operations, including `kumonosu_store`;
- multi-source `--source` reads and workspace operations that read knowledge.

Commands that only inspect process metadata, configuration, extension discovery/trust, codecs or a
workspace manifest do not require the knowledge database: `version`, `contract`, `help`, `config`,
`completion`, `extensions list/new/check/trust/untrust/trusted`, `codecs list`, `workspace
init/show/path`. Their file-backed state is unchanged.

Database resolution remains the [ADR 0002](../architecture/adr/0002-config-paths-and-db-location.md)
and [Configuration](configuration.md) contract:

1. explicit `--db`;
2. `KUMONOSU_DB`;
3. config `db`;
4. built-in `~/.kumonosu/index.db` for CLI knowledge commands;
5. workspace manifest `index` (default `<workspace>/.kumonosu/index.db`) for workspace commands.

MCP bundle database resolution is fixed by
[Mandatory SQLite Interface Migration](mandatory-sqlite-interface-migration.md). Workspace MCP uses
the manifest index unless `--db` overrides it.

### 3.2 Read and write semantics

| Surface | Contract |
| --- | --- |
| Read commands | Require an existing SQLite database and an indexed bundle row; load the committed snapshot from SQLite. They never parse Markdown to answer a query and never mutate the database. |
| `parse` / `audit` | Read the persisted snapshot. Live working-tree validation is done by `ingest`/`sync` (or `--dry-run` validation) before reading; type schema files remain bundle inputs as defined by [Per-Type Frontmatter Schemas](per-type-schemas.md). |
| `ingest` / `rebuild` / `sync` | Require SQLite as today. One bundle transaction writes documents, edges, FTS, search tokens, keyword data, enrichments, embeddings and artifacts; commit makes the snapshot visible. |
| `mv` | Requires an existing indexed database and bundle. Rewrites files and updates SQLite in one coordinated operation; if the SQLite update fails, files are restored and `MOVE_FAILED` is returned. Inline documents remain unmovable. |
| `store` | Unchanged SQLite-only inline writes; inline documents are visible to every read path and every MCP server. |
| `export` | Requires an indexed SQLite bundle as today; includes inline documents. |
| `embeddings` / extension data | Require SQLite as today. |
| `--source` reads and writes | Every source root must be indexed in the selected database. Missing rows fail `BUNDLE_NOT_INDEXED`; no source is answered from transient parsing. |
| Workspace and watch | Use the workspace index as today. Watch/reconcile commits update the persisted snapshot; readers see committed snapshots only. |
| MCP | Every tool/resource request builds an operation request with a database. There is no in-memory server branch or in-memory `sanitize` path. |
| `--dry-run` on writes | Uses the SQLite write/validation path inside a transaction that is rolled back; no bundle rows persist. If the resolved database file does not exist, the command may create a temporary SQLite file in the platform temp/cache directory, validate there and remove it on exit. It must not use the old in-memory query backend. |

### 3.3 Persisted index completeness

For every committed bundle row, the persisted snapshot must contain everything required by the
supported read modes:

- FTS rows and keyword/token indexes for every searchable document;
- `search_tokens` and fuzzy/trigram data for non-encrypted documents according to the privacy
  contract;
- graph edges, dangling flags, relation defaults, artifacts and extension bindings;
- durable embeddings and `vec0` rows when embedding spaces are registered;
- tokenizer identity and search keyword columns when a tokenizer is used;
- privacy policy, spans, aliases and redacted flags matching stored bodies.

The implementation adds a derived-index version marker through a schema migration. Schema v14 adds
`bundles.derived_index_version INTEGER NOT NULL DEFAULT 0`; the current writer sets the current
derived-index version. Reads require the marker to match the binary's supported derived version. A
database created by an older migration or an incomplete/corrupt derived index is not served from a
fallback: the read fails with `INVALID_REQUEST` (exit `2`) whose message names the bundle, reports
an incomplete derived index and includes a `kumonosu rebuild <path>` hint. Schema v15 adds
`bundles.generation INTEGER NOT NULL DEFAULT 1` for read-cache coherence; it does not change this
error contract.

`ErrSearchIndexUnavailable` is no longer a query fallback signal. Empty or missing search structures
must be detected by the completeness check and handled by the explicit error/rebuild contract.
`BUNDLE_NOT_INDEXED` remains the missing-bundle-row error; missing databases remain
`INVALID_REQUEST` (exit `2`).

### 3.4 Privacy and search invariants

Persistent search is the only search path, so these invariants are mandatory:

- Encrypted documents are excluded from every search mode, explain, FTS, token postings and
  embeddings.
- Tokenized and hashed bodies remain irreversible aliases; BM25/hybrid query alias expansion uses
  recorded `(key_id, policy)` values; keyword mode continues to search frontmatter keywords only.
- Inline-only and mixed privacy directives are handled correctly by persisted token population:
  protected spans must not be inserted as raw plaintext tokens, and the document ID set used by
  fuzzy/hybrid queries must align with the token postings and `privacy_policy` filter.
- Persistent fuzzy, hybrid and explain results must not leak protected tokens or false-match due to
  privacy filtering. A privacy-bearing bundle must never depend on a fallback in-memory scan for
  correctness.
- Missing search keys silently skip alias expansion as today; `audit --verify-keys` remains the
  explicit key report.
- Tokenizer identity is persisted; mismatch continues to fail `TOKENIZER_CHANGED` with a rebuild
  hint. There is no `--no-db` built-in fallback.

### 3.5 Errors and recovery

| Condition | Code | Exit | Behavior |
| --- | --- | --- | --- |
| Database file missing on a knowledge read/write | `INVALID_REQUEST` | `2` | Message names database path and suggests `kumonosu ingest <path>` or `--db`; no file is created by a read |
| Bundle has no persisted row | `BUNDLE_NOT_INDEXED` | `1` | Hint `kumonosu ingest <path>`; no transient parse fallback |
| Indexed bundle has missing/outdated derived index | `INVALID_REQUEST` | `2` | Message names the bundle and includes `kumonosu rebuild <path>`; no in-memory fallback |
| Tokenizer identity mismatch | `TOKENIZER_CHANGED` | `1` | Hint `kumonosu rebuild <path> --tokenizer <name>` |
| Database schema newer than binary | `INVALID_REQUEST` | `2` | Refuse to open as today |
| Older schema with rebuild-required derived index | `INVALID_REQUEST` after migration | `2` | Migration may add columns/indexes; reads require rebuild before serving |
| Source missing from multi-source/workspace read | `BUNDLE_NOT_INDEXED` | `1` | Name the missing source/path; abort partial read as today |
| Missing `--db`/configured DB for MCP | `INVALID_REQUEST` | `2` | Startup error before serving (details in migration spec) |
| Write transaction failure | existing storage/extension codes | existing | Roll back; previous committed snapshot remains |

Read commands never auto-ingest, auto-repair or write during a read. Recovery is explicit through
`ingest`, `sync` or `rebuild`.

### 3.6 Concurrency and snapshots

SQLite remains the concurrency boundary: WAL, one connection per store handle, immediate write
transactions, the workspace writer lock and busy timeouts stay in place. Each request observes one
committed snapshot. A cache may avoid repeated materialization but must not weaken snapshot
isolation or hide external commits (see [In-Memory Read Cache](in-memory-read-cache.md)).

## Ownership

Product paths below are relative to the `kumonosu` repository. Documentation changes in `kumonosu-docs`
are controller-owned and serialized.

| Slice | Paths | Symbols | Notes |
| --- | --- | --- | --- |
| `sqlite-index` | `storage/sqlite/**` | `Store`, schema migrations, token/FTS population, `derived_index_version`, privacy filters | — |
| `operations-read` | `engine/operations/**`, `engine/engine.go`, `engine/search/**` | `Executor`, read/search/explain/audit/move paths, incomplete-index rebuild mapping | — |
| `mcp-persistence` | `mcp/**` | `Server`, `Call`, resource dispatch | `serialized: depends on the operations DB contract; do not dispatch with operations-read`; remove in-memory dispatch/sanitize branch |

Contract/CLI removal and test-harness migration are owned by
[Mandatory SQLite Interface Migration](mandatory-sqlite-interface-migration.md). Cache changes are
owned by [In-Memory Read Cache](in-memory-read-cache.md) and serialize after this read path lands.

## Design

### 5.1 Index completeness and migration

1. Add the derived-index version marker and writer population in the same transaction as document
   and index writes; migration v14 initializes existing rows to `0`. Schema v15 adds the committed
   bundle generation used by the read cache (see [In-Memory Read Cache](in-memory-read-cache.md)).
2. A read checks the marker before using fast paths or loading the bundle. A mismatch returns
   `INVALID_REQUEST` with a `kumonosu rebuild` hint without touching source Markdown.
3. `ingest`, `rebuild`, `sync`, `store` and workspace reconcile set the current version on every
   committed bundle. Partial failure rolls back both rows and marker. Committed bundle writes also
   advance the v15 generation.
4. Existing schema migrations remain automatic where safe; v13-to-v14/v15 databases require
   `kumonosu rebuild` before serving because their derived rows are not guaranteed complete.

### 5.2 Privacy token population

`search_tokens` population must use the same privacy-transformed concept data and document ID
predicate as the fuzzy query path. Inline-only/mixed spans are resolved before tokenization; tokens
from protected spans are never stored as plaintext; fuzzy ID filtering excludes non-searchable
documents consistently. Regression tests cover frontmatter `encrypt`/`tokenize`/`hash`, inline-only
`tokenize`/`encrypt`/`hash`, mixed prose, missing keys and explain parity.

### 5.3 Unified read path

- `operations` resolves the database once per request and opens an existing store; missing DB,
  unindexed bundle and incomplete index produce the table in §3.5.
- Persistent search paths remain primary for keyword, fuzzy, hybrid, BM25, semantic and explain.
  No branch catches `ErrSearchIndexUnavailable` and reruns against `engine.Open`.
- Graph/navigation/audit/relate/explain load the stored bundle and build the existing read model;
  memory is a read model/cache only.
- MCP calls always carry the configured DB and no longer rely on `s.db == ""` to select an
  in-memory operation.

### 5.4 File-origin and inline semantics

File-origin documents still come from `ingest`/`sync`/`rebuild`; reads never parse source files.
Inline documents keep their existing lifecycle and become uniformly visible. `mv` updates files and
the persisted index together, and restores files if the index transaction fails.

### 5.5 Dry-run and validation

`ingest`, `rebuild` and `sync --dry-run` validate through the same parser, schema, privacy and
extension pipeline as a write, inside a rolled-back SQLite transaction. When no target database
exists, a temporary SQLite file is created and removed after the command; this keeps one SQLite
implementation path without requiring a persistent database for a preview. Open question O1 asks
whether to keep this temporary-file allowance or require a pre-existing database.

## Testing

- Existing persistent and in-memory parity tests become SQLite-backed model tests; CLI BDD tests use
  temporary SQLite fixtures instead of appending `--no-db`.
- Privacy matrix: frontmatter and inline-only `encrypt`/`tokenize`/`hash`/`mixed` bundles return
  identical safe results through keyword, fuzzy, hybrid, BM25 and explain; no protected plaintext
  appears in `search_tokens` or snippets; missing search keys skip expansion without warnings.
- Index completeness: a v13 database migrates to v14 with marker `0`, reads return `INDEX_INCOMPLETE`
  with rebuild hint, and `kumonosu rebuild` restores all read modes.
- Missing DB, missing bundle, corrupt/missing derived index, tokenizer mismatch, multi-source
  partial index and workspace degraded source return the specified codes and exits.
- Inline document stored without files is visible to every CLI read and MCP tool/resource.
- `mv` with a failing index transaction restores files and returns `MOVE_FAILED`; missing DB fails
  before files change.
- MCP bundle server without a configured database fails startup; every tool/resource request uses
  SQLite; no in-memory branch remains.
- `ingest`/`rebuild`/`sync --dry-run` persist no rows and leave no temporary database after exit.
- `go test -race ./...`, `go vet ./...`, `./scripts/verify.sh` and contract goldens pass.

## Acceptance Criteria

1. No production knowledge query path uses `engine.Open`/Markdown parsing as a query backend or
   falls back when persistent search data is unavailable.
2. Every knowledge read/write requires physical SQLite and returns deterministic missing/unindexed/
   incomplete errors with recovery hints.
3. Persisted indexes are complete after every write and safe for inline/mixed privacy directives;
   encrypted documents remain excluded.
4. Inline documents, blobs, BM25, semantic search, tokenizer identity and privacy behave uniformly
   across CLI, MCP, multi-source and workspace reads.
5. Schema migration/rebuild behavior is tested and documented; reads never mutate the database.
6. The full verification gate, race suite and updated goldens are green.

## Open questions

- **O1 — dry-run validation:** current implementation validates `ingest`/`rebuild`/`sync --dry-run`
  through the parser/build pipeline without creating a temporary SQLite file. Confirm whether to
  keep this behavior or require a temporary SQLite transaction/file as proposed in §3.2.
- **O2 — resolved:** implementation maps incomplete/outdated derived indexes to `INVALID_REQUEST`
  with a rebuild hint; no `INDEX_INCOMPLETE` error code was added.
- **O3 — resolved:** schema migrations v14 (derived-index marker) and v15 (bundle generation) are
  implemented; v13 databases require `kumonosu rebuild` before serving.

## Related Documents

- [ADR 0021: SQLite as the Sole Persistence Layer](../architecture/adr/0021-sqlite-sole-persistence-layer.md)
- [ADR 0022: In-Memory Read Cache](../architecture/adr/0022-in-memory-read-cache.md)
- [Storage & Sync](storage-and-sync.md)
- [Privacy Directives](privacy-directives.md)
- [MCP Server](mcp-server.md)
- [Stored Knowledge](stored-knowledge.md)
- [Mandatory SQLite Interface Migration](mandatory-sqlite-interface-migration.md)
- [In-Memory Read Cache](in-memory-read-cache.md)
- [ROADMAP](../ROADMAP.md)
