---
type: specification
title: "MCP Tool Surface Consolidation"
description: "Reduce the MCP read surface to task-oriented tools, move catalog data to resources, consolidate graph operations and evaluate tool-selection quality before removing legacy tools."
tags:
  - "specification"
  - "mcp"
  - "tools"
  - "resources"
  - "agent-ux"
status: draft
---

# Specification: MCP Tool Surface Consolidation

## 1. Overview

The MCP server previously exposed ten read-only tools plus opt-in
`kumonosu_store`. Several tools overlapped or exposed catalog data that is already
available through MCP resources. This contract defines the smaller
task-oriented tool surface now advertised by the server: task verbs stay as
tools, static/catalog data moves to resources, graph questions consolidate into
one tool, and legacy tools remain callable deprecation aliases (no longer
advertised in `tools/list`) until tool-selection measurements show complete
removal is safe.

The recommendation follows the analysis in this specification; it does not
change the underlying operations layer, CLI commands, search formulas or
storage contracts.

## 2. Goals and Non-Goals

### Goals

- Reduce agent choice entropy and wrong-tool calls with a small task-oriented
  surface.
- Keep search, document read, metadata browse, graph navigation, audit and
  inline write as clear verbs.
- Move source/contract catalog data to resources rather than duplicate tools.
- Consolidate backlinks, path and relate into one graph tool with an explicit
  operation discriminator.
- Measure task success, wrong-tool attempts, round trips and schema size before
  removing legacy aliases.

### Non-Goals

- Changing CLI commands or the transport-neutral operations contract.
- Changing search ranking, hybrid scoring or SQLite persistence.
- Merging every operation into one mega-tool with a generic action field.
- Changing MCP auth, write default policy or stored-knowledge behavior.
- Removing tools without a deprecation window and evaluation evidence.

## 3. Contracts

### 3.1 Target tool surface

The target bundle/workspace MCP surface is:

| Tool | Role | Replaces / notes |
| --- | --- | --- |
| `kumonosu_search` | Search the persisted snapshot; default hybrid; filters/top-K/source | Stays; `explain` remains a separate debug tool or an optional search evidence mode (H2) |
| `kumonosu_explain` | Explain ranking evidence for a search result | Stays as explicit debugging tool; description must say “use only to inspect ranking”, not primary search |
| `kumonosu_show` | Read one concept/blob including links, backlinks, privacy metadata and blob URI | Stays; covers backlinks data already returned by show |
| `kumonosu_list` | Browse/filter metadata without a query | Stays |
| `kumonosu_graph` | Graph navigation with `operation`: `neighbors` (relate), `path` (shortest path) or `backlinks` | Consolidates `kumonosu_relate`, `kumonosu_path`, `kumonosu_backlinks` |
| `kumonosu_audit` | Conformance, link, schema and quality findings | Stays |
| `kumonosu_store` | Inline knowledge write; default per ADR 0023 | Stays |

Target read count: **six tools** (`search`, `explain`, `show`, `list`, `graph`,
`audit`) plus the default `kumonosu_store` write tool. `kumonosu_explain` may be folded
into `kumonosu_search` as an optional evidence mode after evaluation (open question
H2); if folded, the read count becomes five.

### 3.2 Resources replace catalog tools

- `kumonosu_sources` is removed from `tools/list`; agents use the
  `kumonosu://workspace/sources` resource and bundle/workspace stats resources.
  `kumonosu://workspace/sources` is available in bundle, multi-source and workspace
  modes; a plain single-bundle server returns `[]`, while `--source`
  multi-source servers return their source entries.
- `kumonosu_contract` is removed from `tools/list`; the read-only
  `kumonosu://contract` resource returns `ContractInfo` in bundle and workspace
  modes, and bundle/workspace index/stats resources remain.
- Existing resources remain: `kumonosu://bundle/{index,stats}`,
  `kumonosu://workspace/{sources,concepts,stats}`, `kumonosu://concept/{id}`,
  `kumonosu://blob/{id}`, `kumonosu://graph/neighborhood/{id}`,
  `kumonosu://extension/{name}/{key}`, and source-scoped templates.

### 3.3 `kumonosu_graph` contract

`kumonosu_graph` accepts:

- `operation`: `neighbors` (default), `path` or `backlinks` (required enum);
- `id` for `neighbors`/`backlinks`; `from` and `to` for `path`;
- optional `depth` (0–5, default 1), `direction` (`out|in|both`, default
  `both`), `relations` and `source`.

The result is the existing `RelateResult`, `PathResult` or `BacklinksResult`
shape for the selected operation, preserving payloads as-is (no wrapper or
contract change). Invalid combinations (missing required fields for the
operation, path with `id`/`depth`/`direction`, neighbors with `from`/`to`,
backlinks with unrelated fields, unknown operation) return `INVALID_REQUEST`
with a targeted message.

### 3.4 Compatibility and migration

- During transition, legacy tools remain callable as deprecated aliases but are
  not advertised in `tools/list` (`kumonosu_relate`/`kumonosu_path`/`kumonosu_backlinks`
  → `kumonosu_graph`; `kumonosu_sources` → `kumonosu://workspace/sources`;
  `kumonosu_contract` → `kumonosu://contract`). Docs name the replacements.
- New tools/resources land first; legacy removal happens only after the
  evaluation criteria in §3.5 pass and a release note announces removal.
- Tool descriptions include “use when / do not use / returns / example” and the
  agent skill workflow points to the canonical tools first.
- Contract schemas/goldens/tests change only additively during transition;
  removal follows the project versioning policy.

### 3.5 Evaluation criteria

Before removing legacy tools, run agent tool-selection evaluations comparing
the current surface and the target surface on representative tasks (search for
a fact, read a document, browse metadata, navigate a path/backlink, audit a
bundle, store knowledge). Measure:

- task success rate;
- wrong-tool / invalid-argument rate;
- average tool calls and round trips per task;
- schema/token size of `tools/list`;
- latency of tool discovery and call dispatch.

The target surface must not regress task success and should reduce wrong-tool
attempts or round trips without hiding required capability. Record the eval
results in the backlog row before removing legacy tools. Current status:
aliases are hidden from discovery and covered by payload-parity tests; agent
tool-selection evaluation remains pending before complete alias removal.

## Ownership

Product paths are relative to the `kumonosu` repository; documentation changes in
`kumonosu-docs` are controller-owned.

| Slice | Paths | Symbols | Notes |
| --- | --- | --- | --- |
| `mcp-graph-tool` | `mcp/**` | `kumonosu_graph` descriptor/dispatch, resource `kumonosu://contract` | `serialized: after ADR 0023 default-write slice` |
| `mcp-aliases` | `mcp/**` | legacy tool descriptions/aliases, removal tests | `serialized: after evaluation` |
| `eval-tools` | `docs/**`, `cmd/bench/**` | agent tool-selection eval scenarios and reports | `serialized: evaluation artifacts; controller owns kumonosu-docs` |

## Design

- Keep the operations layer unchanged: `kumonosu_graph` dispatches to the existing
  `relate`, `path` and `backlinks` operations; resources read the same persisted
  SQLite snapshot as tools.
- Prefer task verbs over resource-specific verbs. Catalog/static data belongs in
  resources; task actions belong in tools.
- Avoid one mega-tool: a single `action` enum across unrelated tasks increases
  schema complexity and hidden-mode errors.
- Update skills with a canonical workflow (“search → show; graph for
  neighborhood/path/backlinks; audit for quality”) and explicit “do not use”
  guidance for overlapping tools.
- Use deterministic MCP responses and preserve source-qualified targeting and
  workspace ambiguity rules.

## Testing

- `kumonosu_graph` covers neighbors, path and backlinks with existing payload
  parity and targeted invalid-combination errors.
- Resources `kumonosu://contract` and workspace sources/stats return the same data
  as the removed tools; single-bundle behavior is defined and tested.
- Legacy aliases remain callable and produce identical results during the
  transition; removal tests run only after evaluation.
- Agent evaluation report compares current vs target surface and records
  success/wrong-tool/round-trip/schema-size results.
- Existing MCP transport, auth, sensitive, workspace, multi-source and write
  tests remain green; full verification passes.

## Acceptance Criteria

1. Target surface exposes `kumonosu_search`, `kumonosu_explain` (unless folded by H2),
   `kumonosu_show`, `kumonosu_list`, `kumonosu_graph`, `kumonosu_audit` and default
   `kumonosu_store`.
2. `kumonosu_sources` and `kumonosu_contract` catalog data is available through
   resources, and legacy tools remain as documented aliases until evaluated.
3. `kumonosu_graph` consolidates relate/path/backlinks with equivalent payloads
   and clear validation.
4. Tool descriptions and skills clearly guide agents to the correct tool.
5. Evaluation evidence shows no regression in task success and improvement or
   no regression in wrong-tool/round-trip metrics before legacy removal.
6. Full verification, docs-lint and Markdown checks pass.

## Resolved questions

- **H1 — graph payload shape:** preserve existing `RelateResult`, `PathResult`
  and `BacklinksResult` payloads as-is; no wrapper or discriminator was added.
- **H2 — explain folding:** `kumonosu_explain` remains a separate debugging tool
  with explicit “use only to inspect ranking” guidance.
- **H3 — non-workspace sources resource:** `kumonosu://workspace/sources` serves
  bundle, multi-source and workspace views (`[]` for a plain bundle).
- **H4 — deprecation window:** legacy aliases remain callable but hidden from
  discovery through the transition; removal waits for agent tool-selection
  evaluation and release notes.

## Related Documents

- [MCP Server](mcp-server.md)
- [MCP Default Write Access](mcp-default-write.md)
- [Stored Knowledge](stored-knowledge.md)
- [ADR 0023: Enable MCP Knowledge Writes by Default](../architecture/adr/0023-mcp-write-default.md)
- [ROADMAP](../ROADMAP.md)
- [Backlog](../backlog.md)
