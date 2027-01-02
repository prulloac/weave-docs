---
type: specification
title: "Stored Knowledge Specification"
description: "Direct inline knowledge writes into the persistent index with deterministic ids, origin tracking, OKF export and a default MCP write tool with read-only opt-out."
tags:
  - "specification"
  - "storage"
  - "cli"
  - "mcp"
  - "export"
  - "knowledge"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-12-18T00:00:00Z"
status: stable
---

# Specification: Stored Knowledge

## 1. Overview

`kumonosu store` lets an AI client or operator write a Markdown knowledge document directly into the
persistent Kumonosu index when no source document exists. The caller supplies structured OKF fields and
a Markdown body; Kumonosu assigns or accepts a logical concept ID, stores the document inline in
SQLite, keeps graph, link, search and keyword indexes current, and can later export it as an
ordinary OKF bundle.

```sh
kumonosu store ~/notes \
  --type note --keyword oauth --keyword rotation \
  --title "OAuth token rotation" \
  --content "Rotate signing keys every 30 days." \
  --db ~/.kumonosu/index.db --json
```

An inline document has `origin = 'inline'`; every existing file, blob and synthetic document has
`origin = 'file'`. Inline documents live only in the database: storing one never requires or creates
a file or directory under the bundle root. This slice is CLI-first, and single-bundle MCP
servers expose the inline write tool by default; `--read-only` disables it and workspace or
multi-source servers remain read-only.

## 2. Goals and Non-Goals

### Goals

- Store validated Markdown knowledge from structured fields without a caller-supplied source path or
  physical bundle file.
- Give every inline document a deterministic, safe concept ID and path, with explicit upsert by ID.
- Never overwrite source-backed content on an ID collision.
- Persist inline documents in SQLite across `sync`, `ingest` and `rebuild`, including when no physical
  bundle directory exists.
- Update graph, link resolution, full-text search and keyword indexes in the same transaction.
- Export inline documents in the existing raw and encrypted OKF bundle formats.
- Expose writes through `kumonosu_store` by default on single-bundle SQLite MCP servers, with `--read-only` as the explicit opt-out.

### Non-Goals

First slice:

- Delete, move or rename of inline documents; `kumonosu mv` refuses inline documents.
- Workspace, git or multi-source store targets; `kumonosu store` rejects `--workspace` and `--source`,
  and MCP workspace/multi-source servers remain read-only.
- Arbitrary binary inline blobs; inline documents are always `content_kind = 'document'` and
  `media_type = 'text/markdown'`.
- Rewriting, creating or deleting files in the source bundle root; only `kumonosu export` writes
  materialized files, into its separate `--out` target.
- Running extensions, enrichers, embedders, tokenizers, project analyzers or per-type frontmatter
  schemas from `.kumonosu/types` during `store`. Store validates the base OKF profile only.
- Encryption or tokenization at rest for inline bodies; they are stored plaintext in SQLite and only
  encrypted when exported with `kumonosu export --format encrypted`.
- New MCP resources or changes to existing read tools, resources or default security.

Future extension points: explicit delete, workspace and multi-source write routing, binary inline
assets, inline document move, per-type schema validation and extension enrichment, and
materializing inline documents into a bundle root as a separate explicit operation.

## 3. Contracts

### 3.1 CLI surface

```sh
kumonosu store <bundle-root> \
  --type <type> --keyword <keyword> [--keyword <keyword> ...] \
  --content <markdown> \
  [--id <id>] [--title <title>] [--description <text>] \
  [--tag <tag> ...] [--status draft|stable|deprecated] \
  [--frontmatter <json>] [--db <file>] [--json]
```

- `<bundle-root>` is required and is normalized like `kumonosu ingest` (expanded and cleaned absolute
  path). The directory does not need to exist. If the path exists and is not a directory, the
  command fails with `INVALID_ROOT`, exit `2`.
- `--type` is required exactly once and must be a non-empty string. Repeating `--type` is
  `INVALID_REQUEST`, exit `2`.
- `--keyword` is required at least once, repeatable; the values form the `keywords` array in CLI
  order. Every value must be a non-empty string.
- `--content` is required exactly once and is stored verbatim as the Markdown body. An empty string
  is a valid body.
- `--id`, `--title`, `--description`, `--status` and `--frontmatter` accept at most one occurrence
  each; repeating one is `INVALID_REQUEST`, exit `2`.
- `--tag` is repeatable and optional; values form the `tags` array in CLI order.
- `--frontmatter` is a JSON object string for extra frontmatter fields, following §3.4.
- `--db` selects the persistent database, defaulting to `~/.kumonosu/index.db` under the existing
  database and config resolution rules. Store requires persistent SQLite storage: `--no-db` is
  `INVALID_REQUEST`, exit `2`. `--workspace` and `--source` are `INVALID_REQUEST`, exit `2`.
- `--json` emits one standard `kumonosu.contract/v1` / `kumonosu.cli/v1` envelope whose `result` is a
  `StoreResult`. Human output prints exactly `stored <id> (created)` or `stored <id> (updated)`.
- Success exits `0`; errors use the codes and exits in §6.

### 3.2 Input fields

| Field | CLI flag | MCP input | Required | Rule |
| --- | --- | --- | --- | --- |
| `content` | `--content` | `content` | yes | Valid UTF-8 Markdown body, at most 1 MiB, stored verbatim |
| `type` | `--type` | `type` | yes | Non-empty string, stored as frontmatter `type` and `doc_type` |
| `keywords` | `--keyword` (repeatable) | `keywords` | yes | Non-empty array of non-empty strings, at least one item |
| `id` | `--id` | `id` | no | Safe bundle-relative concept ID per §3.3; generated when omitted |
| `title` | `--title` | `title` | no | String, stored as frontmatter `title` when provided |
| `description` | `--description` | `description` | no | String, stored as frontmatter `description` when provided |
| `tags` | `--tag` (repeatable) | `tags` | no | Array of non-empty strings; an empty array is valid |
| `status` | `--status` | `status` | no | `draft`, `stable` or `deprecated` |
| `frontmatter` | `--frontmatter <json>` | `frontmatter` | no | JSON object of extra fields, at most 64 KiB serialized |
| bundle root | `<bundle-root>` | server `--bundle` | yes | Fixed logical bundle root; never a per-call MCP input |
| database | `--db <file>` | server `--db` | yes | Persistent SQLite database; never a per-call MCP input |

### 3.3 Document identity

- The concept ID is `id`; the logical bundle-relative path is `<id>.md`.
- When `id` is supplied, it must be:
  - 1 to 255 bytes of valid UTF-8;
  - slash-separated POSIX segments with no leading or trailing `/`, no empty segment and no `.` or
    `..` segment;
  - each segment matching `[A-Za-z0-9][A-Za-z0-9._-]*`;
  - free of backslash and control characters;
  - not ending in `.md` (case-insensitive);
  - not the root ID `index` (which would map to the reserved root `index.md`);
  - not starting with a reserved first segment: `.kumonosu`, `.git`, `node_modules`, `_code`,
    `_extensions` or `_repo`.
- Invalid IDs are `INVALID_REQUEST`, exit `2`.
- When `id` is omitted, Kumonosu generates `knowledge-<slug>-<hash12>` deterministically:
  - **Slug source:** the supplied `title` when it is non-empty after trimming; otherwise `type`.
    Lowercase ASCII `A-Z` to `a-z`, replace every run of characters outside `[a-z0-9]` with one
    `-`, trim leading and trailing `-`, truncate to 48 characters, and trim trailing `-` again.
    If the result is empty, use `note`.
  - **Hash:** encode each field as its decimal UTF-8 byte length, a `:`, then its bytes. The hash is
    the lowercase hex SHA-256 of the UTF-8 bytes of
    `"kumonosu-store-v1\n" + enc(type) + enc(title) + enc(content)`, where `title` is the supplied
    `title` or the empty string when omitted. `hash12` is the first 12 hex characters.
  - The hash uses only `type`, `title` and `content`. Two submissions that differ only in keywords,
    tags, status or extra frontmatter produce the same generated ID and the second updates the
    first, in place.
  - Repeating the same `type`, `title` and `content` produces the same ID without using the clock,
    randomness or locale.
  - Omitting `id` on a later call with changed `content` generates a new document. Updating an
    existing inline document requires passing its `id`.
- Reusing an `id` that already exists with `origin = 'inline'` updates that document in place:
  `created = false`, `updated = true`.
- Reusing an `id` that exists with `origin = 'file'` (a file document, blob or synthetic document)
  fails with `DOCUMENT_ID_CONFLICT`, exit `1`, and makes no change.
- When the bundle root directory exists and `<bundle-root>/<id>.md` already exists on disk
  (including as a symlink), the store also fails with `DOCUMENT_ID_CONFLICT`, exit `1`, and makes no
  change. Inline documents never shadow existing source files.
- A generated ID that collides with a file-backed document or physical file follows the same
  conflict rule; the caller must choose an explicit unused ID.

### 3.4 Frontmatter and body rules

- Store validates the base OKF profile: `type` is a non-empty string, and `keywords` is a non-empty
  array where every item is a non-empty string.
- Optional `title`, `description`, `tags` and `status` form the matching frontmatter fields when
  provided. `status` accepts only `draft`, `stable` and `deprecated`.
- `frontmatter` must be a JSON object; scalar, array values and nested objects are preserved.
  Serialized frontmatter additional to the structured fields is limited to 64 KiB.
- Reserved keys in `frontmatter` are rejected with `INVALID_REQUEST`, exit `2`, even when the value
  matches the dedicated field: `type`, `keywords`, `title`, `description`, `tags`, `status`, `id`,
  `path`, `file_path`, `origin` and `privacy`.
- The stored frontmatter is the union of the structured fields and accepted extra keys. Field values
  in the dedicated flags and in `frontmatter` are stored verbatim; callers do not pass YAML
  delimiters.
- `content` is body-only. It is never parsed as frontmatter even when it begins with `---`. Body
  bytes are stored unchanged in `body_raw`; Markdown links are extracted from the body with the
  existing parser link scanner relative to `<id>.md`, and `related` entries are resolved from
  frontmatter using the existing graph rules.
- Store validates the base OKF profile only in this slice. Per-type schema files under
  `.kumonosu/types` are not loaded or evaluated.

### 3.5 Operation and result contract

- New operation `store` (`OpStore = "store"`) on the transport-neutral operations layer. Its request
  carries the §3.2 fields plus the resolved bundle `path` and `db`.
- New result type:

```go
type StoreResult struct {
    Bundle      string `json:"bundle"`
    DB          string `json:"db"`
    ID          string `json:"id"`
    Path        string `json:"path"`         // <id>.md
    Origin      string `json:"origin"`       // inline
    Created     bool   `json:"created"`
    Updated     bool   `json:"updated"`
    ContentHash string `json:"content_hash"` // lowercase hex SHA-256 of content bytes
}
```

- Exactly one of `created` and `updated` is `true`. `content_hash` is the lowercase hex SHA-256 of
  the UTF-8 `content` bytes.

```json
{
  "bundle": "/home/user/notes",
  "db": "/home/user/.kumonosu/index.db",
  "id": "knowledge-oauth-token-rotation-ca25c2e0d6a0",
  "path": "knowledge-oauth-token-rotation-ca25c2e0d6a0.md",
  "origin": "inline",
  "created": true,
  "updated": false,
  "content_hash": "6868c7c63d4a8ed35efa4d07a5d66a22b28cb2748098ae90cff60eba16b2271e"
}
```

- Contract additions are additive inside v1:
  - `OpStore = "store"` and the store request fields;
  - `StoreResult`;
  - optional `origin` field on `OkfConcept`, `ShowResult` and `ListResult`, emitted as `"inline"`
    for inline documents and omitted for file-backed documents so existing goldens stay unchanged;
  - new error code `DOCUMENT_ID_CONFLICT`;
  - `documents.origin` in SQLite schema version 12;
  - `--read-only` and deprecated `--allow-write` for `kumonosu mcp`, and the `kumonosu_store` MCP tool.

### 3.6 MCP surface

```sh
kumonosu mcp --bundle <path> --db <file> [--read-only] [--stdio | --listen <addr>] [--token <t>]
```

- Bundle MCP startup requires persistent SQLite (`--db`, configured `db` or `KUMONOSU_DB`), as
  specified by [Mandatory SQLite Interface Migration](mandatory-sqlite-interface-migration.md).
  `--workspace` and `--source` multi-source servers remain read-only. The bundle does not need to be
  indexed at startup; the first `kumonosu_store` call may create its metadata row.
- Single-bundle servers expose `kumonosu_store` in `tools/list` by default. `--read-only` removes it
  from `tools/list`; calling `tools/call` with `kumonosu_store` then returns the standard unknown-tool
  error (`INVALID_REQUEST`, `isError: true`), exactly like any other unknown tool. Workspace and
  multi-source servers also omit the tool.
- `--allow-write` is accepted as a deprecated compatibility no-op during the transition; it does not
  change default behavior. `--read-only` wins if both flags are supplied.
- `--read-only` and `--allow-write` are independent of `--allow-sensitive`; none implies another.
- Write-enabled `tools/list` includes `kumonosu_store` with an object schema for `content`, `type`,
  `keywords`, `id`, `title`, `description`, `tags`, `status` and `frontmatter` matching §3.2.
  Required properties are `content`, `type` and `keywords`; `keywords` has `minItems: 1`; `status`
  is an enum of `draft`, `stable`, `deprecated`; unknown properties are rejected.
- `kumonosu_store` never accepts `source`, `path` or `db` arguments. Passing one is `INVALID_REQUEST`.
- A successful call returns the same `StoreResult` payload as the CLI envelope's `result`, and
  failures use the same stable error codes in the standard MCP error shape.
- Concurrent `kumonosu_store` calls are serialized by the SQLite transaction; different IDs both commit
  and the last committed write for the same inline ID wins, with no partial state visible.

### 3.7 Storage schema (origin added in version 12)

Schema version 12 is additive:

```sql
ALTER TABLE documents ADD COLUMN origin TEXT NOT NULL DEFAULT 'file';
```

- `origin` is `file` for existing rows after migration and for every document written by ingest,
  sync, rebuild, blobs or synthetic analysis; it is `inline` only for rows written by `store`.
- Existing rows, including `content_kind` values `document`, `blob` and `symbol`, backfill to
  `origin = 'file'`.
- Inline rows always have `content_kind = 'document'`, `media_type = 'text/markdown'`,
  `content_metadata = '{"v":1}'`, `privacy_policy = 'none'`, `body_raw = content`,
  `body_compressed = NULL`, `body_codec = NULL`, `size = stored_size`, `file_path = '<id>.md'`,
  `doc_type = type`, and `updated_at` set at commit.
- Schema creation and migration follow [Storage & Sync](storage-and-sync.md): older databases migrate
  to the current `PRAGMA user_version = 15` (origin was added in v12; v13 drops
  `search_vocabulary`, adds partial indexes and delta-varint postings; v14 adds the derived-index
  marker and v15 adds bundle generation for read-cache coherence); a database with a newer version
  is refused with  `INVALID_REQUEST`, exit `2`. `kumonosu store` creates the database and `~/.kumonosu` (mode `0700`) when
  missing.
- On first store for a bundle absent from `bundles`, Kumonosu creates the bundle metadata row with mode
  `strict`, empty root index `[]`, empty asset filter, empty tokenizer identity, and validation for
  the inline concept. It does not create the bundle root directory.
- On later stores the existing bundle row keeps its stored mode, asset filter, tokenizer identity
  and root index entries; its validation is updated for the stored concepts.
- One `store` runs in one SQLite transaction: bundle row, document row, outgoing edges, incoming
  dangling-edge reconciliation, `fts_documents`, `fts_trigrams`, `search_tokens`, tokenizer keyword
  fields, validation metadata and removal of stale `enrichments` and `document_embeddings` rows for
  an updated ID commit together or roll back together.
- Store never saves the document to disk and never modifies files in the bundle root.

### 3.8 Export contract

- `kumonosu export <bundle-root> --out <dir> --format raw|encrypted` includes inline documents in the
  source bundle loaded from SQLite. It does not require the bundle root directory to exist.
- Raw export materializes each inline document at `<out>/<id>.md` with its merged frontmatter,
  `keywords`, link targets untouched, and the exact stored `content` body. `kumonosu-export.json` keeps
  its existing shape and `documents` counts inline documents with all other written documents.
- Re-ingesting a raw export reproduces the inline concepts as ordinary file-backed documents with
  the same IDs, types, keywords, metadata, bodies, links and graph edges.
- Encrypted export seals every inline body with the existing AES-256-GCM rules, writes the `privacy`
  directive with `encoded: true`, leaves frontmatter plaintext, and supports later `show --decrypt`
  with the export key. Inline documents are never modified by export.
- Export never writes inline documents into the source bundle root and never deletes unrelated
  files.

## 4. Behavior

### 4.1 Store flow

1. Validate CLI/MCP fields, flag combinations, ID grammar and frontmatter rules; compute the
   generated ID when `id` is omitted.
2. Open, create or migrate the database to schema 12 and begin one transaction.
3. Look up `(bundle_root, id)` and `(bundle_root, file_path)`. Refuse `DOCUMENT_ID_CONFLICT` when
   the row or an existing path `<bundle-root>/<file_path>` is source-backed. Otherwise mark the row
   `created` or `updated`.
4. Ensure the bundle metadata row exists and merge the concept into its validation metadata.
5. Build the stored frontmatter, extract links from `content` and `related` entries, and upsert the
   document row with `origin = 'inline'`.
6. Replace the document's outgoing edges; reconcile existing incoming edges that target the ID from
   dangling to resolved; refresh full-text, trigram, token and keyword indexes.
7. Commit the transaction and return `StoreResult`.

Any validation or storage failure rolls back the whole transaction; no document, edge, search row
or validation change from that attempt remains visible. The source bundle root is never written.

### 4.2 Reads, links and graph

- Persistent CLI reads (`parse`, `graph`, `search`, `list`, `show`, `backlinks`, `path`, `audit`,
  `relate`, `explain`) load inline documents from SQLite and return them like any other Markdown
  document. They work after no physical files exist and when the bundle root directory is missing.
- `parse`, `show` and `list` include `origin: "inline"` for inline documents; file-backed documents
  keep their existing output without the field.
- Keyword, fuzzy, hybrid and BM25 search find inline documents by title, description, keywords and
  body under existing ranking rules.
- Links from file-backed or inline documents to an inline ID resolve after the store; links from an
  inline document resolve against both file-backed and inline concepts. A conflict never changes
  resolution of an existing file-backed document.
- `show` returns body, frontmatter, keywords and links like a parsed document; `list` filters by
  type, tags and status work unchanged.
- Inline documents are not added to the root index.md entries. When a bundle has a non-empty root
  index, `audit` may report the existing `UNINDEXED_CONCEPT` warning for inline documents; inline
  documents never report missing frontmatter, type or keywords.
- Reads always use SQLite; every MCP server requires a database. Inline documents are therefore
  visible to all successful reads and resources on the same database.
- `kumonosu mv` targets a file-backed path. Moving an inline document fails with `INVALID_REQUEST`,
  exit `2`, and changes neither files nor the database.

### 4.3 Sync, ingest and rebuild

- `sync`, `ingest`, `rebuild` and watch-driven sync reconcile only `origin = 'file'` documents.
  Inline documents are never modified, removed, rewritten or reinserted by file synchronization.
- Inline documents survive `sync`, `ingest` and `rebuild` with their ID, frontmatter, body, links,
  `updated_at` and origin unchanged. Combined graph edges, link resolution, search and keyword
  indexes are rebuilt over file-backed and inline documents together.
- Sync counts cover file-backed additions, updates, removals and skips; inline documents are not
  counted in `added`, `updated`, `removed` or `skipped`. `documents` reports total documents stored
  in the bundle after the operation, including inline documents.
- If a scanned file path matches an existing inline document's `<id>.md` path, `sync`, `ingest` or
  `rebuild` fails with `DOCUMENT_ID_CONFLICT`, exit `1`, and rolls back; neither the inline
  document nor the source file is overwritten.
- When the database has a bundle row with at least one inline document and the bundle root
  directory does not exist, `sync`, `ingest` and `rebuild` treat the filesystem as an empty source
  tree: they remove or replace file-backed documents as usual and succeed while preserving inline
  documents. If the bundle has no inline documents or is not stored, existing `INVALID_ROOT` and
  `BUNDLE_NOT_INDEXED` behavior is unchanged. A `<bundle-root>` that exists as a non-directory is
  still `INVALID_ROOT`, exit `2`.
- Removing source files or the bundle directory never removes inline documents. Inline documents
  persist until a future explicit delete operation or database removal.

### 4.4 Export flow

1. `kumonosu export` loads the bundle from SQLite, including inline documents.
2. Raw export decrypts any encrypted file-backed bodies as today and writes inline documents as
   plaintext OKF Markdown at `<id>.md`.
3. Encrypted export seals inline bodies with the export key and writes the `privacy` directive.
4. The completion marker is written last and the export report counts inline documents in
   `documents`.

## 5. Data Flow

```text
CLI `kumonosu store` / MCP `kumonosu_store` (default on single --bundle + --db; --read-only opt-out)
  -> operations store: field, ID, OKF profile and frontmatter validation
  -> SQLite transaction (schema v15)
       bundles row ensure (no directory creation)
       documents row upsert with origin = 'inline'
       edges replace + dangling reconciliation
       FTS / trigrams / search_tokens / keyword indexes
       validation metadata
  -> StoreResult (CLI envelope result or MCP structuredContent)
       ├── persistent reads: parse, list, show, search, graph, backlinks, relate, explain, audit
       └── kumonosu export --format raw|encrypted -> <out>/<id>.md
```

## 6. Validation and Errors

| Condition | Code | Behavior |
| --- | --- | --- |
| Missing/empty `type` or `keywords`; invalid field types, status, tag, ID, flags or frontmatter JSON | `INVALID_REQUEST` | Exit `2`; no write |
| Reserved frontmatter key or non-object `frontmatter` | `INVALID_REQUEST` | Exit `2`; no write |
| Content over 1 MiB or extra frontmatter over 64 KiB | `INVALID_REQUEST` | Exit `2`; no write |
| `--no-db`, `--workspace` or `--source` on `kumonosu store` | `INVALID_REQUEST` | Exit `2`; no write |
| Explicit or generated ID collides with a file-backed document or an existing `<root>/<id>.md` file | `DOCUMENT_ID_CONFLICT` | Exit `1`; no write, source content untouched |
| Source file collides with an inline ID during sync, ingest or rebuild | `DOCUMENT_ID_CONFLICT` | Exit `1`; transaction rolled back |
| `<bundle-root>` exists and is not a directory | `INVALID_ROOT` | Exit `2`; no write |
| Database schema newer than 15 | `INVALID_REQUEST` | Exit `2`; no write |
| Database, bundle file or target permission failure | `PERMISSION_DENIED` | Exit `3`; no partial write |
| SQLite, encode or index write failure | `INTERNAL` | Exit `1`; transaction rolled back |
| MCP bundle server without persistent `--db` | startup error | Exit `2`; server does not start |
| MCP `kumonosu_store` called with `--read-only` or on workspace/multi-source servers | `INVALID_REQUEST` | Unknown-tool error with `isError: true` |
| Unknown MCP input property or `source`/`path`/`db` argument | `INVALID_REQUEST` | Tool error, no write |
| `kumonosu mv` on an inline document | `INVALID_REQUEST` | Exit `2`; no change |

Conflict errors include the conflicting `id` and path, and whether the existing row is inline or
file-backed with its `content_kind`, without changing the existing document.

## 7. Testing

- Store into a non-existent bundle root succeeds, creates only database rows and reports
  `created = true`; the bundle root directory is not created.
- Generated ID rules: slug normalization, truncation and fallback, length-prefixed hash, identical
  IDs for identical type/title/content, and different IDs for changed content.
- Explicit ID validation rejects traversal, reserved segments, root `index`, `.md` suffix and
  invalid characters; explicit ID upsert reports `created = false`, `updated = true` and replaces
  the document in place.
- Missing/empty type or keywords, invalid tags/status, malformed or reserved frontmatter and
  oversized content/frontmatter fail with `INVALID_REQUEST` without writing rows.
- Collision with file-backed document, blob or synthetic document and with an existing physical
  `<root>/<id>.md` fails with `DOCUMENT_ID_CONFLICT`; the existing document is unchanged.
- Schema v11 migrates through v12 with existing rows backfilled `origin = 'file'`, then v13 drops
  `search_vocabulary` and adds the search/privacy indexes; the current schema rejects newer
  versions; fresh database creation follows 0700 directory rules.
- After store with no physical files, `parse`, `list`, `show`, `search` (keyword, fuzzy, hybrid,
  BM25), `graph`, `backlinks`, `relate` and `audit` reflect the inline document; `origin = 'inline'`
  appears on parse/show/list and is omitted for file-backed documents.
- Links between inline and file-backed documents resolve in both directions, and incoming edges to
  a new inline ID become non-dangling after store.
- A failed store leaves prior document, edges and index rows unchanged.
- Upserting inline content updates search and links and removes stale enrichment/embedding rows for
  that ID.
- `sync`, `ingest` and `rebuild` preserve inline documents and rebuild combined graph/search indexes;
  sync reports do not count inline documents as added/updated/removed/skipped; a missing bundle
  directory with inline documents is treated as an empty source tree and still preserves them.
- A physical file colliding with an inline ID fails sync/ingest/rebuild with
  `DOCUMENT_ID_CONFLICT` and rolls back.
- Raw export includes inline documents at `<id>.md`, re-ingests to equivalent concepts and links,
  and leaves the bundle root untouched; encrypted export seals inline bodies, keeps frontmatter
  plaintext, and decrypts with the saved key; export works when the source root is missing.
- `kumonosu mv` refuses inline documents with `INVALID_REQUEST` and changes nothing.
- Default bundle `tools/list` includes `kumonosu_store`, returns the same result as the CLI, maps
  conflicts to `DOCUMENT_ID_CONFLICT`, and existing read tools/resources are unchanged.
- `--read-only` omits `kumonosu_store` and `tools/call` returns unknown tool; workspace and
  multi-source servers also omit it; `--allow-write` remains accepted as a deprecated no-op.
- Bundle MCP startup rejects a missing database; a bundle that is not yet indexed can receive its
  first store.
- Contract schema/goldens, additive schema check, race suite and docs checks stay green.

## 8. Acceptance Criteria

1. `kumonosu store` stores a validated Markdown document from structured fields without a source file
   or bundle directory and returns its `id` plus created/updated state.
2. Generated IDs are deterministic under the exact slug and hash rules; explicit IDs upsert inline
   documents in place; source-backed collisions fail with `DOCUMENT_ID_CONFLICT` and never overwrite
   source content.
3. Schema v12+ distinguishes `origin = 'inline'` from `'file'`, and inline documents survive `sync`,
   `ingest` and `rebuild`, including when the physical bundle directory does not exist.
4. Persistent CLI and MCP reads, search, links and graph include inline documents with updated
   indexes, and a failed store rolls back completely.
5. Raw export materializes inline documents at their logical `<id>.md` paths as re-ingestable OKF;
   encrypted export seals their bodies; store and export never write the source bundle root.
6. `kumonosu_store` is exposed by default on single-bundle SQLite servers, removed by `--read-only`,
   and unavailable on workspace/multi-source servers; writes stay inline SQLite only and existing
   read tools, resources and security are unchanged.
7. The full verification gate stays green.

## Related Documents

- [OKF Bundle Parser](okf-bundle-parser.md)
- [Storage & Sync](storage-and-sync.md)
- [Bundle Export](bundle-export.md)
- [MCP Server](mcp-server.md)
- [MCP Default Write Access](mcp-default-write.md)
- [MCP Tool Surface Consolidation](mcp-tool-surface.md)
- [MCP Sensitive Access Policies](mcp-sensitive.md)
- [Multiple Bundle Sources](multi-bundle.md)
- [Workspace and Source Registry](workspace.md)
- [Generic Blob Assets](blob-assets.md)
- [Document Move with Link Rewriting](document-move.md)
- [Per-Type Frontmatter Schemas](per-type-schemas.md)
- [ROADMAP](../ROADMAP.md)
