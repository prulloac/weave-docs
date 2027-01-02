---
type: specification
title: "MCP Default Write Access"
description: "Expose the inline knowledge write tool on MCP bundle servers by default while keeping SQLite-only inline storage, single-bundle scope and an explicit read-only opt-out."
tags:
  - "specification"
  - "mcp"
  - "write"
  - "stored-knowledge"
  - "security"
status: draft
---

# Specification: MCP Default Write Access

## 1. Overview

MCP bundle servers expose `kumonosu_store` by default. Agents can read and write
inline knowledge through the same persistent SQLite database without an extra
`--allow-write` startup flag. Writing still creates inline documents only; it
never edits Markdown files. The durable decision is
[ADR 0023](../architecture/adr/0023-mcp-write-default.md).

## 2. Goals and Non-Goals

### Goals

- Make `kumonosu_store` available on SQLite-backed bundle MCP servers by default.
- Keep inline write validation, deterministic IDs, collision handling and
  generation/cache invalidation unchanged.
- Provide an explicit read-only mode that removes the write tool and rejects
  calls.
- Keep default writes scoped to one bundle and one SQLite database.

### Non-Goals

- Writing or editing Markdown files under the bundle root.
- Workspace or multi-source write routing; those servers remain read-only until
  a target-aware contract is specified.
- Per-tool scopes, per-client permissions, rate limits or confirmation prompts.
- Applying privacy directives or encryption at rest to inline bodies.
- Changing the stored-knowledge field schema or ID rules.

## 3. Contracts

### 3.1 Tool availability

| Server mode | `kumonosu_store` |
| --- | --- |
| Bundle MCP with SQLite (default) | Present in `tools/list`; callable without `--allow-write` |
| Bundle MCP with `--read-only` | Absent from `tools/list`; calling it returns `INVALID_REQUEST` unknown-tool error (`isError: true`) |
| Workspace or multi-source MCP | Absent; existing read-only behavior remains |
| Bundle MCP with `--allow-write` | Accepted as a deprecated compatibility flag; same as default write-enabled behavior |

- `kumonosu_store` remains a standard MCP tool with input schema:
  `content*`, `type*`, `keywords*` (array with at least one non-empty item), and
  optional `id`, `title`, `description`, `tags`, `status`, `frontmatter`.
- Unknown properties and `source`/`path`/`db` arguments remain rejected with
  `INVALID_REQUEST`.
- Existing read tools and resources are unchanged except that write-enabled
  servers now include `kumonosu_store` by default.

### 3.2 Behavior

- `kumonosu_store` maps to the existing `store` operation and returns
  `StoreResult` in `structuredContent` and text content.
- Required fields, base OKF validation, ID generation, explicit ID upsert,
  `DOCUMENT_ID_CONFLICT`, `INVALID_ROOT`, permission and storage errors follow
  [Stored Knowledge](stored-knowledge.md).
- Stored documents are `origin: "inline"`, plaintext in SQLite, survive
  `sync`/`ingest`/`rebuild`, and become visible to subsequent reads and MCP
  resources on the same committed database.
- Committed writes update the derived-index marker/generation so the read cache
  and external readers observe the new snapshot.
- The server still requires SQLite; bundle mode resolves `--db`, configured
  `db`, or `KUMONOSU_DB` as specified by
  [Mandatory SQLite Interface Migration](mandatory-sqlite-interface-migration.md).

### 3.3 Security and operations

- Default write is limited to bundle servers with one SQLite target; workspace
  and `--source` multi-target servers do not expose writes.
- `--read-only` is the explicit least-privilege opt-out and removes the tool
  from discovery and dispatch.
- Transport binding, token requirements and `--allow-sensitive` behavior are
  unchanged. Because writes are now default, the MCP token-initialize caveat
  must be addressed or clearly documented as a deployment boundary before
  non-loopback write access is treated as safe.
- Diagnostics/errors never include bodies or key material; no interactive
  confirmation is added.

### 3.4 Errors

| Condition | Result |
| --- | --- |
| `kumonosu_store` called with `--read-only` | `INVALID_REQUEST`, unknown-tool error, `isError: true` |
| Missing `content`, `type` or `keywords`; invalid fields | `INVALID_REQUEST`, `isError: true`, no write |
| ID/path collision | `DOCUMENT_ID_CONFLICT`, `isError: true`, no write |
| Workspace/source target | `kumonosu_store` absent; existing read-only surface |
| Missing SQLite DB at startup | exit `2` before serving, as specified by migration contract |

## Ownership

Product paths are relative to the `kumonosu` repository; documentation changes in
`kumonosu-docs` are controller-owned.

| Slice | Paths | Symbols | Notes |
| --- | --- | --- | --- |
| `mcp-tools` | `mcp/**` | `toolDescriptors`, `Server.Call`, `callStore`, server options | — |
| `cli-mcp` | `cmd/kumonosu/**` | `parseMCPOptions`, `runMCP`, help and startup tests | — |
| `docs-bdd` | `README.md`, `docs/**` | MCP/stored-knowledge guides and BDD scenarios | `serialized: after behavior lands` |

## Design

- Remove the `allowWrite` default-false gate; initialize write-enabled for
  bundle servers. Add an explicit `ReadOnly` option/flag (`--read-only`).
- Keep `--allow-write` accepted for compatibility but document it as
  deprecated and redundant.
- Keep the existing `kumonosu_store` implementation and stored-knowledge
  contract; no new write tool or file-write path is introduced.
- Update `tools/list` ordering/tests, MCP startup tests, tool schemas, docs and
  security guidance. Add tests for default presence, read-only absence,
  compatibility flag, write/read visibility, generation/cache update and
  workspace/source read-only behavior.
- Resolve or explicitly bound the MCP token-init caveat before advertising
  default write on non-loopback listeners.

## Testing

- Default bundle server `tools/list` includes `kumonosu_store`; calling it writes
  an inline document and subsequent `kumonosu_show`/`kumonosu_search`/resource reads
  see it.
- `--read-only` removes `kumonosu_store` from `tools/list` and returns unknown-tool
  errors; reads still work.
- `--allow-write` remains accepted without changing default behavior.
- Workspace and `--source` servers remain read-only.
- Validation, collision, generation/cache invalidation and error-envelope tests
  pass; full verification suite stays green.

## Acceptance Criteria

1. A SQLite-backed bundle MCP server exposes and accepts `kumonosu_store` without
   `--allow-write`.
2. `--read-only` disables write discovery and dispatch; workspace/multi-source
   servers remain read-only.
3. Inline writes remain SQLite-only, validated, collision-safe and visible to
   all reads.
4. Security documentation and transport caveats clearly describe default write
   exposure.
5. Tests, goldens, docs-lint and Markdown checks pass.

## Resolved questions

- **W1 — opt-out flag name:** `--read-only` is the confirmed flag; it removes
  `kumonosu_store` from discovery and dispatch.
- **W2 — workspace/multi-source writes:** workspace and `--source`
  multi-source servers remain read-only until a target-aware write contract is
  specified.
- **W3 — `--allow-write` compatibility:** `--allow-write` is accepted as a
  deprecated compatibility no-op during the transition; it does not change
  default write behavior. Removal is deferred to a later release note.

## Related Documents

- [ADR 0023: Enable MCP Knowledge Writes by Default](../architecture/adr/0023-mcp-write-default.md)
- [Stored Knowledge](stored-knowledge.md)
- [MCP Server](mcp-server.md)
- [Mandatory SQLite Interface Migration](mandatory-sqlite-interface-migration.md)
- [ROADMAP](../ROADMAP.md)
