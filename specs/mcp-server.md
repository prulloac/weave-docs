---
type: specification
title: "Kumonosu MCP Server Specification"
description: "Roadmap and contract for exposing Kumonosu's search, relate, explain and audit operations as an MCP server over TCP."
tags:
  - "specification"
  - "mcp"
  - "server"
  - "transport"
  - "roadmap"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-10-26T00:00:00Z"
status: stable
---

# Specification: Kumonosu MCP Server

## 1. Overview

The MCP server exposes Kumonosu to agents through the Model Context Protocol. It wraps the existing
transport-neutral operations layer; it does not reimplement parsing, graph or search.

```text
engine/operations
   ├── cmd/kumonosu     (CLI)
   └── kumonosu mcp     (stdio/TCP)
```

The server supports **stdio** for local clients and **TCP** for explicit operator-started service.
TCP binds to localhost by default and requires a token for non-loopback binds. It always wraps the
persistent SQLite store; there is no in-memory server mode.

## 2. Goals and Non-Goals

### Goals

- Expose task-oriented MCP tools: search, explain, show, list, graph (neighbors/path/backlinks)
  and audit, plus default inline writes on single-bundle servers.
- Serve persisted SQLite snapshots with bounded generation-validated read caching.
- Keep the same scoring, validation and determinism as the CLI.
- Authenticate TCP clients with a token.
- Default to localhost-only binding.
- Return structured JSON results with stable error codes.

### Non-Goals

- Remote multi-tenant hosting.
- Markdown file writes or workspace/multi-source write routing; single-bundle servers expose
  inline SQLite writes (`kumonosu_store`) by default, with `--read-only` as the opt-out (see
  [Stored Knowledge](stored-knowledge.md) and [MCP Default Write Access](mcp-default-write.md)).
- Arbitrary filesystem access per request.
- An HTTP REST API.
- A UI.
- Embeddings or semantic search.

## 3. Process Model

```sh
kumonosu mcp --bundle <path> [--source <alias=path> ...] [--db <file>] [--watch] [--listen 127.0.0.1:7331] [--token <token>] [--top-k-default 10] [--allow-sensitive] [--read-only]
kumonosu mcp --workspace <dir|file> [--db <file>] [--watch] [--listen 127.0.0.1:7331] [--token <token>] [--top-k-default 10] [--allow-sensitive]
```

- `--bundle` is required unless `--workspace` is used; it is the primary source.
- `--source` adds bundle sources; repeatable, using the same alias rules as the CLI.
- `--listen` defaults to `127.0.0.1:7331`.
- `--token` is required for non-loopback binding. For loopback, a token is optional but recommended.
- `--db` selects the persistent SQLite database. Bundle mode requires `--db`, configured `db` or
  `KUMONOSU_DB` (the built-in default does not implicitly enable MCP persistence); workspace mode uses
  the manifest index unless `--db` overrides it. There is no in-memory mode.
- `--watch` requires `--db` in bundle mode; it starts the polling watcher and keeps the database
  current.
- `--allow-sensitive` enables server-wide decryption for `kumonosu_show`, concept resources and
  `kumonosu_audit --verify-keys` findings; see [MCP Sensitive Access](mcp-sensitive.md).
- Single-bundle servers expose `kumonosu_store` by default. `--read-only` omits it from `tools/list`
  and rejects calls as unknown tools; workspace and multi-source servers are always read-only.
  `--allow-write` is accepted as a deprecated compatibility no-op. See
  [Stored Knowledge](stored-knowledge.md) and [MCP Default Write Access](mcp-default-write.md).
- The server fixes the bundle path for the process lifetime and exits on SIGINT/SIGTERM.
- Without `--watch`, tools and resources load the bundle per call through the operations executor.
- With `--watch`, a background polling watcher keeps the persistent database current; tool and
  resource reads therefore observe new snapshots without a restart.
- No request may choose a different bundle path.

## 4. M1 In-Process Tool Contract

M1 delivers the tool layer without networking. It is the contract that M2 stdio and M3 TCP reuse.

```go
type Options struct {
    Bundle       string
    DB           string // required persistent SQLite database
    TopKDefault  int
    AllowSensitive bool
    ReadOnly     bool // omit kumonosu_store and reject store calls
    AllowWrite   bool // deprecated compatibility no-op
}

type Server struct { /* ... */ }

func New(executor *operations.Executor, options Options) (*Server, error)
func (s *Server) Tools() []ToolDescriptor
func (s *Server) Call(ctx context.Context, name string, arguments map[string]any) (any, error)
```

- `Bundle` is fixed at construction; tools never take a path.
- `DB` must be a non-empty SQLite database path; empty is rejected at construction.
- `TopKDefault` defaults to `10`; tool `top_k` has the same valid range `1..100` as search.
- `Call` builds the equivalent `OperationRequest` and returns the same payload as the CLI
  envelope’s `result`.
- Operation failures become MCP errors with the same stable code and message:

```json
{
  "code": "INVALID_REQUEST",
  "message": "top_k must be between 1 and 100"
}
```

- Unknown tools, missing required arguments and wrong argument types return `INVALID_REQUEST`.
- `kumonosu_audit` is successful even when the report contains findings.
- `kumonosu://contract` (and the legacy callable `kumonosu_contract` alias) returns the operations
  contract.
- M1 has no sockets, tokens, resources or watch mode.

## 5. MCP Tools

The advertised target surface is:

| Tool | Input | Result |
| --- | --- | --- |
| `kumonosu_search` | `query`, `mode?`, `top_k?` | `SearchResponse` |
| `kumonosu_explain` | `query`, `id?`, `mode?`, `top_k?` | `ExplainResult` |
| `kumonosu_show` | `id` | `ShowResult` |
| `kumonosu_list` | `types?`, `tags?`, `status?`, `limit?` | `{"items": ListResult[]}` |
| `kumonosu_graph` | `operation?` (`neighbors` default, `path`, `backlinks`), operation fields | `RelateResult`, `PathResult` or `BacklinksResult` |
| `kumonosu_audit` | `fail_on?`, `verify_keys?` | `AuditReport` |
| `kumonosu_store` | `content`, `type`, `keywords`, optional metadata | `StoreResult` (write-enabled single-bundle servers only) |

Legacy tools `kumonosu_relate`, `kumonosu_path`, `kumonosu_backlinks`, `kumonosu_sources` and
`kumonosu_contract` are no longer advertised in `tools/list` but remain callable aliases during the
transition; catalog data is served by `kumonosu://workspace/sources` and `kumonosu://contract`. See
[MCP Tool Surface Consolidation](mcp-tool-surface.md).

Rules:

- Inputs use the same names and semantics as the operations contract.
- `relations` accepts the same kinds as the CLI `--relation` flag; omitted means the default set.
  The `kumonosu_graph` schema advertises the core and first-party relation kinds
  (`link`, `related`, `imports`, `declares`, `references`, `calls`, `inherits`, `implements`,
  `contains`, `depends_on` and `parent_of`). A custom extension-declared kind is accepted by the
  handler when supplied, though the static schema cannot enumerate dynamic extension kinds.
- Every data tool accepts an optional `source` alias; omitted means all sources with the
  multi-bundle merge and ambiguity rules.
- Results are the same payloads as the CLI JSON envelope `result`.
- Errors map to MCP tool errors with `INVALID_REQUEST`, `CONCEPT_NOT_FOUND`, `PATH_NOT_FOUND`,
  `INTERNAL`, etc.
- Single-bundle servers expose `kumonosu_store` by default. `--read-only` removes it from
  `tools/list` and treats calls as unknown tools; workspace and multi-source servers are always
  read-only. `kumonosu_store` writes inline SQLite documents only and never edits Markdown files. See
  [Stored Knowledge](stored-knowledge.md) and [MCP Default Write Access](mcp-default-write.md).
- `kumonosu_show` returns metadata plus the blob resource URI for blob documents; it never embeds
  bytes.
- `kumonosu_audit` returning findings is a successful tool call; the report contains its own `ok`.
- `top_k` defaults to the process default and is capped at 100.

## 6. Resources

Resources are read-only and use the same initialize/auth gate as tools.

### 6.1 Static resources

| URI | Payload |
| --- | --- |
| `kumonosu://bundle/index` | `IndexEntry[]`; `[]` when the bundle has no root index |
| `kumonosu://bundle/stats` | bundle counts and validation summary |
| `kumonosu://workspace/sources` | source registry with status and counts; `[]` on a plain single-bundle server, source entries for `--source`/workspace |
| `kumonosu://workspace/concepts` | `ListResult[]` across active sources |
| `kumonosu://workspace/stats` | aggregate and per-source counts |
| `kumonosu://contract` | operations contract (`ContractInfo`) in bundle and workspace modes |

In workspace mode the `kumonosu://bundle/...` resources are not valid and return `RESOURCE_NOT_FOUND`;
use the workspace or `kumonosu://source/<alias>/...` form.

### 6.2 Resource templates

| URI template | Payload |
| --- | --- |
| `kumonosu://concept/{id}` | `ShowResult` |
| `kumonosu://blob/{id}` | MCP `blob` content with the stored `media_type` |
| `kumonosu://graph/neighborhood/{id}` | `RelateResult` |
| `kumonosu://source/{source}/bundle/index` | `IndexEntry[]` from one source |
| `kumonosu://source/{source}/bundle/stats` | counts from one source |
| `kumonosu://source/{source}/concept/{id}` | `ShowResult` from one source |
| `kumonosu://source/{source}/blob/{id}` | MCP `blob` content from one source |
| `kumonosu://source/{source}/graph/neighborhood/{id}` | `RelateResult` from one source |

- URIs without a source segment target the primary `--bundle`; in workspace mode they resolve
  across active sources and fail when the target is ambiguous.
- Source segments must match a configured alias; unknown sources return `RESOURCE_NOT_FOUND`.
- `{id}` may contain slash-separated path segments and is URL-unescaped before lookup.
- Concept, graph and index resources are JSON text with `mimeType: application/json`. Blob
  resources return MCP `blob` content with the stored `media_type`; see
  [Generic Blob Assets](blob-assets.md).
- Resources never accept an arbitrary bundle path.
- Unknown resources return JSON-RPC `-32602` with data code `RESOURCE_NOT_FOUND`.
- Calls before initialize return `-32002 NOT_INITIALIZED`.

### 6.3 Methods

- `resources/list` returns `{"resources": [...]}`.
- `resources/templates/list` returns `{"resourceTemplates": [...]}`.
- `resources/read` takes `{"uri": "..."}` and returns `{"contents": [...]}`.
- `initialize` advertises `capabilities.resources`.

## 7. Transport and Protocol

### 7.1 Framing

- Stdio and TCP both use **one JSON-RPC 2.0 object per line** (newline-delimited JSON).
- Stdio reads stdin and writes stdout; diagnostics go to stderr.
- TCP accepts concurrent connections; each connection has its own initialize state.
- Default maximum frame size is **1 MiB**. Oversized frames return a parse error and close the
  connection.
- Stdio exits cleanly on EOF. TCP connections close on EOF or write failure.
- TLS termination is the responsibility of the operator/reverse proxy.

### 7.2 Methods

```text
initialize
notifications/initialized
tools/list
tools/call
ping
```

`initialize` request parameters:

```json
{
  "protocolVersion": "2025-06-18",
  "capabilities": {},
  "clientInfo": {"name": "test", "version": "1"},
  "_meta": {"token": "secret"}
}
```

`initialize` result:

```json
{
  "protocolVersion": "2025-06-18",
  "capabilities": {"tools": {}, "resources": {}},
  "serverInfo": {"name": "kumonosu", "version": "dev"}
}
```

- `notifications/initialized` emits no response.
- `tools/list` returns `{"tools": [...]}`. Each descriptor uses the MCP wire names `name`,
  `description` and `inputSchema` (camelCase) for its JSON Schema.
- `tools/call` takes `{"name": "<tool>", "arguments": {...}}`.
- Success result:

```json
{
  "content": [{"type": "text", "text": "<JSON result>"}],
  "structuredContent": {},
  "isError": false
}
```

- Tool failures use `isError: true` and `structuredContent: {"code": "...", "message": "..."}`.
- Unknown methods return JSON-RPC `-32601`; invalid parameters `-32602`; malformed JSON `-32700`.
- Calls before `initialize` return `-32002 NOT_INITIALIZED`.
- `ping` returns an empty result.

### 7.3 Authentication

- TCP default bind is `127.0.0.1:7331`.
- A token is required for any non-loopback bind.
- When a token is configured, `initialize._meta.token` must match using constant-time comparison.
- A missing/invalid token returns JSON-RPC `-32001` with data code `UNAUTHORIZED` and closes the
  connection.
- Stdio may also require a token if configured.

### 7.4 CLI

```sh
kumonosu mcp --bundle <path> [--db <file>] [--top-k-default 10] [--allow-sensitive] [--read-only]
kumonosu mcp --workspace <dir|file> --db <file> [--watch] [--stdio|--listen <addr>]
kumonosu mcp --bundle <path> [--source <alias=path> ...] --stdio
kumonosu mcp --bundle <path> --listen 127.0.0.1:7331 [--token <token>]
kumonosu mcp --bundle <path> --db <file> --watch
```

- `--stdio` and `--listen` are mutually exclusive.
- `--watch` requires `--db` and starts the polling watcher; the startup fails if the bundle is not
  indexed in that database.
- Non-loopback `--listen` without `--token` is a usage error.

## 8. Security

- Bind to `127.0.0.1` by default.
- Require a bearer token for any non-loopback bind.
- Constant-time token comparison.
- No arbitrary paths or shell commands. Inline SQLite writes are available through `kumonosu_store`
  on single-bundle servers by default and can be disabled with `--read-only`; Markdown files are
  never modified (see [Stored Knowledge](stored-knowledge.md)).
- Limit tool output size; `top_k` and `relate` depth are bounded.
- Log connection and tool metadata, never document bodies by default.
- Encrypted fields require `--allow-sensitive`; tokenized/hashed fields follow the privacy spec.
- Graceful shutdown on SIGINT/SIGTERM.

## 9. Roadmap

### M0 — Operations stabilization

- Implement `kumonosu audit`, `kumonosu relate` and `kumonosu explain`.
- Add contract types, operations, CLI and tests.
- Freeze the operation schemas used by MCP.

### M1 — MCP schema and in-process harness (implemented)

- Define tool descriptors and JSON schemas from operations.
- Build an in-process MCP request/response harness.
- Conformance tests for tool inputs/outputs.
- No network yet.

### M2 — Local stdio (implemented)

- `kumonosu mcp --stdio` for local single-client use.
- Reuse the same tool descriptors and error mapping.
- Useful for early agent integrations before TCP.

### M3 — TCP MCP server (implemented)

- `kumonosu mcp --bundle <path> --listen 127.0.0.1:7331 --token <token>`.
- Optional `--db` binding to persistent storage.
- Token auth, lifecycle, concurrency and reconnect tests.
- MCP client integration tests.
- Documentation for Claude/agent clients.

### M4 — Resources and operations polish

- Bundle/index/stats resources (implemented).
- Concept and graph-neighborhood resources (implemented).
- Frame-size limits (implemented).
- Request-rate limits, metrics/logging and packaging/service examples are deferred until after 1.0.

## 10. Testing

- Tool schema snapshots.
- In-process dispatch tests.
- Auth and non-loopback guard tests.
- MCP initialize/list-tools/call-tool tests.
- Concurrent calls with `-race`.
- Graceful shutdown and reconnect tests.
- Result equivalence with CLI operations.

## 11. Acceptance Criteria

- All tools return the same payloads as the CLI operations.
- Unknown tools and invalid inputs return structured MCP errors.
- A non-loopback bind without a token is refused.
- The server serves one bundle or workspace from persistent SQLite; single-bundle servers expose
  `kumonosu_store` by default with `--read-only` opt-out, while workspace and multi-source servers
  remain read-only.
- Conformance and race tests pass.

## Related Documents

- [Operations layer](../architecture/layers/operations.md)
- [CLI layer](../architecture/layers/cli-go.md)
- [Keyword + Fuzzy Search spec](keyword-fuzzy-search.md)
- [Storage & Sync](storage-and-sync.md)
- [Privacy & Extensions](../architecture/privacy-and-extensions.md)
- [Kumonosu Audit spec](kumonosu-audit.md)
- [Kumonosu Relate spec](kumonosu-relate.md)
- [Kumonosu Explain spec](kumonosu-explain.md)
- [ROADMAP](../ROADMAP.md)
