---
type: specification
title: "Knowledge UI Integration"
description: "Extend stored inline knowledge with workspace/global scope, source attribution, per-document sensitivity masking, metadata-only updates, content redaction, soft-delete/restore, an append-only audit log and change signals for single-source-of-truth host UI integration."
tags:
  - "specification"
  - "storage"
  - "mcp"
  - "cli"
  - "knowledge"
  - "privacy"
  - "audit"
status: stable
---

# Specification: Knowledge UI Integration

## 1. Overview

This specification defines the contract that lets a host client (such as Navi's Knowledge UI) use
Kumonosu's persistent SQLite database (`index.db`) as the single source of truth for curated knowledge,
retiring duplicate client-local tables (`kumonosu_docs`, `kumonosu_chunks`, `kumonosu_docs_fts` and
`kumonosu_audit_log`).

Existing stored-knowledge writes (`kumonosu store` / `kumonosu_store`), reads (`kumonosu list`, `kumonosu show`,
`kumonosu search`) and SQLite persistence already share one index; this contract adds the curation,
lifecycle, privacy-masking, audit and change-signal capabilities required so agent tool calls and
user-facing UI views stay consistent without drift.

## 2. Goals and Non-Goals

### Goals

- Add first-class scoping (`global` | `workspace` with `workspace_root`), source attribution
  (`source_type`, `source_uri`) and normalized `tags` to stored/indexed documents.
- Add per-document `sensitive` masking on list snippets and detail reads, with explicit `reveal`
  unmasking.
- Support cursor-paginated `kumonosu_list` / CLI listing with combined metadata and full-text filters,
  returning a JSON object/record in MCP `structuredContent`.
- Support heading-aware chunk breakdowns on `kumonosu_show` / CLI detail reads.
- Support metadata-only partial updates without requiring callers to re-send `content`, `type` or
  `keywords`.
- Support atomic content redaction by exact `span`, `[start, end)` offset range or `chunk_id`,
  re-chunking and refreshing search indexes so redacted terms are no longer searchable.
- Support session-scoped and project-scoped soft-delete (Trash) and restore.
- Maintain an append-only, sanitized audit log of lifecycle actions and expose a query operation on
  both CLI and MCP.
- Emit a lightweight change signal (revision cursor or MCP notification) after mutations so host UIs
  can refresh without polling full document tables.
- Expose all capabilities across both the Kumonosu CLI and the MCP server, respecting `--read-only`.

### Non-Goals

- UI rendering, layout, Trash/Audit Log views or `@` mention popover presentation (owned by the
  host client).
- Client-side SSE fan-out (`kumonosu_dirty` events) to webview or companion tabs.
- Human-in-the-loop (HITL) approval prompts before mutating or revealing sensitive items.
- Ephemeral UI-only reveal timers or panel unmasking state.
- Breaking existing Markdown-bundle workflows (`ingest`, `sync`, OKF validation, graph/link
  traversal, embeddings, `--source` multi-source or `--workspace` servers).
- Replacing bundle-level privacy directives or server-wide `--allow-sensitive` decryption rules.

## 3. Contracts

### 3.1 Document Metadata Fields

Documents exposed for host Knowledge UIs support the following fields alongside existing OKF and
stored-knowledge fields:

| Field | Rule |
| --- | --- |
| `id` | Stable unique document identifier preserved across updates, redactions, soft-deletes and restores |
| `title` | Human-readable document title (required and non-empty for UI-curated documents) |
| `scope` | `"global"` or `"workspace"`; workspace-scoped documents require `workspace_root` |
| `workspace_root` | Optional normalized project/workspace path used to isolate and filter `workspace`-scoped documents |
| `source_type` | Origin category string (for example `"note"`, `"chat"`, `"file"`, `"web"`) |
| `source_uri` | Optional URI or path identifying the original source |
| `tags` | Normalized, deduplicated string array, filterable in list/search and indexed for full-text search |
| `sensitive` | Boolean (default `false`); when `true`, list summaries omit `snippet` and detail reads mask content unless `reveal` is `true` |
| `created_at` | Creation timestamp preserved across edits, redactions and restores |
| `updated_at` | Last-modified timestamp updated on create, metadata/content edit, redaction, soft-delete and restore |
| `deleted_at` | Nullable timestamp marking soft-deleted documents; `null` when active |
| `deleted_scope` | Optional `"session"` or `"project"` indicating soft-delete visibility scope |
| `deleted_session_id` | Optional session identifier required when `deleted_scope` is `"session"` |

### 3.2 List, Filter and Paginate (`kumonosu_list` / CLI)

- **Pagination:** accept a bounded `limit` and an opaque `cursor` ordered deterministically (for
  example, newest `updated_at` then `id`). Return `{ "items": [...], "next_cursor": ... }` (aligned
  with `kumonosu_list`'s `{"items": [...]}` object wrapper; see §7 Q1).
- **Filters:** support combining:
  - `scope` (`"global"` | `"workspace"`) and `workspace_root`
  - `tag` (or `tags`)
  - `source_type`
  - `sensitive` (`true` | `false`)
  - `trash` (`true` | `false`, default `false`) and optional `session_id` so session-scoped
    soft-deletes stay hidden from that session while visible in that session's Trash, and
    project-scoped soft-deletes appear in Trash across sessions
  - `q` (optional full-text query matching title, content and tags alongside metadata filters)
- **Summary payload:** each item returns `id`, `title`, `source_type`, `source_uri`, `scope`,
  `workspace_root`, `tags`, `sensitive`, `deleted_at`, `deleted_scope`, `deleted_session_id`,
  `created_at`, `updated_at`, `chunk_count`, optional relevance `score`, and a short `snippet`
  **only when `sensitive` is `false`**.
- **MCP `structuredContent` compliance:** `kumonosu_list` and all other MCP tools MUST serialize
  `structuredContent` as a JSON object/record (`Record<string, unknown>`), never a top-level JSON
  array. `kumonosu_list` wraps its array in `{"items": [...]}` (with `next_cursor` when paginated) and
  legacy `kumonosu_sources` wraps its array in `{"sources": [...]}`. The current `v0.14.0` defect is
  tracked separately as a `prulloac/kumonosu` defect report and Tier 18 backlog item.

### 3.3 Read Detail and Chunks (`kumonosu_show` / CLI)

- Return full document metadata plus heading-aware `chunks` (`id`, `doc_id`, `index`, optional
  `heading`, `content`) and full `content`.
- Accept optional `reveal` (boolean, default `false`):
  - When `sensitive` is `true` and `reveal` is `false`, return `masked: true`, `content: null` and
    `chunks: []` without leaking body text or snippets.
  - When `reveal` is `true` or `sensitive` is `false`, return `masked: false`, full `content` and
    `chunks`.
- Two distinct sensitivity gates apply:
  - Per-document `sensitive: true` is a UI-masking flag revealable with `reveal: true` on
    `kumonosu_show` (or CLI `--reveal`).
  - Bundle-level encrypted/privacy-directive bodies continue to require `--allow-sensitive` per
    [MCP Sensitive Access](mcp-sensitive.md); `reveal: true` never bypasses `--allow-sensitive`.

### 3.4 Create and Partial Metadata Update

- Record an audit entry (`read_detail` or `reveal_sensitive`).
- Create keeps `type` and `keywords` required in the core OKF contract while allowing sensible
  defaults for UI-note writes (for example `type: "note"` with derived/defaulted keywords) so
  host UIs are not blocked when bundle-specific fields are omitted.
- Single-bundle SQLite servers remain the only write target; `scope` and `workspace_root` are
  stored as metadata/filter fields without enabling full `--workspace` write routing.
- Partial metadata update accepts document `id` and any subset of `title`, `tags`, `sensitive`,
  `scope`, `workspace_root`, `source_type` and `source_uri` without requiring `content`, `type` or
  `keywords`.
- Updating `title` or `tags` refreshes the FTS index, updates `updated_at`, appends an audit entry
  and emits a change signal.

### 3.5 Content Redaction

- Redact one or more sensitive spans from an existing document in a single operation, targeting:
  - exact substring `span` (replacing occurrences), or
  - `[start, end)` character offsets, optionally scoped to a `chunk_id`,
  - with configurable `replacement` text (default `"[REDACTED]"`).
- Out-of-bounds ranges or unknown `chunk_id` targets fail cleanly with a validation or not-found
  error and leave the document unchanged.
- Applying redactions re-chunks the document, updates full-text and derived search indexes so
  redacted text is no longer searchable, updates `updated_at`, appends a `redact` audit entry and
  emits a change signal.

### 3.6 Soft-Delete (Trash) and Restore

- **Soft-delete:** set `deleted_at`, `deleted_scope` (`"session"` | `"project"`) and optional
  `deleted_session_id` (required when `deleted_scope` is `"session"`), update `updated_at`, append
  a `soft_delete` audit entry and emit a change signal.
- **Default exclusion:** soft-deleted documents are excluded from default `kumonosu_list` and
  `kumonosu_search` results (respecting `session_id` for session-scoped deletes) unless `trash: true`
  is explicitly requested.
- **Restore:** clear `deleted_at`, `deleted_scope` and `deleted_session_id`, update `updated_at`,
  append a `restore` audit entry and emit a change signal so the document returns immediately to
  active list and search results.

### 3.7 Append-Only Audit Log

- Append an audit entry for each lifecycle event: `create`, `update`, `read_detail`,
  `reveal_sensitive`, `redact`, `soft_delete` and `restore`.
- Entry fields: monotonic `id`, `action`, `doc_id`, `actor`, sanitized/redacted `detail` and
  `created_at`.
- Raw unredacted secrets and sensitive document bodies are never written to audit `detail`.
- Expose a query operation on both CLI and MCP returning recent entries in reverse chronological
  order with a bounded `limit`.

### 3.8 Change Notifications

- Emit a lightweight change signal whenever a document is created, updated, redacted, soft-deleted
  or restored (for example, an MCP notification / resource update, or a monotonic revision counter /
  `since` cursor returning changed `doc_ids` or revision state).
- Both CLI and MCP mutations advance or emit the signal so host clients can refresh Knowledge panels,
  Trash views and `@` mention popovers without polling full document tables.

### 3.9 Compatibility and Read-Only Mode

- Existing Markdown-bundle workflows (`ingest`, `sync`, OKF validation, graph/link traversal,
  embeddings, `--source` multi-source and `--workspace` servers) remain unchanged.
- Under `--read-only`, all mutating operations (`store`, `update`, `redact`, `delete`, `restore`)
  are omitted or rejected while read, list, search and audit-read queries continue to work.
- All MCP `structuredContent` responses serialize as JSON objects/records.

## 4. Schema and Operations Impact

- **SQLite schema v16 (additive migration beyond v15):**
  - Add metadata and soft-delete columns on `documents` (`scope`, `workspace_root`, `source_type`,
    `source_uri`, `tags`, `sensitive`, `created_at`, `deleted_at`, `deleted_scope`,
    `deleted_session_id`).
  - Add `document_chunks` for heading-aware chunk storage and lookup.
  - Add append-only `audit_log` with monotonic `id`, `action`, `doc_id`, `actor`, sanitized
    `detail` and `created_at`.
  - Add a monotonic `revision` counter to support cross-process `since` change queries.
  - No new ADR is required because persistence remains inside SQLite with single-bundle write
    ownership unchanged.
- **Dedicated MCP tools and matching CLI commands:**
  - `kumonosu_update` / `kumonosu update` — partial metadata update by `id`.
  - `kumonosu_redact` / `kumonosu redact` — span, `[start, end)` and `chunk_id`-targeted redaction.
  - `kumonosu_delete` / `kumonosu delete` — session- or project-scoped soft-delete (Trash).
  - `kumonosu_restore` / `kumonosu restore` — restore a soft-deleted document.
  - `kumonosu_audit_log` / `kumonosu audit-log` — reverse-chronological, bounded audit query.
  - Change signals: monotonic `revision` / `since` cursor query (works across separate CLI and MCP
    processes) **plus** optional MCP `notifications/resources/updated` for in-process MCP
    mutations.
  - All mutating tools remain disabled/rejected under `--read-only`.

## 5. Testing

- Store a document with `scope`, `workspace_root`, `source_type`, `source_uri`, `tags` and
  `sensitive` via CLI and via `kumonosu_store`, and confirm parity in `kumonosu_list` and `kumonosu_show`.
- Verify `kumonosu_list` returns a JSON object/record in `structuredContent` that passes
  `@modelcontextprotocol/client` schema validation, paginates deterministically with `cursor` and
  combines `scope`, `workspace_root`, `tag`, `source_type`, `sensitive`, `trash`, `session_id` and
  `q` filters.
- Verify `kumonosu_show` returns heading-aware `chunks` and masks `content`, `chunks` and list
  `snippet` when `sensitive: true` unless `reveal: true` is passed.
- Verify metadata-only updates succeed without re-sending `content` and keep FTS results current.
- Verify redaction by exact `span`, `[start, end)` offsets and `chunk_id` updates chunks, removes
  redacted terms from FTS/search, rejects invalid targets and appends a `redact` audit entry.
- Verify session-scoped and project-scoped soft-delete hide documents from default list/search,
  appear under `trash: true` and return to active results on `restore`.
- Verify all seven lifecycle actions append sanitized audit rows and can be queried in reverse
  chronological order with a bounded `limit`.
- Verify CLI and MCP mutations advance/emit the change signal.
- Verify `--read-only`, `--source`, `--workspace` and existing Markdown-bundle test suites pass with
  no regressions.

## 6. Acceptance Criteria

1. A document created via `mcp__kumonosu__kumonosu_store` or CLI appears in `kumonosu_list` with `scope`,
   `workspace_root`, `source_type`, `tags`, `sensitive`, `created_at` and `updated_at`, and vice
   versa for UI-created documents.
2. `kumonosu_list` returns a valid JSON object/record in `structuredContent` (passing
   `@modelcontextprotocol/client` schema validation), supports cursor pagination and filters by
   `scope`, `workspace_root`, `tag`, `source_type`, `sensitive`, `trash`, `session_id` and `q`.
3. `kumonosu_show` returns heading-aware `chunks` and masks `content`, `chunks` and list `snippet`
   when `sensitive: true` unless `reveal: true` is passed.
4. Metadata-only updates (`title`, `tags`, `sensitive`, `scope`, `workspace_root`, `source_type`,
   `source_uri`) succeed without re-sending `content` and keep search indexes synchronized.
5. Redaction (`span`, `[start, end)` and `chunk_id`-targeted) replaces content, removes redacted
   terms from FTS/search, updates chunks and records a `redact` audit entry.
6. Soft-delete (`session` and `project` scopes) hides documents from default `kumonosu_list` and
   `kumonosu_search`, surfaces them with `trash: true`, and `restore` returns them to active results.
7. All lifecycle actions (`create`, `update`, `read_detail`, `reveal_sensitive`, `redact`,
   `soft_delete`, `restore`) append sanitized entries to the queryable audit log.
8. Mutations from either CLI or MCP emit a change notification or increment a lightweight revision
   cursor observable by host clients.
9. Existing `--read-only`, `--source`, workspace and Markdown-bundle test suites pass with zero
   regressions.

## 7. Resolved Questions

- **Q1 — `kumonosu_list` object wrapper key:** use `{"items": [...], "next_cursor": "..."}` (and
  `{"sources": [...]}` for legacy `kumonosu_sources`). This also fixes the `v0.14.0` MCP
  `structuredContent` array defect in one step.
- **Q2 — Tool and CLI surface naming:** add dedicated small task-oriented tools and matching CLI
  subcommands: `kumonosu_update`, `kumonosu_redact`, `kumonosu_delete`, `kumonosu_restore` and
  `kumonosu_audit_log`, matching [MCP Tool Surface Consolidation](mcp-tool-surface.md).
- **Q3 — `store` required fields for UI docs:** keep `type` and `keywords` required in the core OKF
  contract, allowing sensible defaults for UI-note writes (for example `type: "note"`, derived or
  defaulted keywords).
- **Q4 — `reveal` vs `--allow-sensitive`:** maintain two distinct gates. Per-document
  `sensitive: true` is a UI-masking flag revealable with `reveal: true`; bundle-level encrypted or
  privacy-directive bodies still require `--allow-sensitive` and are never bypassed by `reveal`.
- **Q5 — Change-notification transport:** support both a monotonic revision counter with `since`
  cursor query (cross-process CLI/MCP) and an optional MCP `notifications/resources/updated` signal
  for in-process MCP mutations.
- **Q6 — SQLite schema migration:** ship as a single additive SQLite schema v16 migration (new
  columns on `documents`, `document_chunks`, `audit_log` table and `revision` counter) documented
  in this spec; no new ADR needed.
- **Q7 — `kumonosu_store` multi-source/workspace scope:** keep single-bundle SQLite DB as the only
  write target; `scope` and `workspace_root` are metadata/filter fields rather than enabling full
  `--workspace` write routing.

## 8. Related Documents

- [Stored Knowledge](stored-knowledge.md)
- [MCP Server](mcp-server.md)
- [MCP Tool Surface Consolidation](mcp-tool-surface.md)
- [MCP Default Write Access](mcp-default-write.md)
- [MCP Sensitive Access](mcp-sensitive.md)
- [Storage & Sync](storage-and-sync.md)
- [SQLite-Authoritative Persistence](sqlite-authoritative-persistence.md)
- [1.0 Stability Gate and Issue Policy](stability-gate.md)
- [ROADMAP](../ROADMAP.md)
- [Backlog](../backlog.md)
