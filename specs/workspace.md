---
type: specification
title: "Workspace and Source Registry Specification"
description: "Durable, named set of bundle sources with one index database, managed through a manifest and the CLI, and served read-only by the MCP server with runtime re-reconciliation."
tags:
  - "specification"
  - "workspace"
  - "sources"
  - "registry"
  - "mcp"
  - "cli"
  - "post-ga"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-11-06T00:00:00Z"
status: stable
---

# Specification: Workspace and Source Registry

## 1. Overview

A workspace groups a named set of OKF bundle sources under one index database and gives Kumonosu a
durable, multi-source unit of service. The MCP server serves a workspace read-only and re-reconciles
it at runtime, so bundles can be added or removed without restarting the server.

```text
kumonosu.workspace.yaml          manifest: sources + index
        │
        ├── kumonosu source …    mutate the registry (CLI only)
        ├── kumonosu sync …      reconcile the index
        └── kumonosu mcp …       serve the workspace read-only
```

See [ADR 0007](../architecture/adr/0007-workspace-and-source-registry.md) for the decisions this
contract realizes.

## 2. Goals and Non-Goals

### Goals

- Persist a named set of sources with stable aliases and one index database.
- Add and remove sources through the CLI or manifest edits.
- Let `kumonosu mcp` serve a workspace and re-reconcile sources without a restart.
- Keep MCP read-only and free of arbitrary filesystem access.
- Share one index across the CLI, MCP and future clients with a single writer.

### Non-Goals

- Remote, network or git sources.
- Cross-source graph traversal or link resolution (unchanged from [multi-bundle](multi-bundle.md)).
- A background daemon or mount.
- Source deduplication or merging files.
- Changing the search, privacy, extension or storage contracts.

## 3. Terminology

| Term | Meaning |
| --- | --- |
| Workspace | A manifest plus the index it names; the unit a transport serves |
| Manifest | `kumonosu.workspace.yaml`; the declarative source of truth for sources and index |
| Source | One OKF bundle root registered under an alias |
| Registry | The persisted per-workspace record of sources and their status |
| Active | A source that is indexed and currently served |

## 4. Workspace manifest

### 4.1 Location and discovery

`kumonosu.workspace.yaml` lives at the workspace root. `--workspace` accepts a directory or the file
path. When `--workspace` is omitted, Kumonosu searches the current directory and its ancestors for
`kumonosu.workspace.yaml`; if none is found, commands that require a workspace fail with
`WORKSPACE_NOT_FOUND`.

### 4.2 Schema

```yaml
version: 1
index: ~/.kumonosu/workspaces/project.db   # optional; default <workspace>/.kumonosu/index.db
sources:
  docs: ../kumonosu-docs
  notes: ~/notes
```

Rules:

- `version` is required and must be `1`; unknown versions are `WORKSPACE_INVALID`.
- `index` is optional and defaults to `<manifest-dir>/.kumonosu/index.db`, expanded with the
  [config path rules](configuration.md).
- `sources` is a mapping of alias to path. Relative paths resolve against the manifest directory;
  `~` expands; each root normalizes to an absolute path.
- Aliases match `[a-z0-9][a-z0-9-]*`; `contract`, `kumonosu` and `workspace` are reserved.
- Duplicate aliases, or the same absolute path under two aliases, are `WORKSPACE_INVALID`.

### 4.3 Relationship to global configuration

The manifest is per-workspace and versionable. It is distinct from the global `kumonosu config`
([Configuration](configuration.md)), which holds platform paths and machine-level settings. The
manifest may reference paths or variables but never secrets.

## 5. CLI surface

```sh
kumonosu workspace init [<dir>]
kumonosu workspace show [--workspace <dir>] [--json]
kumonosu workspace path [--workspace <dir>]
kumonosu source add <alias> <path> [--workspace <dir>]
kumonosu source remove <alias> [--workspace <dir>] [--prune]
kumonosu source list [--workspace <dir>] [--json]
kumonosu source show <alias> [--workspace <dir>] [--json]
kumonosu ingest|rebuild|sync --workspace <dir> [flags]
```

Rules:

- `workspace init` writes a minimal manifest and does not overwrite an existing one.
- `source add` and `source remove` rewrite the manifest and then reconcile the registry; `--prune`
  also deletes the removed source's rows from the index.
- `source list` and `source show` print the persisted registry, including status.
- `--workspace` is mutually exclusive with `--bundle`; `--bundle`/`--source` remain as an ephemeral,
  manifest-less single-source workspace.
- `ingest`, `rebuild` and `sync` accept `--workspace` and operate on every active source with the
  multi-bundle report shape.

## 6. Source registry and storage

The index database persists a registry in a `sources` table (created in schema v8; provider columns added in v9):

| Column | Meaning |
| --- | --- |
| `alias` | Stable source alias (primary key) |
| `path` | Absolute, normalized bundle root; the materialized snapshot for git sources |
| `status` | `active`, `indexing`, `degraded` or `removed` |
| `generation` | Incremented on each manifest change |
| `last_synced` | Unix time of the last successful sync |
| `content_hash` | Hash of the manifest sources section, or the resolved git commit |
| `provider` | `path`, `git` or another registered source provider |
| `metadata_json` | Versioned provider metadata; for git: `uri`, `ref_name`, `commit_sha`, `host`, `owner`, `name` and `worktree` |

Documents, edges, embeddings and other rows remain keyed by `bundle_root` (absolute path). The
registry maps `alias` to `bundle_root`; it does not duplicate document data or store a second source
URI column. For git sources the stable identity lives in the graph while `path` points at the
provider-owned snapshot.

Migration from v8 to v9:

1. Add `provider` with default `path`.
2. Add `metadata_json` with default `{}`.
3. Existing path sources keep their rows and backfill to `provider='path'`.

Migration from v9 to v10 adds `extension_artifacts` and `extension_relations`, both keyed by
`bundle_root`. Existing rows are untouched. Migration from v10 to v11 adds bundle tokenizer
identity columns (`tokenizer_name`, `tokenizer_version`, `tokenizer_cache_key`, `tokenizer_id` on
`bundles`) and `search_keywords_json` on `documents` for the
[Pluggable Tokenizer Role](tokenizer.md); it does not alter `sources` or source rows. Migration from
v11 to v12 adds `documents.origin TEXT NOT NULL DEFAULT 'file'` for
[Stored Knowledge](stored-knowledge.md) inline documents and does not alter `sources` or source rows.
Migration from v7 to v8 still creates `sources` and backfills aliases first, then the later
migrations apply the provider columns, extension tables, tokenizer columns and document origin.
Version 13 drops `search_vocabulary`, adds partial search/privacy indexes and switches postings to
delta-varint encoding; `sources` is unchanged.

Extension-owned data:

| Table | Meaning |
| --- | --- |
| `extension_artifacts` | JSON artifacts keyed by bundle root and export path |
| `extension_relations` | Registered relation kinds and whether they join default traversal |

## 7. Source lifecycle

| Status | Entered | Served by MCP |
| --- | --- | --- |
| `indexing` | Manifest adds a source not yet in the index | no |
| `active` | First sync completes without fatal errors | yes |
| `degraded` | A later sync/watch fails after a successful index | yes, last snapshot with a warning |
| `removed` | `source remove` or manifest removes it | no; data retained unless `--prune` |

A failed first sync leaves a source `indexing` and unserved; only a failure after a successful index
marks it `degraded`, retaining the last snapshot.

Only `active` and `degraded` sources appear in `source list` as served, in MCP tool `source`
arguments, and in `kumonosu://source/<alias>/...` resources.

## 8. MCP mode

```sh
kumonosu mcp --workspace <dir|file> [--db <file>] [--watch] [--stdio|--listen <addr>] [--token <t>] [--allow-sensitive]
```

- `--workspace` is the primary mode. `--db` overrides the manifest `index`; otherwise the manifest
  index is used.
- The server is read-only to MCP clients: it accepts no client paths or source-mutation tools.
  Registry membership changes only through the CLI or manifest edits. With `--watch` the reconciler
  maintains derived index/registry status as part of reconciliation; clients still observe a
  read-only surface.
- Workspace servers keep the target read tool surface and are read-only. Source catalog data is
  served through `kumonosu://workspace/sources`; the legacy `kumonosu_sources` tool remains callable as a
  deprecated alias but is no longer advertised in `tools/list`.

- For git sources, `path` is the materialized snapshot root served to the analyzer; `uri` is the
  original source URI in `metadata`. MCP tools and resources expose generic provenance (`provider`
  plus metadata), not typed host/owner/name fields. MCP never fetches.
- Resources include:
  - `kumonosu://workspace/sources` — registry entries with `alias`, `path`, `status`, `concepts`,
    `edges`, `index_entries` and `valid`, plus generic `provider` and `metadata` map for non-path
    sources (for git: `uri`, `ref_name`, `commit_sha`, `host`, `owner` and `name`);
  - `kumonosu://workspace/concepts` — concept catalog across active sources;
  - `kumonosu://workspace/stats` — aggregate and per-source counts.
- `kumonosu://source/<alias>/...` templates remain and resolve from persisted aliases.
- Source-less `kumonosu://concept/...` and `kumonosu://graph/...` resources resolve across active
  workspace sources and fail with `INVALID_REQUEST` when the target is ambiguous.
- `kumonosu://bundle/index` and `kumonosu://bundle/stats` are not valid in workspace mode; they return
  `RESOURCE_NOT_FOUND` with a hint to use the workspace or source form. An empty non-workspace
  bundle index returns `[]`, never `null`.

### 8.1 Re-reconciliation

With `--watch`, the server watches the manifest and every active source root. On a manifest change
it reconciles without restarting:

1. validate the new manifest;
2. diff against the persisted registry and mark aliases absent from the manifest `removed`;
3. index added sources, then mark them `active`; a failed first index stays `indexing` and unserved;
4. drop removed sources from resources (retain data unless pruned);
5. swap the served source set atomically.

A change under any active source root syncs that root and updates its status. A failed sync after a
successful index marks the source `degraded`; its last snapshot stays served. A failed reconcile
keeps the previous healthy set and logs to stderr.

### 8.2 Single writer

One process may write the index at a time, enforced by an advisory lock next to the database plus
SQLite WAL. `kumonosu mcp --workspace --watch` acquires the writer role at startup and holds it while
reconciling. If another live writer holds the lock, startup exits `1` with `INDEX_LOCKED`; there is
no silent read-only fallback for a watch process. Non-watch MCP servers remain readers and are not
blocked by the writer lock.

## 9. Validation and errors

| Condition | Code | Behavior |
| --- | --- | --- |
| No manifest found | `WORKSPACE_NOT_FOUND` | Exit `2` |
| Manifest malformed or unknown version | `WORKSPACE_INVALID` | Exit `2` |
| Duplicate alias or path | `WORKSPACE_INVALID` | Exit `2` |
| Reserved or malformed alias | `INVALID_REQUEST` | Exit `2` |
| `--workspace` with `--bundle` | `INVALID_REQUEST` | Exit `2` |
| `source remove` unknown alias | `SOURCE_NOT_FOUND` | Exit `1` |
| Writer lock unavailable | `INDEX_LOCKED` | Exit `1` for `mcp --watch`, names the lock |
| Source not yet indexed | `indexing` status | Excluded from serving until the first sync completes |
| Source sync failed | `SOURCE_DEGRADED` | Warning; last snapshot served |
| Sync of an unindexed source | `BUNDLE_NOT_INDEXED` | Exit `1`, alias named |

## 10. Testing

- Manifest parse, discovery, path resolution and validation.
- `workspace init/show/path` and `source add/remove/list/show` round trips.
- Schema v7 to v8 migration and alias backfill with collisions.
- MCP `--workspace` serving a multi-source index with `kumonosu://workspace/sources` and the legacy `kumonosu_sources` alias.
- Re-reconciliation: add, remove, alias change, manifest-removed aliases marked `removed`, and
  failed reconcile keeping the healthy set.
- Every active source root is watched and synced on change.
- Lifecycle transitions: failed first index stays `indexing`/unserved; degraded-source snapshots.
- Single-writer lock: second writer refused (`INDEX_LOCKED`), readers unaffected; indexing sources
  excluded from MCP source arguments and resources.
- Ephemeral `--bundle`/`--source` parity with existing goldens.
- Race suite and calibration unchanged.

## 11. Acceptance Criteria

- A workspace persists named sources and one index, surviving restarts.
- Sources can be added and removed at runtime without restarting `kumonosu mcp`.
- MCP is read-only and never accepts a client-provided path.
- Exactly one writer holds an index at a time; readers see consistent snapshots.
- Existing single-source and multi-source output is unchanged.
- The full verification gate stays green.

## Related Documents

- [ADR 0007: Workspace and Source Registry](../architecture/adr/0007-workspace-and-source-registry.md)
- [Multiple Bundle Sources](multi-bundle.md)
- [MCP Server](mcp-server.md)
- [Watch Mode](watch-mode.md)
- [Storage & Sync](storage-and-sync.md)
- [Configuration](configuration.md)
- [ROADMAP](../ROADMAP.md)
