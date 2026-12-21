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

The MCP server currently exposes ten read-only tools plus opt-in `weave_store`.
Several tools overlap or expose catalog data that is already available through
MCP resources. This contract defines a smaller task-oriented tool surface for
agents: task verbs stay as tools, static/catalog data moves to resources, graph
questions consolidate into one tool, and legacy tools remain as evaluated
deprecation aliases until tool-selection measurements show the new surface is
better.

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
| `weave_search` | Search the persisted snapshot; default hybrid; filters/top-K/source | Stays; `explain` remains a separate debug tool or an optional search evidence mode (H2) |
| `weave_explain` | Explain ranking evidence for a search result | Stays as explicit debugging tool; description must say “use only to inspect ranking”, not primary search |
| `weave_show` | Read one concept/blob including links, backlinks, privacy metadata and blob URI | Stays; covers backlinks data already returned by show |
| `weave_list` | Browse/filter metadata without a query | Stays |
| `weave_graph` | Graph navigation with `operation`: `neighbors` (relate), `path` (shortest path) or `backlinks` | Consolidates `weave_relate`, `weave_path`, `weave_backlinks` |
| `weave_audit` | Conformance, link, schema and quality findings | Stays |
| `weave_store` | Inline knowledge write; default per ADR 0023 | Stays |

Target read count: **six tools** (`search`, `explain`, `show`, `list`, `graph`,
`audit`) plus the default `weave_store` write tool. `weave_explain` may be folded
into `weave_search` as an optional evidence mode after evaluation (open question
H2); if folded, the read count becomes five.

### 3.2 Resources replace catalog tools

- `weave_sources` is removed from the tool list in the target surface; agents
  use the existing `weave://workspace/sources` resource and bundle/workspace
  stats resources. A non-workspace bundle returns its single-source/empty
  source view consistently through the resource contract.
- `weave_contract` is removed from the tool list; add a read-only
  `weave://contract` resource returning `ContractInfo`, and keep bundle/workspace
  index/stats resources.
- Existing resources remain: `weave://bundle/{index,stats}`,
  `weave://workspace/{sources,concepts,stats}`, `weave://concept/{id}`,
  `weave://blob/{id}`, `weave://graph/neighborhood/{id}`,
  `weave://extension/{name}/{key}`, and source-scoped templates.

### 3.3 `weave_graph` contract

`weave_graph` accepts:

- `operation`: `neighbors` (default), `path` or `backlinks` (required enum);
- `id` for `neighbors`/`backlinks`; `from` and `to` for `path`;
- optional `depth` (0–5, default 1), `direction` (`out|in|both`, default
  `both`), `relations` and `source`.

The result is the existing `RelateResult`, `PathResult` or `BacklinksResult`
shape for the selected operation, with an additive `operation` discriminator if
needed for clients that branch on a single result type. Invalid combinations
(missing required fields for the operation, path with depth/direction, unknown
operation) return `INVALID_REQUEST` with a targeted message.

### 3.4 Compatibility and migration

- During transition, legacy tools remain callable as deprecated aliases with
  descriptions naming the replacement (`weave_relate`/`weave_path`/
  `weave_backlinks` → `weave_graph`; `weave_sources` → `weave://workspace/sources`;
  `weave_contract` → `weave://contract`).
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
results in the backlog row before removing legacy tools.

## Ownership

Product paths are relative to the `weave` repository; documentation changes in
`weave-docs` are controller-owned.

| Slice | Paths | Symbols | Notes |
| --- | --- | --- | --- |
| `mcp-graph-tool` | `mcp/**` | `weave_graph` descriptor/dispatch, resource `weave://contract` | `serialized: after ADR 0023 default-write slice` |
| `mcp-aliases` | `mcp/**` | legacy tool descriptions/aliases, removal tests | `serialized: after evaluation` |
| `eval-tools` | `docs/**`, `cmd/bench/**` | agent tool-selection eval scenarios and reports | `serialized: evaluation artifacts; controller owns weave-docs` |

## Design

- Keep the operations layer unchanged: `weave_graph` dispatches to the existing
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

- `weave_graph` covers neighbors, path and backlinks with existing payload
  parity and targeted invalid-combination errors.
- Resources `weave://contract` and workspace sources/stats return the same data
  as the removed tools; single-bundle behavior is defined and tested.
- Legacy aliases remain callable and produce identical results during the
  transition; removal tests run only after evaluation.
- Agent evaluation report compares current vs target surface and records
  success/wrong-tool/round-trip/schema-size results.
- Existing MCP transport, auth, sensitive, workspace, multi-source and write
  tests remain green; full verification passes.

## Acceptance Criteria

1. Target surface exposes `weave_search`, `weave_explain` (unless folded by H2),
   `weave_show`, `weave_list`, `weave_graph`, `weave_audit` and default
   `weave_store`.
2. `weave_sources` and `weave_contract` catalog data is available through
   resources, and legacy tools remain as documented aliases until evaluated.
3. `weave_graph` consolidates relate/path/backlinks with equivalent payloads
   and clear validation.
4. Tool descriptions and skills clearly guide agents to the correct tool.
5. Evaluation evidence shows no regression in task success and improvement or
   no regression in wrong-tool/round-trip metrics before legacy removal.
6. Full verification, docs-lint and Markdown checks pass.

## Open questions

- **H1 — graph payload shape:** return the existing per-operation payload as-is,
  or add a wrapper with an `operation` discriminator. Proposed: preserve
  existing payloads and add only an optional discriminator if clients need it.
- **H2 — explain folding:** keep `weave_explain` as a separate debugging tool
  (proposed) or add an optional evidence mode to `weave_search`.
- **H3 — non-workspace sources resource:** confirm whether
  `weave://workspace/sources` should also serve single-bundle source views or a
  new `weave://sources` resource should be added.
- **H4 — deprecation window:** confirm legacy aliases remain through one release
  after evaluation and are removed with release notes.

## Related Documents

- [MCP Server](mcp-server.md)
- [MCP Default Write Access](mcp-default-write.md)
- [Stored Knowledge](stored-knowledge.md)
- [ADR 0023: Enable MCP Knowledge Writes by Default](../architecture/adr/0023-mcp-write-default.md)
- [ROADMAP](../ROADMAP.md)
- [Backlog](../backlog.md)
