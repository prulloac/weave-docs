---
type: specification
title: "Mandatory SQLite Interface Migration"
description: "Breaking CLI, configuration, contract, MCP and documentation migration that removes the no-database mode and requires every knowledge surface to use physical SQLite."
tags:
  - "specification"
  - "migration"
  - "cli"
  - "config"
  - "contract"
  - "mcp"
status: draft
---

# Specification: Mandatory SQLite Interface Migration

## 1. Overview

This contract removes the user-facing and contract-level no-database mode after
[SQLite-Authoritative Persistence](sqlite-authoritative-persistence.md) makes SQLite the only query
backend. It defines the breaking CLI, configuration, contract, MCP and documentation changes and the
migration path for operators, scripts and CI.

The durable decision is
[ADR 0021](../architecture/adr/0021-sqlite-sole-persistence-layer.md). This is a pre-1.0 breaking
change under the roadmap's versioning policy; if 1.0.0 has already shipped when this lands, the
contract change requires `kumonosu.contract/v2` or `kumonosu.cli/v2`.

## 2. Goals and Non-Goals

### Goals

- Remove `--no-db`, `KUMONOSU_NO_DB`, config `no_db` and operation-layer `NoDB` with clear errors and
  migration guidance.
- Make MCP server startup consistently require a SQLite database with no in-memory fallback.
- Update help, completion, config output, schemas, goldens, tests and user-facing documentation.
- Provide a migration path for CI audit/validation workflows and MCP client configurations.

### Non-Goals

- Keeping a silent compatibility shim that changes `--no-db` semantics.
- Removing the parse cache (`cache`/`--no-cache`) or other unrelated configuration keys.
- Changing database path defaults or ADR 0002's `~/.kumonosu/index.db` invariant.
- Changing extension protocols, MCP transport/auth or workspace manifest format.
- Adding a second persistence backend or a permanent dual-mode test matrix.

## 3. Contracts

### 3.1 CLI flags and help

| Surface | Contract |
| --- | --- |
| `--no-db` | Removed from every command parser and help. Supplying it returns `INVALID_REQUEST`, exit `2`, with a migration message naming the replacement (use the configured/default SQLite database or `--db <file>`; ingest/sync first). It is never silently ignored. |
| `--db <file>` | Unchanged selector for the SQLite database. `--db` and `--no-db` mutual-exclusion validation is removed with the flag. |
| Command help | `kumonosu help`, `kumonosu help <command>`, `kumonosu --help` and completion scripts no longer advertise `--no-db` or transient in-memory parsing. |
| Exit/error contract | The removal error uses `INVALID_REQUEST`, exit `2`; other command exits and envelope shapes are unchanged. |
| Knowledge commands | `parse`, `graph`, `search`, `list`, `show`, `backlinks`, `path`, `relate`, `explain`, `audit`, `mv` and all existing SQLite-only commands follow the persistence spec; no command accepts a transient mode. |

### 3.2 Configuration and environment

| Surface | Contract |
| --- | --- |
| Config key `no_db` | Removed from the accepted key set and `kumonosu config show`, `get`, `paths` and `init` examples. If present in a loaded config file, startup fails with `CONFIG_INVALID`, exit `2`, naming `no_db` as removed and telling the operator to remove it and ingest/sync before reading. |
| `KUMONOSU_NO_DB` | Removed from the environment variable set. If set, startup fails with `CONFIG_INVALID`, exit `2`, naming the variable as removed. |
| Other keys | `db`, `cache`, `cache_dir`, `codec`, `search_mode`, `top_k`, `ingest_mode`, `timeout`, `enricher`, `rerank` keep their existing names, defaults and precedence. |
| `config show/get` | Output no longer includes a `no_db` entry; existing config paths/database/cache provenance shapes stay additive and unchanged otherwise. |

### 3.3 Contract and operations layer

- Remove `NoDB` from `OperationRequest` in the Go contract and `contract/v1` JSON schemas. All
  operation requests use the resolved database path.
- `openEngine`/`openFailure`/`resolveReadPath` no longer branch on `NoDB`; read/search/explain
  paths always use SQLite.
- Regenerate contract schemas, Go types if generated, goldens and schema baselines; run
  `go run ./cmd/schema-diff` and contract tests.
- Pre-1.0 contract policy allows this in-place break with release notes. If the product has reached
  1.0.0, introduce `kumonosu.contract/v2` (or the approved successor) and keep the v1 contract
  unchanged.
- Additive `INDEX_INCOMPLETE` from the persistence spec, if accepted, is recorded in the same
  contract/golden update.

### 3.4 MCP startup and behavior

| Mode | Contract |
| --- | --- |
| Bundle MCP | Requires a SQLite database. Resolution: explicit `--db` first; otherwise an explicitly configured `db` in the config file or `KUMONOSU_DB` if configured and `no_db` is absent. The built-in CLI default does not implicitly turn on MCP persistence. If none is configured, startup exits `2` with a message to pass `--db` or configure `db`. |
| Workspace MCP | Uses the manifest index unless `--db` overrides it, as today. The manifest must contain at least one source; empty workspace exits `2` as today. |
| `--watch` / `--read-only` / `--allow-write` | Bundle `--watch` still requires the explicit `--db` flag. `--read-only` disables default writes; deprecated `--allow-write` is a no-op; workspace/multi-source servers stay read-only. |
| Server implementation | No in-memory server mode, no `request.NoDB` assignment and no in-memory `sanitize` branch. All tool/resource requests are DB-backed. |
| Auth/sensitive behavior | Token/auth behavior and `--allow-sensitive` per-request decryption remain unchanged; `verify_keys` still reports `KEY_UNAVAILABLE` regardless of `--allow-sensitive`. |

### 3.5 Documentation, CI and release migration

- Update `kumonosu/README.md`, `kumonosu/docs/**`, BDD documents, CLI examples and MCP configuration
  examples to remove `--no-db` and show SQLite-backed workflows.
- Update the offline HTML manual sources in `kumonosu-docs/html-src/**` and rebuild generated HTML;
  remove no-DB caveats and document the single persistence model and database backup/export.
- CI examples using `kumonosu audit docs --no-db` or `kumonosu parse --no-db` must ingest/sync into a
  disposable or shared database first, then run the read/audit command against that database.
- Release notes must state the breaking removal, provide before/after command examples, explain
  MCP `--db`/config migration, note that `--no-db` now exits `2`, and mention inline/DB backup
  expectations.
- Existing installed binaries remain usable; no automatic database migration is triggered by a
  read. Schema migration/rebuild follows the persistence spec.

## Ownership

Product paths below are relative to the `kumonosu` repository. Documentation changes in `kumonosu-docs`
are controller-owned and serialized.

| Slice | Paths | Symbols | Notes |
| --- | --- | --- | --- |
| `contract` | `contract/**` | `OperationRequest`, JSON schemas, goldens | `serialized: land before cli-config; no other slice edits contract/**` |
| `cli-config` | `cmd/kumonosu/**` | flag/config/env parsing, help, completion, `mcp` startup policy, CLI/BDD harness tests | `serialized: depends on contract and SQLite-Authoritative Persistence` |
| `docs-ci` | `README.md`, `docs/**` | user guides, BDD descriptions and CI examples | `serialized: update after behavior lands; controller owns kumonosu-docs manual and internal docs` |

## Design

### 5.1 Removal order

1. Land the SQLite-authoritative read path and index completeness checks so no query depends on
   `NoDB`.
2. Remove `NoDB` from contract types/schemas/goldens and operation request construction.
3. Update CLI parsing, config loading, help, completion and MCP startup policy.
4. Update tests: remove `withInMemory` appending `--no-db`; create temporary SQLite fixtures with
   ingest-once setup; add explicit tests for rejected `--no-db`, `KUMONOSU_NO_DB` and `no_db`.
5. Update docs, CI recipes and release notes; rebuild the HTML manual and run all docs checks.

### 5.2 Error messages and migration ergonomics

Errors should be actionable, not just "unknown option":

```text
kumonosu: INVALID_REQUEST: --no-db was removed; Kumonosu always uses SQLite.
Run `kumonosu ingest <path> --db <file>` (or use the default database) before reading.
```

Config errors name the removed key/variable and instruct removal; they do not silently ignore a
file that says `no_db: true`, because ignoring it would unexpectedly create persistent state for an
operator who requested otherwise.

### 5.3 MCP migration

A bundle MCP config that previously omitted `--db` must add an explicit `--db` (and ensure the
bundle is ingested) or configure `db` in the config file/`KUMONOSU_DB`. A workspace MCP config
continues to use its manifest index. MCP clients that used in-memory reads to see unsynced edits
must run `kumonosu sync` or use `--watch`.

### 5.4 Release policy

The change is a breaking release. Pre-1.0, contract/v1 may evolve in place under ROADMAP §9 with
release notes; after 1.0.0 it requires contract v2. Do not ship a permanent hidden fallback or
accept `--no-db` as a no-op: an explicit error is the compatibility boundary.

## Testing

- CLI: `--no-db` on every formerly accepting command returns exit `2` with the migration error;
  help/completion/goldens contain no `--no-db`.
- Config/env: `no_db` in a config file and `KUMONOSU_NO_DB` set both fail `CONFIG_INVALID` exit `2`;
  `config show/get/paths/init` have no `no_db` entry; all other config tests remain green.
- Contract: schemas/Go types/goldens have no `NoDB`; `go run ./cmd/schema-diff` passes; contract
  tests and envelope schemas remain green.
- MCP: bundle server without `--db` and without configured `db` exits `2`; with `--db`/configured
  `db` all tools/resources work against SQLite; workspace mode uses manifest index; `--watch`
  constraints remain, default writes are controlled by `--read-only`; no in-memory path remains.
- Harness migration: `cmd/kumonosu/harness_test.go` creates temporary SQLite fixtures; every BDD
  command test runs against SQLite; suite runtime is measured and acceptable.
- Docs: all Markdown links, consistency, markdownlint and HTML build/check pass; examples run
  against a temp database; release notes contain migration commands.
- Full `go test -race ./...`, `go vet ./...`, `./scripts/verify.sh`, installer smoke and Wave 5
  benchmarks pass.

## Acceptance Criteria

1. `--no-db`, `KUMONOSU_NO_DB`, config `no_db` and contract `NoDB` are removed with explicit, tested
   errors and migration guidance.
2. MCP cannot start in-memory; bundle mode resolves a SQLite database or fails with exit `2`;
   workspace mode keeps using the manifest index.
3. Help, completion, config output, schemas, goldens, BDD and user-facing documentation describe
   only the SQLite-backed model.
4. CI/operator migration examples work against a temporary or shared SQLite database.
5. The full verification gate, race suite, docs checks and benchmarks pass.

## Open questions

- **M1 — release boundary:** confirm this ships as the next pre-1.0 breaking release with
  contract/v1 evolution, or wait and ship as 1.0/contract v2. Proposed: next pre-1.0 breaking
  release with explicit release notes.
- **M2 — MCP database resolution:** confirm bundle MCP may use explicitly configured `db`/`KUMONOSU_DB`
  (proposed) or must require literal `--db`. The built-in default stays inactive for MCP.
- **M3 — temporary dry-run database:** depends on persistence spec open question O1; if temporary
  SQLite is rejected, `--dry-run` requires an existing target database and the migration guide says
  so.

## Related Documents

- [ADR 0021: SQLite as the Sole Persistence Layer](../architecture/adr/0021-sqlite-sole-persistence-layer.md)
- [SQLite-Authoritative Persistence](sqlite-authoritative-persistence.md)
- [In-Memory Read Cache](in-memory-read-cache.md)
- [Configuration](configuration.md)
- [MCP Server](mcp-server.md)
- [Stored Knowledge](stored-knowledge.md)
- [ROADMAP](../ROADMAP.md)
