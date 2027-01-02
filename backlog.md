# Kumonosu Backlog

Tracked work queue for the Kumonosu vision: "To kumonosu flat files into a living universe of knowledge."

**Every tier below ships in the current release line except rows marked `stretch`.** Persistence,
privacy, extensions and MCP are part of the platform, not a later version; the tiers and waves are
internal delivery order.

Status legend:

- `backlog` — not started
- `in-progress` — actively worked
- `red` — tests written, failing (BDD/TDD phase)
- `green` — tests passing
- `review` — implemented; awaiting closure after >=5 distinct real-service E2E tests, no bugs and the use case met (no PR required)
- `done` — merged and review closed
- `stretch` — post-1.0; tracked but not a 0.7 gate

Pipeline phase legend (per SDD -> BDD -> TDD):

- `-` — not applicable / not started
- `x` — complete

## Top Priority Gaps (2026-12-18)

Audit findings from 2026-12-18. These are the highest-priority cleanup and verification items; the
owner confirmed closure of merged and shipped tier rows, so the rows below are `done` where complete
and the two partial gaps are now resolved.

| Pri | Gap | Evidence | Acceptance / next action | Status |
| --- | --- | --- | --- | --- |
| P0 | Canonicalize extension-data workspace paths before containment checks | `engine/extensions/data.go` compares unresolved `filesDir` against resolved `realFilesDir`; on macOS `/var/...` vs `/private/var/...` rejects valid workspaces and breaks extension data import, cache file-exclusion, export and MCP data tests | Resolve both compared paths before `filepath.Rel`; add a symlinked temp-root regression test; verify with `TMPDIR=/var/...` on macOS | Resolved in `kumonosu` `cc8e2d0`; full `go test ./...` passes |
| P1 | Reconcile backlog pipeline states with shipped and merged work | 37 `review` and 49 `green` rows against 58 roadmap `shipped` rows; no open PRs; merged features still used pipeline states instead of `done` | Owner closes merged `review`/`green` rows as `done` or supplies a supported closure rule; keep row text aligned with shipped versions (snapshot-diff checkbox, v0.11 release text and stale pending-review text corrected in this pass) | Resolved: row text/contradictions fixed and owner closed all merged/shipped rows to `done` on 2026-12-18 |
| P1 | Correct schema-version documentation to v11 | `storage/sqlite/schema.go:9` has `schemaVersion = 11`; the backlog Drift Analysis says 10 and `specs/storage-and-sync.md:352` says the current schema is 8; `specs/workspace.md` stops at v10 | Document the v10 to v11 tokenizer migration and update backlog, specs and architecture references; add a drift check if feasible | Resolved in `kumonosu-docs` `c9e6a15` and `126cd89`; consistency, link and Markdown checks pass |
| P1 | Make timeout tests deterministic across platforms | 100ms fixtures fail on this macOS host in `engine/extensions/extensions_test.go:99`, `engine/extensions/check_test.go:189`, `engine/codecs/check_test.go:190` and `cmd/kumonosu/source_diff_bdd_test.go:194`; full `go test ./...` reports 13 failing top-level tests, partly from this and the P0 path bug | Increase or tune the timeout, or synchronize fixture startup so failed and exit paths do not race the timeout; confirm the full suite on macOS and CI | Resolved in `kumonosu` `04e0216`; full `go test ./...` passes |
| P2 | Align shipped spec maturity statuses | `specs/search-field-filters.md:9` and `specs/graph-export.md:9` remain `status: draft` while roadmap #48/#49 and backlog say shipped or implemented | Update spec frontmatter through the spec workflow and refresh `specs/README.md` if needed | Resolved in `kumonosu-docs` `126cd89` |
| P2 | Complete architecture and register cleanup | `architecture/index.md:138` still contains `## Milestones` despite the Tier 13 architecture cleanup row; roadmap says #43 and #44 are shipped while their Tier 11 and Tier 12 rows are `review`, and the register/backlog reconciliation row remains open | Remove or link the milestone state and reconcile register and tier statuses with the delivery vocabulary rule | Resolved: removed `## Milestones`, updated the schema reference in `126cd89`, and owner closed #43/#44 tier rows to `done` on 2026-12-18 |
| P3 | Clarify partial optimization-program progress | The Tier 7 optimization row marks the whole program `stretch`, while many optimization cross-cutting items and benchmarks are already complete | Split completed optimization work from remaining stretch items and update the roadmap and backlog wording | Resolved in the Tier 7 note, `ROADMAP.md` Wave 8 and the Stretch capability row |

## Previous Session Queue (2026-11-23)

Historical queue carried from the 2026-11-23 session; states below record that session. The Top
Priority Gaps section above is the current queue. Each item names its owner or blocker so no work is
resumed from memory. The owner answered the decision questions on 2026-11-22; the answers below are
binding for the drafts that follow.

| Item | State | Next action |
| --- | --- | --- |
| `kumonosu extensions check` (extension IPC §2.8) | shipped in v0.11.0 | BDD and engine tests are green; codec §13 and the descriptor minimum are included. |
| Tier 12 hardcoded writer removal | closed 2026-11-22 | No non-test `_code`/`_sources` writer literals remain; namespaces are extension-declared. |
| Role descriptor registry (ADR 0013) | done | The role table, `roles` key, descriptor-driven checks and the shared runtime invocation path are implemented; all existing suites pass unchanged. |
| Trust gate | done | ADR 0015 and spec §2.11. Per-user hash-pinned `~/.kumonosu/trust.yaml`, `extensions trust`, `untrust` and `trusted`, `EXTENSION_UNTRUSTED` enforcement, PATH exclusions and the auto-discovery skip. BDD and unit tests are green; targets 0.13. |
| Batched envelopes | done | Spec §2.2.1. Generic `batch_request`/`batch_response`, enrichment batching in chunks of 128, per-item fallback, one timeout per batch and the `batch` conformance check. |
| Parallel invocations | done | ADR 0016 and spec §2.2.2. `--extension-parallelism N` (1..8) overlaps batch chunks and per-document enrichment; results and warnings merge in input order. |
| Snapshot diff | shipped in v0.12.0 | Generic source `diff` plus `kumonosu source diff` in core and the `kumonosu-git` provider; BDD, unit and end-to-end tests are green. |
| Pluggable tokenizer role | done | ADR 0018 and `tokenizer.md`. Role selection, index identity with rebuild enforcement, keyword and BM25 terms, query expansions, privacy, protocol and timeout errors are green. |
| Per-type frontmatter schemas | done | ADR 0020 and `per-type-schemas.md`. `.kumonosu/types` loading, strict/permissive ingest, audit parity, local refs and both schema error codes are green. |
| SARIF audit output | done | `kumonosu audit --format sarif` maps findings to SARIF 2.1.0, keeps `--fail-on` exit codes, sorts deterministically and writes `--out` atomically. |
| `kumonosu mv` with link rewriting | done | ADR 0019 and `document-move.md`. Moves one document, rewrites relative links, images, reference definitions and `related` ids, updates the index in one transaction, refuses an existing destination and supports `--dry-run`. |
| Enrichment caching fingerprint | done | `enrichment-caching.md`. Cache key uses name, version, optional `cache_key` and the exact request; reuse skips the extension, `--force` bypasses, file-producing results are never reused. |
| Draft specs 48–52 | shipped / implemented | Field filters, graph export, SARIF, enrichment caching and the authoring guide are implemented. |
| `kumonosu extensions install` (§2.10) | stays a proposal | No install step; requirement refusal stays at selection. |
| ADR errata rule | adopted | STYLE.md now defines dated `## Errata` and `## Amendment` sections; decision text is never rewritten. |
| Publish the 0.12 line | done 2026-11-22 | Pushed `kumonosu` v0.12.0 (`987eba6`) and `kumonosu-git` v0.12.0 (`70e3777`). Release workflows ran, checksums and versions were verified, and both releases were published. |
| Publish the 0.11 line | done 2026-11-22 | Pushed `kumonosu` v0.11.0 (retagged at HEAD), `kumonosu-ai` v0.9.0, `kumonosu-git` v0.11.0 and `kumonosu-code` v0.11.0, plus main branches and `kumonosu-docs`. |

## Tier 1 — Foundation

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| OKF Bundle Parser | [okf-bundle-parser.md](specs/okf-bundle-parser.md) | [#1](https://github.com/prulloac/kumonosu/pull/1) | x | x | x | done |

## Tier 2 — Engine

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Node Graph Engine | [node-graph-engine.md](specs/node-graph-engine.md) | - | x | x | x | done |
| Keyword + Fuzzy Search (core v1) | [keyword-fuzzy-search.md](specs/keyword-fuzzy-search.md) | - | x | x | x | done |
| Kumonosu CLI Search & Navigate | [keyword-fuzzy-search.md](specs/keyword-fuzzy-search.md) | - | x | x | x | done |

## Tier 3 — Search core

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Mandatory keywords, fuzzy scoring, hybrid top-K and calibration | [keyword-fuzzy-search.md](specs/keyword-fuzzy-search.md) | - | x | x | x | done |
| Remove `find`; add `kumonosu search` | [keyword-fuzzy-search.md](specs/keyword-fuzzy-search.md) | - | x | x | x | done |
| Calibration corpus and ranking baselines | [keyword-fuzzy-search.md](specs/keyword-fuzzy-search.md) | - | x | x | x | done |
| `kumonosu audit` bundle quality gate | [kumonosu-audit.md](specs/kumonosu-audit.md) | - | x | x | x | done |
| `kumonosu relate` graph neighborhood | [kumonosu-relate.md](specs/kumonosu-relate.md) | - | x | x | x | done |
| `kumonosu explain` ranking breakdown | [kumonosu-explain.md](specs/kumonosu-explain.md) | - | x | x | x | done |
| Introspection contract types (audit/relate/explain) | [kumonosu-audit.md](specs/kumonosu-audit.md) | - | x | x | x | done |

## Tier 4 — Portability

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Go engine + CLI base | [architecture/index.md](architecture/index.md) | - | x | - | - | done |
| Roadmap: current capabilities and 0.7 scope | [ROADMAP.md](ROADMAP.md) | - | x | - | - | done |

## Tier 5 — 0.7 Platform

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Persistent SQLite storage | [storage-and-sync.md](specs/storage-and-sync.md) | - | x | x | x | done |
| Incremental sync | [storage-and-sync.md](specs/storage-and-sync.md) | - | x | x | x | done |
| Watch mode | [watch-mode.md](specs/watch-mode.md) | - | x | x | x | done |
| Watch event delivery (`fsnotify`) | [watch-mode.md](specs/watch-mode.md) | - | x | x | x | done |
| Permissive Markdown ingestion | [permissive-ingestion.md](specs/permissive-ingestion.md) | - | x | x | x | done |
| BM25 lexical ranking | [bm25-ranking.md](specs/bm25-ranking.md) | - | x | x | x | done |
| BM25 calibration | [bm25-ranking.md](specs/bm25-ranking.md) | - | x | x | x | done |
| BM25 explain evidence | [bm25-ranking.md](specs/bm25-ranking.md) | - | x | x | x | done |
| Memory/body compression | [compression.md](specs/compression.md) | - | x | x | x | done |
| Privacy directives | [privacy-directives.md](specs/privacy-directives.md) | - | x | x | x | done |
| External crypto providers | [external-crypto-providers.md](specs/external-crypto-providers.md) | - | x | x | x | done |
| Extension subprocess IPC | [extension-ipc.md](specs/extension-ipc.md) | - | x | x | x | done |
| Enrichment extension | [extension-ipc.md](specs/extension-ipc.md) | - | x | x | x | done |
| Rerank extension | [extension-ipc.md](specs/extension-ipc.md) | - | x | x | x | done |
| Extension list short output | [extension-ipc.md](specs/extension-ipc.md) | - | x | x | x | done |
| AI enrichment/reranking plugin | [kumonosu-ai-plugin.md](specs/kumonosu-ai-plugin.md) | - | x | x | x | done |

## Tier 6 — MCP

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| MCP in-memory over operations | [mcp-server.md](specs/mcp-server.md) | - | x | x | x | done |
| MCP persistent binding | [mcp-server.md](specs/mcp-server.md) | - | x | x | x | done |
| MCP watch reload | [watch-mode.md](specs/watch-mode.md), [mcp-server.md](specs/mcp-server.md) | - | x | x | x | done |
| MCP stdio/TCP transport | [mcp-server.md](specs/mcp-server.md) | - | x | x | x | done |
| MCP resources | [mcp-server.md](specs/mcp-server.md) | - | x | x | x | done |
| Sensitive MCP access policies | [mcp-sensitive.md](specs/mcp-sensitive.md) | - | x | x | x | done |
| MCP multiple sources | [multi-bundle.md](specs/multi-bundle.md) | - | x | x | x | done |

## Tier 7 — Delivery, portability and quality

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Release automation | [release-automation.md](specs/release-automation.md) | - | x | x | x | done |
| User-level installers | [release-automation.md](specs/release-automation.md) | - | x | - | x | done |
| Bundle export (raw/encrypted) | [bundle-export.md](specs/bundle-export.md) | - | x | x | x | done |
| Multiple bundle sources | [multi-bundle.md](specs/multi-bundle.md) | - | x | x | x | done |
| Performance and maintainability | [optimization.md](specs/optimization.md) | - | x | x | x | done |
| Global configuration | [configuration.md](specs/configuration.md) | - | x | x | x | done |
| Release readiness (regression, smoke, docs) | [release-readiness.md](specs/release-readiness.md) | - | x | x | x | done |
| Pluggable scoring | [extension-scoring.md](specs/extension-scoring.md) | [#17](https://github.com/prulloac/kumonosu/pull/17) | x | x | x | done |
| Extension data API | [extension-data.md](specs/extension-data.md) | [#15](https://github.com/prulloac/kumonosu/pull/15) | x | x | x | done |
| kumonosu-ai extraction and IPC conformance | [ADR 0003](architecture/adr/0003-extension-protocol-ownership-and-kumonosu-ai-extraction.md), [kumonosu-ai-plugin.md](specs/kumonosu-ai-plugin.md) | - | x | x | x | done |
| AI vision and embeddings | [kumonosu-ai-plugin.md](specs/kumonosu-ai-plugin.md) | - | x | x | x | done |
| Generic blob assets | [blob-assets.md](specs/blob-assets.md) | - | x | x | x | done |
| Image knowledge extension | [kumonosu-image.md](specs/kumonosu-image.md) | - | x | x | x | done |
| Embeddings and semantic search | [embeddings.md](specs/embeddings.md) | - | x | x | x | done |
| Codec extensions | [codec-extensions.md](specs/codec-extensions.md) | - | x | x | x | done |

Optimization program: O1 maintainability, O2 UX, O3 benchmarks, O6 continuous performance gate, the
O4 slices including zstd codec pooling (C5) and security key-file caching (C8), and the Wave 5
budget closures (fuzzy/explain latency, index memory and O5 space tuning) are delivered in
`specs/optimization.md`; the row is `done` and all measured budgets pass.

User-level installers: `v0.7.0` published for `kumonosu`, `kumonosu-ai`, `kumonosu-codec-lz4`, `kumonosu-image`
and `kumonosu-skills`; Unix and PowerShell installers verified against the release assets.

ADR 0003 is accepted. `kumonosu-ai` is standalone in `prulloac/kumonosu-ai`; `cmd/kumonosu-ai` is removed
from `kumonosu`, and conformance tests cover both sides. The `v0.7.0` release is published.

Media and embeddings: ADR 0004/0005/0006 are accepted and the specs/BDD are approved (2026-11-03).
`kumonosu-ai` vision/embeddings are green. Core schema v7, blob ingestion/retrieval, codec extensions
and the embedding ingest/search/audit/list/rebuild/drop path are implemented and covered by tests.
`kumonosu-codec-lz4` and `kumonosu-image` exist as standalone extension repositories with installers, CI
and release workflows. `kumonosu`, `kumonosu-ai`, `kumonosu-codec-lz4`, `kumonosu-image` and `kumonosu-skills`
v0.7.0 are published; see [release-checklist.md](release-checklist.md).

`v0.8.0` is published for `kumonosu`, `kumonosu-ai`, `kumonosu-code`, `kumonosu-codec-lz4`, `kumonosu-image` and
`kumonosu-skills`, including the code knowledge feature. See
[release-checklist.md](release-checklist.md).

0.7 pluggable scoring: spec and BDD approved; search and explain CLI slices merged in PR #17.
0.7 extension data: spec and BDD approved; E1 (manifest, schema v6 and
transactional import), E2 (CLI list/get/gc), E3 (show refs, MCP blob
resources) and E4 (raw export, encrypted-export policy) are merged in PR #15 and released in
v0.7.0.

## Tier 8 — Workspace and sources

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Workspace and source registry | [workspace.md](specs/workspace.md) | - | x | x | x | done |

Workspace and sources: ADR 0007 and the
[Workspace and Source Registry specification](specs/workspace.md) are accepted (2026-11-06). The
schema v8 registry, `kumonosu workspace`/`kumonosu source` commands, `ingest|rebuild|sync --workspace`,
`kumonosu mcp --workspace` with the `kumonosu://workspace/sources` resource (legacy `kumonosu_sources` alias), runtime re-reconciliation and the
single-writer index lock are implemented, merged on `main` and released in v0.7.0.

## Tier 9 — Stability and community

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| 1.0 stability gate and issue policy | [stability-gate.md](specs/stability-gate.md) | - | x | - | - | done |

Gate: 1.0.0 opens after 30 consecutive days without a declared defect and without a new minor or
patch release, with no open `confirmed-defect` issue in `prulloac/kumonosu`. The current window started
on 2026-12-31, the date `v0.15.0` was tagged; the earliest 1.0.0 date is 2027-01-30. Only
`prulloac/kumonosu` accepts issues; the other repositories are closed and link here.

## Tier 10 — Code knowledge

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Code knowledge extension | [kumonosu-code.md](specs/kumonosu-code.md) | - | x | x | x | done |

Specification is stable. Slices C1-C5 are implemented and released in v0.8.0: core protocol and
graph relations, eleven-language parsing, cross-file relations, optional symbols and external
documents, traversal, raw export manifests, ignore rules and resource limits. Target: 0.8 / P1.

## Tier 11 — Git sources

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Git source provider | [kumonosu-git.md](specs/kumonosu-git.md) | - | x | x | x | done |
| Source snapshot diff | [source-diff.md](specs/source-diff.md) | - | x | x | x | done |

Stable specification. G1–G6 and the G2b/G2c/G5a/G6a follow-ups are implemented: `kumonosu.source/v1`,
manifest source-provider role, schema v9 provenance, stable worktrees, remote fetch with bare
mirrors and offline cache reuse, `_repo` documents, `contains` edges, read-only MCP provenance,
snapshot limits, explicit cache GC, submodule/LFS opt-ins, manifest-backed `Project` /
`ExternalPackage` nodes with `depends_on` edges, opt-in `Commit` history with `parent_of` edges and
deterministic host URLs. The P2 release, integration CI, BDD coverage and schema/`contains`
documentation items are also complete. Released in `kumonosu v0.9.0` and `kumonosu-git v0.9.0`.

Register #43 is shipped in `kumonosu-git` v0.9.0. Snapshot diff (register #57) is implemented and
shipped in `kumonosu` v0.12.0 and `kumonosu-git` v0.12.0; the owner closed the merged rows to `done`.

### Git source follow-ups

Open items are listed first; completed items follow under **Done**. Add new items above the Done list
and re-prioritize them when needed.

**Done**

- [x] Snapshot diff: `kumonosu-git` compares two revisions (refs or commit-pinned snapshots) and reports
  added, removed and changed documents, with changed relations and frontmatter fields. Core renders
  the declared `source_diff_request`/`source_diff_response` output through `kumonosu source diff` and
  contains no git logic; `kumonosu-git` declares the `diff` capability.
- [x] Source-provider contract, manifest role and stable source IDs.
- [x] Local `kumonosu-git` provider with stable worktrees and commit pinning.
- [x] CLI `--git`, `--ref` and `--worktree` local ingestion.
- [x] `_repo` repository document and `contains` edges.
- [x] Schema v9 source registry columns.
- [x] Original path/URI to snapshot read mapping.
- [x] Source-provider warning propagation into ingest and sync reports.
- [x] README frontmatter description extraction.
- [x] `kumonosu.source/v1` request and provider capability validation.
- [x] Synthetic `_repo` export under `_sources/repositories.json`.
- [x] Workspace `git:` / `ref:` object sources, `source add --git` and workspace-scoped source IDs.
- [x] Git provenance persistence and `source list/show` provider, URI, ref and commit output.
- [x] Permissive provider failures degrade only the failed source and preserve its previous snapshot.
- [x] Remote git fetch for HTTPS, SSH, SCP-like and `file://` URIs, shallow depth hints and offline
  cached-commit reuse.
- [x] Documented the system `git` backend; pure-Go `go-git` remains deferred.
- [x] MCP `kumonosu://workspace/sources` (and legacy `kumonosu_sources` alias) serves snapshot paths plus provider, URI,
  ref and commit provenance without fetching.
- [x] Snapshot size, file, project and file-count limits with safe failure before the worktree swap.
- [x] Explicit `kumonosu-git gc` for stale staging trees, incomplete source caches and mirror pruning.
- [x] Submodule and Git LFS opt-ins with archive-safe defaults and `.git` stripping.
- [x] `kumonosu-git` tag-driven release workflow, six static archives, checksums, draft release and
  user-level installers.
- [x] Cross-repository integration CI that builds real `kumonosu` and `kumonosu-git` binaries and ingests a
  git source through the workspace flow.
- [x] BDD coverage for remote, workspace, MCP, degraded, auth, security, tags, unknown refs, no-op
  reuse and unsafe paths.
- [x] `contains` documented consistently in the graph specification, architecture layers and ADRs.
- [x] Workspace and storage documentation updated for schema v9 and git provenance.
- [x] G5 manifest discovery: `go.mod`, `package.json`, `Cargo.toml` and `pyproject.toml`.
- [x] `_project` / `_project/<path>` monorepo nodes, `_package/<ecosystem>/<slug>` external package
  nodes and `depends_on` edges with aggregated versions and scopes.
- [x] Manifest description fallback for repositories without a README description.
- [x] G6 opt-in bounded commit history with `Commit` nodes and `parent_of` edges.
- [x] Deterministic `host_kind`, `web_url` and `commit_url` enrichment for GitHub, GitLab,
  Bitbucket and generic remotes without hosting API calls.
- [x] Tagged and published `kumonosu v0.9.0` and `kumonosu-git v0.9.0` with verified archives and checksums.

## Tier 12 — Extension boundaries

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Generic extension output boundary | [extension-output-boundary.md](specs/extension-output-boundary.md) | - | x | x | x | done |

ADR 0012 is accepted and the spec is stable. The generic boundary is implemented end to end;
descriptor-capable `kumonosu-git` and `kumonosu-code` are required. Minimum supported line:
`kumonosu >= 0.11.0`, `kumonosu-git >= 0.11.0`, `kumonosu-code >= 0.11.0`.

### Extension boundary follow-ups

- [x] Accept ADR 0012 and approve the generic extension output boundary spec.
- [x] Write BDD scenarios and link the planned executable coverage.
- [x] Approve the BDD scenarios before writing failing tests.
- [x] Add manifest declarations for document namespaces, artifact namespaces and relation kinds.
- [x] Add generic synthetic document, relation, artifact and source-metadata types.
- [x] Add namespace, relation-kind, path, size and duplicate validation.
- [x] Add the generic source output path and keep the legacy source/project adapters.
- [x] Replace typed source options with opaque `provider_options`; keep CLI flags and typed fields
  as migration sugar.
- [x] Make MCP source provenance expose the generic metadata map.
- [x] Add conformance fixtures proving a non-git provider can add documents and relation kinds.
- [x] Let project analyzers declare document types and content kinds.
- [x] Persist and export generic artifacts; keep the hardcoded `_code`/`_sources` writers during
  migration.
- [x] Move default relation policy into persisted active-extension declarations; reads append them to
  core defaults.
- [x] Remove the hardcoded `_code`/`_sources` writers after extension producers migrate. Verified
  (2026-11-22): no non-test writer literals remain; the namespaces are declared by `kumonosu-code` and
  `kumonosu-git` and the remaining references are export-layout tests. Closed by the owner.
- [x] Migrate `kumonosu-git` to descriptors, namespaces, artifacts and `source_metadata`.
- [x] Collect project-analyzer artifacts through the generic storage path.
- [x] Migrate `kumonosu-code` document types and `_code` export to generic descriptors and artifacts.
- [x] Add cross-repository `kumonosu-code` integration for declared types and `_code` artifacts.
- [x] Remove hardcoded `_repo`/`_project`/`_package`/`_commit`/`Code*`/`_code` branches after migration.
- [x] Remove legacy adapters after every first-party conformance and parity suite passes.
- [x] Require descriptor-capable `kumonosu-git`/`kumonosu-code` and record the minimum extension line.

## Tier 13 — Documentation integrity

Drift found in the documentation audit. Each row fixes one inconsistency or gap. Items that change a
spec or an accepted ADR need the usual approval before any `kumonosu` work starts.

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Product version source and cross-document version lint: the git tag is the source (`release.yml` injects it into `kumonosu version`); code stores no version | [ROADMAP.md](ROADMAP.md) | - | - | - | - | done |
| Reconcile the version narrative (ROADMAP headings, backlog "0.7 includes every tier", architecture key decisions); ADR 0009 title stays, since ADRs are immutable | [ROADMAP.md](ROADMAP.md) | - | - | - | - | done |
| Workspace registry schema version: code has v8 (registry), v9 (provider columns), v10 (extension tables) and v11 (tokenizer metadata); corrected in the specs and architecture index | [storage-and-sync.md](specs/storage-and-sync.md) | - | - | - | - | done |
| Remove delivery status, milestones and "work after" text from the architecture index; link the roadmap | [architecture/index.md](architecture/index.md) | - | - | - | - | done |
| Reconcile Feature Register and backlog status for #42, #43 and #44 and their tier rows | [ROADMAP.md](ROADMAP.md) | - | - | - | - | done |
| Add a Feature Register row for keyword and fuzzy search, or record the foundation exception in one place | [keyword-fuzzy-search.md](specs/keyword-fuzzy-search.md) | - | - | - | - | done |
| Fix the contradiction in the git follow-ups: the hardcoded `_code`/`_sources` writer item is unchecked while the branch-removal item is checked | [backlog.md](backlog.md) | - | - | - | - | done |
| Replace the duplicated enrichment payloads in the privacy and extensions architecture with a link to the IPC spec | [privacy-and-extensions.md](architecture/privacy-and-extensions.md) | - | - | - | - | done |
| Remove phase-history wording from the extension IPC spec ("This slice", description) | [extension-ipc.md](specs/extension-ipc.md) | - | - | - | - | done |
| Correct the ROADMAP §2 hybrid row to BM25 + fuzzy for persistent search | [ROADMAP.md](ROADMAP.md) | - | - | - | - | done |
| Confirm the ADR 0002 "v1.0 database location" wording and the policy for fixing typos in accepted ADRs | [ADR 0002](architecture/adr/0002-config-paths-and-db-location.md) | - | - | - | - | done |
| Extend docs checks to cross-validate spec frontmatter, the specs index, the register and the backlog, not only reachability | [STYLE.md](STYLE.md) | - | - | - | - | done |
| Release the 0.11.0 extension line: `kumonosu`, `kumonosu-git` and `kumonosu-code` are tagged and published at `v0.11.0`; manifests declare `version` and `requires kumonosu >= 0.11.0`, recorded in [release-checklist.md](release-checklist.md) | [extension-output-boundary.md](specs/extension-output-boundary.md) | - | - | - | - | done |

## Tier 14 — Extension ergonomics

Makes extension authoring and operation practical without core changes to first-party extensions.

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| **URGENT, resolve ASAP:** selection refusal for `requires` (extension IPC §2.9, ADR 0014). Implemented in `kumonosu` for enrichment, embedding, semantic search, reranking, scoring, project analysis, the `git` source provider and `embed --with-embedder`: manifest fields, `EXTENSION_REQUIREMENT_UNMET` (exit `1`), and BDD tests (`docs/bdd/extension-requirements.md`). Shipped in `kumonosu` v0.11.0 | [extension-ipc.md](specs/extension-ipc.md) | - | x | x | x | done |
| **URGENT, resolve ASAP:** crypto provider selection (`crypto-<name>`) refuses unmet `requires` and never falls back to the local provider. Implemented in `kumonosu` with a unit test; BDD approved in `docs/bdd/extension-requirements.md`. Shipped in `kumonosu` v0.11.0 | [external-crypto-providers.md](specs/external-crypto-providers.md) | - | x | x | x | done |
| Canonical goldens for scorer, embedder, project analysis and source request and response envelopes, with schema definitions and an additive baseline (`kumonosu` repo, `contract/v1`). The `kumonosu-ai` mirror is synced with `scripts/sync-fixtures.sh` | [extension-ipc.md](specs/extension-ipc.md) | - | - | - | - | done |
| Codec conformance check (`kumonosu extensions check codec-<name>`): spec §13, implemented with manifest, requirements, compress, determinism and round-trip checks | [codec-extensions.md](specs/codec-extensions.md) | - | x | x | x | done |
| Codec selection (`--codec <name>`) refuses unmet `requires` with `EXTENSION_REQUIREMENT_UNMET`. Accepted limitation: development-build warnings are dropped on storage body paths, which have no warning sink. Shipped in `kumonosu` v0.11.0 | [codec-extensions.md](specs/codec-extensions.md) | - | - | - | - | done |
| `kumonosu extensions check <name>`: validate the manifest and run canned protocol requests (spec §2.8; BDD and implementation green; `roles` covers enrichment, project, source, rerank, scorer, embedder and tokenizer) | [extension-ipc.md](specs/extension-ipc.md) | - | x | x | x | done |
| `kumonosu extensions new --role <role> <name>`: scaffold an executable, manifest and fixtures. Implemented in `kumonosu` with embedded canonical fixtures and conformance tests | [extension-ipc.md](specs/extension-ipc.md) | - | x | x | x | done |
| Batched request and response envelopes for enrichment, keeping the single-item form. Implemented: generic `batch_request`/`batch_response`, max 128, per-item errors, conformance check | [extension-ipc.md](specs/extension-ipc.md) | - | x | x | x | done |
| Bounded parallel extension invocations with deterministic result order (replaces the sequential rule). Implemented: `--extension-parallelism`, 1..8, batch and per-document overlap, ordered merge | [extension-ipc.md](specs/extension-ipc.md) | - | x | x | x | done |
| Role descriptor table and descriptor-driven conformance checks in `engine/extensions`. `roles` declarations and all seven role checks share one table; ADR 0013 accepted | [ADR 0013](architecture/adr/0013-role-descriptor-registry.md) | - | x | x | x | done |
| Runtime extension invocation behind the role descriptors, one role at a time, with identical observable output. All seven roles share `invokeRole`; ADR 0013 accepted | [ADR 0013](architecture/adr/0013-role-descriptor-registry.md) | - | - | x | x | done |
| Trust gate for bundle-local `.kumonosu/bin` extensions: per-user, hash-pinned allowlist; skip unless explicit. ADR 0015 accepted, spec §2.11 implemented with BDD and unit tests | [extension-ipc.md](specs/extension-ipc.md) | - | x | x | x | done |
| Protocol version negotiation: refuse extensions with unmet `requires` at selection (explicit error, no silent fallback). Implemented in `kumonosu` for every role; spec §2.9 stable and ADR 0014 accepted. A declared per-extension protocol range remains a future addition | [extension-ipc.md](specs/extension-ipc.md) | - | x | x | x | done |
| Descriptor-role minimum version: core refuses a source provider or project analyzer whose manifest has no `version` or is below the 0.11.0 line, closing the gap where `kumonosu-git` v0.9.0 and `kumonosu-code` v0.8.0 could still run. Spec §2.9 and ADR 0014 carry the dated amendment | [extension-ipc.md](specs/extension-ipc.md) | - | x | x | x | done |
| Proposal: `kumonosu extensions install <name>` with the staging and requirement checks in §2.10; not scheduled, and whether refusal applies at install is an open decision | [extension-ipc.md](specs/extension-ipc.md) | - | - | - | - | backlog |
| Extension authoring guide for third-party developers in `docs/guides/extension-authoring.md`. Covers the manifest, transport, roles, requirements, conformance, a worked shell enricher, testing and release | [extension-authoring.md](specs/extension-authoring.md) | - | x | - | - | done |

## Tier 15 — Core features

Proposed core capabilities. Each needs a spec before work starts and a register row when promoted to
the roadmap. Git-specific capabilities such as snapshot diff belong to `kumonosu-git` (Tier 11).

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Per-type frontmatter schemas in `.kumonosu/types/<type>.schema.json`, checked by ingest and `kumonosu audit`. Implemented with strict/permissive parity and local refs | [per-type-schemas.md](specs/per-type-schemas.md) | - | x | x | x | done |
| `kumonosu mv` with inbound link rewriting and `--dry-run`. Implemented with index rollback | [document-move.md](specs/document-move.md) | - | x | x | x | done |
| Field filters in `kumonosu search` (for example `--where type:adr`), applied before top-K in every mode | [search-field-filters.md](specs/search-field-filters.md) | - | x | x | x | done |
| Graph export formats: `graph --format dot`, `mermaid` and `graphml` | [graph-export.md](specs/graph-export.md) | - | x | x | x | done |
| SARIF output for `kumonosu audit` to surface gate failures in code-scanning UIs. Implemented with deterministic mapping and `--out` | [sarif-output.md](specs/sarif-output.md) | - | x | x | x | done |
| Enrichment caching by content hash, with `--force` to bypass and an optional manifest `cache_key`. Implemented with file-producing responses excluded | [enrichment-caching.md](specs/enrichment-caching.md) | - | x | x | x | done |
| Pluggable tokenizer role for stemming and query expansions; the index records the tokenizer identity. Implemented for SQLite-backed indexes | [tokenizer.md](specs/tokenizer.md) | - | x | x | x | done |
| Stored knowledge writes: direct CLI/MCP writes of structured Markdown knowledge into persistent SQLite without source files, deterministic/explicit IDs, default MCP write tool with read-only opt-out and OKF export. Implemented in `kumonosu` with inline origin (schema v12; current schema v15), CLI `store`, default `kumonosu_store`, and raw/encrypted export | [stored-knowledge.md](specs/stored-knowledge.md) | - | x | x | x | done |

## Tier 16 — SQLite-only persistence

Planned architectural consolidation after owner acceptance of ADR 0021 and ADR 0022: SQLite is
the only persistence and query layer; in-memory structures are limited to a cache and write-build
pipeline. Specs are drafts; implementation starts after acceptance.

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| SQLite-authoritative persistence: remove query fallback, complete persisted indexes, make privacy search safe and require SQLite for every knowledge read/write | [sqlite-authoritative-persistence.md](specs/sqlite-authoritative-persistence.md) | - | x | x | x | green |
| In-memory read cache over SQLite: bounded per-process read models with generation validation and invalidation | [in-memory-read-cache.md](specs/in-memory-read-cache.md) | - | x | x | x | green |
| Mandatory SQLite interface migration: remove `--no-db`/`no_db`/`KUMONOSU_NO_DB`/contract `NoDB`, require SQLite-backed MCP and migrate docs/CI | [mandatory-sqlite-interface-migration.md](specs/mandatory-sqlite-interface-migration.md) | - | x | x | x | green |

## Tier 17 — Agent workflow and search corrections

Implemented corrections from the owner: MCP knowledge writes are the default for
single-bundle servers with a read-only opt-out, hybrid is the default search mode
with keyword included, and the MCP tool surface is consolidated with legacy
aliases still callable. ADRs 0023 and 0024 are accepted decisions.

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| MCP default write access: expose `kumonosu_store` by default for single-bundle SQLite MCP servers, add read-only opt-out and keep workspace/multi-source read-only | [mcp-default-write.md](specs/mcp-default-write.md) | - | x | x | x | green |
| Hybrid search with keyword: make hybrid the default mode and blend keyword, normalized BM25 and fuzzy with calibration/explain updates | [hybrid-search-keyword.md](specs/hybrid-search-keyword.md) | - | x | x | x | green |
| MCP tool surface consolidation: task-oriented read tools, resources for catalog data, one graph tool and evaluation before legacy removal | [mcp-tool-surface.md](specs/mcp-tool-surface.md) | - | x | x | x | green |

## Tier 18 — Knowledge UI and MCP schema compliance

Defect fix and draft integration specification to let host clients (such as Navi) retire separate
local `kumonosu_docs` tables and use Kumonosu's `index.db` as the single source of truth. The draft spec
needs open-question resolution and owner approval before `kumonosu` implementation starts. The defect
report targets `prulloac/kumonosu` per [1.0 Stability Gate and Issue Policy](specs/stability-gate.md).

| Feature | Spec | PR | Spec | BDD | TDD | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Defect: `kumonosu_list` (and legacy alias `kumonosu_sources`) returns a top-level JSON array in MCP `structuredContent` instead of an object/record; rejected by `@modelcontextprotocol/client` (`v0.14.0`, `30fb71d`) | [mcp-server.md](specs/mcp-server.md) | - | x | x | x | green |
| Knowledge UI integration: scoping (`global`/`workspace`), source attribution, per-document sensitivity masking with explicit `reveal`, cursor-paginated filtered `kumonosu_list`, heading-aware chunks, metadata-only updates, content redaction, soft-delete/restore, append-only audit log and change signals | [knowledge-ui-integration.md](specs/knowledge-ui-integration.md) | - | x | - | x | green |

## Cross-cutting

- [x] Knowledge corpus: vision + related concepts (`knowledge/`)
- [x] okf-generator skill aligned to OKF v0.2
- [x] spec-writer skill actor convention aligned to OKF v0.2
- [x] Go test infrastructure: unit, conformance, calibration, CLI process tests
- [x] CI workflow: contract export diff, `go test -race`, vet, gofmt, build, docs lint
- [x] `scripts/verify.sh` full local gate
- [x] Qualitative optimization: config paths/provenance and additive machine output
- [x] Maintainability: shared CLI harness, table-driven dispatch and one error table per boundary
- [x] Feedback and onboarding: quiet/verbose/progress/ASCII, start screen, empty states, completion
- [x] Local-first trust: no-telemetry statement, `config paths`, extension search paths
- [x] Benchmarks: deterministic corpus, registry, package benchmarks, `cmd/bench`, baseline and regression-gate CI
- [x] O4 slices: metadata keyword search, lazy/slim index, persistent fuzzy/hybrid/explain evidence, vocabulary prefilter, incremental sync, zstd codec pooling and security key-file caching
- [x] Wave 5 budget closures: compact postings, fuzzy/explain fast paths, keyword prefilter, delta-varint storage, duplicate vocabulary removal and line-cap splits
- [x] O6 continuous performance gate: committed baseline comparison with >10% blocking failure and always-uploaded artifacts
- [x] Documentation integrity: indexes, contiguous numbering, one status source and `cmd/docs-lint` rules
- [x] Built-binary smoke suite: CLI, sync, export, privacy, multi-source and MCP stdio
- [x] Regression hardening: shuffled race suite, injected progress timing and parser fuzz targets
- [x] License: MIT, included in release archives
- [x] CONTRIBUTING.md: development process, worktrees, stacked PRs, PR template
- [x] PR template: `.github/PULL_REQUEST_TEMPLATE.md`
- [x] Contract v1 schemas, generated types, golden corpus and exporter (Phase 0)
- [x] Go module scaffold, contract structs, schema round-trip tests and CI (Phase 2)
- [x] Go engine port: parser, graph, search, navigation and operations (Phase 3)
- [x] Go machine CLI: commands, envelopes, exit codes and cache defaults (Phase 5A / Milestone A)
- [x] ADR 0001: keyword + fuzzy search
- [x] Keyword + Fuzzy Search specification
- [x] Search calibration corpus and baseline report
- [x] 0.7 storage/sync and privacy/extension specifications placed under `specs/`
- [x] Extended roadmap integrated into `ROADMAP.md`
- [x] Audit contract, engine and CLI behavior suite (`kumonosu audit`)
- [x] Relate contract, engine and CLI behavior suite (`kumonosu relate`)
- [x] Explain contract, search evidence and CLI behavior suite (`kumonosu explain`)
- [x] SQLite storage foundation: default bundle-scoped DB, ingest, rebuild, `--db`
- [x] Permissive ingestion: synthetic documents, warnings, permissive audit and search inclusion
- [x] Incremental sync: hash skip, add/update/remove/rename, cascade and mode persistence
- [x] BM25 lexical ranking: FTS indexing, multi-token OR, phrases, negative terms and field weights
- [x] BM25 calibration: BM25 + fuzzy hybrid corpus, baselines and deterministic metrics
- [x] BM25 explain: lexical raw/normalized scores, matched fields and term contributions
- [x] MCP M1: in-process tool descriptors, dispatch, validation and error mapping
- [x] MCP transport: stdio/TCP newline JSON-RPC, initialize, tools and token auth
- [x] MCP resources: bundle index/stats and concept/neighborhood templates
- [x] Watch reload: polling sync loop, MCP live updates and clean shutdown
- [x] Privacy directives: encrypt/tokenize/hash, key resolution, redaction and alias search
- [x] Extensions: discovery, `kumonosu.cli/v1` runner, enrichment keywords and rerank blending
- [x] Release automation: tag-driven verified builds, archives, checksums and draft releases
- [x] Multiple bundle sources: repeatable `--source`, merged search/list/audit and multi-source writes
- [x] MCP multiple sources: sourced tools, qualified targets and `kumonosu://source/<alias>/...` resources
- [x] MCP sensitive access: redacted defaults, opt-in decryption and audit key checks
- [x] AI plugin: `kumonosu-ai` with Ollama/OpenAI/Gemini providers, redaction and opt-in
- [x] Sync watch CLI: `kumonosu sync --watch` with JSONL events and clean shutdown
- [x] Bundle export: raw plaintext with confirmation and re-ingestable encrypted export
- [x] External crypto providers: `kumonosu-crypto-<name>` selection, IPC, key versions and audit
- [x] Global configuration: YAML file, `KUMONOSU_*` variables, `config show|path|init`
- [x] Body compression: per-row codec and decode recovery; 0.7 uses text raw, binary zstd and
  extension-provided LZ4/other codecs

## Dependency Order

The full feature DAG lives in [ROADMAP.md § Feature Dependency Map](ROADMAP.md#feature-dependency-map).
The authoritative feature-to-spec mapping is
[ROADMAP.md § Feature Register](ROADMAP.md#feature-register); every undelivered feature must have
one row here and one row there.

Execution waves:

1. Shipped: parser, graph, search, CLI, calibration.
2. Parallel: introspection contract types (done), `audit` (done), `relate` (done), `explain` (done), permissive ingestion (done).
3. Storage: SQLite (done).
4. Parallel: sync (done), BM25 (done), BM25 calibration (done), BM25 explain (done), MCP in-memory (done), MCP persistent (done).
5. Watch (done) and privacy directives (done).
6. Extension runner, enrichment and rerank (done); sensitive MCP (done).
7. AI plugin (done), external crypto (done).
8. Release automation (done), bundle export (done), multiple bundle sources (done).
9. Release readiness: documentation integrity, regression hardening and the built-binary smoke suite.
10. 0.7: pluggable scoring extensions with document context and configurable blend weights (done).
11. Stretch: maintainability and UX follow-ups, benchmarks, time and space.
12. Post-1.0 slice implemented on `main`: `fsnotify` watch event delivery with polling fallback.
13. 1.0 gate: 30 consecutive days without a declared defect; only `kumonosu` accepts issues.
14. 0.8 / P1: `kumonosu-code` project analysis, code relations and optional symbol documents.

Critical path: `contract -> parser/graph/search -> storage -> sync -> BM25 -> privacy -> extension runner -> MCP sensitive`.

## Pending Work: Spec, ADR and Dependencies

Classification of every pending row. "Spec" means a new specification or an amendment to an existing
one, which needs explicit approval before `kumonosu` work starts. "ADR" means a new decision record,
numbered from `0013` in the order they are accepted. Items marked "none" are documentation or
migration work that the existing contracts already allow.

### Requirements

| Item | Spec | ADR | Notes |
| --- | --- | --- | --- |
| Tier 5: watch event delivery (`fsnotify`) | amend [watch-mode.md](specs/watch-mode.md) | none | Implemented on `main`: fsnotify primary backend, polling fallback and asset-filter watching |
| Tier 11: snapshot diff in `kumonosu-git` | [source-diff.md](specs/source-diff.md) and amend [kumonosu-git.md](specs/kumonosu-git.md) | [ADR 0017](architecture/adr/0017-generic-source-diff-operation.md) accepted | Implemented: `source_diff_request`/`source_diff_response`, `kumonosu source diff`, `diff` capability |
| Tier 12: remove hardcoded `_code`/`_sources` writers | none | none | Closed 2026-11-22: no non-test writer literals remain; namespaces are extension-declared |
| Tier 13: single product version source and lint | none | none | Update [STYLE.md](STYLE.md) |
| Tier 13: reconcile version narrative | none | only if the versioning policy changes | ADR 0009 is accepted and immutable, so a policy change needs a superseding ADR |
| Tier 13: workspace schema version | Correction only (done in this commit) | none | Verified against `storage/sqlite/schema.go` |
| Tier 13: remove delivery status from architecture index | none | none | Documentation only |
| Tier 13: reconcile register and backlog status (#42–#44) | none | none | ROADMAP and backlog only |
| Tier 13: keyword and fuzzy register row | none | none | Could record a foundation exception in STYLE.md |
| Tier 13: backlog `_code`/`_sources` contradiction | none | none | Backlog only |
| Tier 13: privacy and extensions duplicated payloads | none | none | Link to [extension-ipc.md](specs/extension-ipc.md) instead |
| Tier 13: IPC spec phase wording | amend [extension-ipc.md](specs/extension-ipc.md) (wording only) | none | Still needs approval under the spec rules |
| Tier 13: ROADMAP §2 hybrid row | none | none | ROADMAP only |
| Tier 13: ADR 0002 wording and typo policy | none | policy decision; new ADR only if adopted as a rule | ADRs are immutable; errata need a rule |
| Tier 13: extend docs checks | none | none | Tooling and STYLE.md |
| Tier 14: `kumonosu extensions check` | done: §2.8 in [extension-ipc.md](specs/extension-ipc.md) | none | Shipped in v0.11.0; role checks cover enrichment, project, source and codecs |
| Tier 14: `kumonosu extensions new --role` | amend [extension-ipc.md](specs/extension-ipc.md) or a new authoring spec | none | Implemented: §2.12, `docs/bdd/extension-scaffold.md` and embedded canonical fixtures |
| Tier 14: batched envelopes | amend [extension-ipc.md](specs/extension-ipc.md) §2.2.1; additive contract change | none | Implemented for enrichment: generic envelopes, 128-item batches, per-item fallback and conformance |
| Tier 14: parallel invocations | amend [extension-ipc.md](specs/extension-ipc.md) §2.2.2 | [ADR 0016](architecture/adr/0016-opt-in-parallel-extension-invocation.md) accepted | Implemented: `--extension-parallelism`, default `1`, cap `8`, ordered merge |
| Tier 14: role descriptor registry | amend [extension-ipc.md](specs/extension-ipc.md) §2.1/§2.8 (additive `roles` key) | [ADR 0013](architecture/adr/0013-role-descriptor-registry.md) accepted | Canonical roles: enrichment, project, source, rerank, scorer, embedder, tokenizer |
| Tier 14: bundle-local trust gate | amend [extension-ipc.md](specs/extension-ipc.md) §2.11 | [ADR 0015](architecture/adr/0015-bundle-local-extension-trust-gate.md) accepted | Implemented: per-user hash-pinned store, trust commands, explicit refusal and auto-skip |
| Tier 14: protocol version negotiation | done: §2.9 in [extension-ipc.md](specs/extension-ipc.md) | [ADR 0014](architecture/adr/0014-extension-requirement-enforcement.md) accepted | Implemented for every role; a declared protocol range remains open |
| Tier 14: authoring guide | [extension-authoring.md](specs/extension-authoring.md) | none | Written in `kumonosu/docs/guides`; manifest, transport, seven roles, requirements, check, shell example |
| Tier 15: per-type frontmatter schemas | [per-type-schemas.md](specs/per-type-schemas.md) | [ADR 0020](architecture/adr/0020-per-type-frontmatter-schemas.md) accepted | Implemented: `.kumonosu/types`, strict/permissive ingest, audit parity, local refs |
| Tier 15: `kumonosu mv` with link rewriting | [document-move.md](specs/document-move.md) | [ADR 0019](architecture/adr/0019-document-move-with-link-rewriting.md) accepted | Implemented: links, images, reference definitions, related ids, index rollback, `--dry-run` |
| Tier 15: search field filters | [search-field-filters.md](specs/search-field-filters.md) | none | Implemented in every mode before the top-K cut; BDD and storage tests are green |
| Tier 15: graph export formats | [graph-export.md](specs/graph-export.md) | none | Implemented for DOT, Mermaid and GraphML; BDD and renderer tests are green |
| Tier 15: SARIF output for audit | [sarif-output.md](specs/sarif-output.md) | none | Implemented: SARIF 2.1.0 mapping, deterministic order, atomic `--out`, gate-preserving exit |
| Tier 15: enrichment caching | [enrichment-caching.md](specs/enrichment-caching.md) | none | Implemented: key with version/`cache_key`/request, reuse, `--force`, file-safety |
| Tier 15: pluggable tokenizer role | [tokenizer.md](specs/tokenizer.md) | [ADR 0018](architecture/adr/0018-pluggable-tokenizer-role.md) accepted | Implemented: role, identity, rebuild, keyword/BM25 terms, expansions |
| Tier 16: SQLite-authoritative persistence | [sqlite-authoritative-persistence.md](specs/sqlite-authoritative-persistence.md) | [ADR 0021](architecture/adr/0021-sqlite-sole-persistence-layer.md) accepted | Implemented on main: schema v14/v15 markers, privacy-safe tokens, mandatory SQLite reads/writes, contract/CLI/MCP migration |
| Tier 16: in-memory read cache | [in-memory-read-cache.md](specs/in-memory-read-cache.md) | [ADR 0022](architecture/adr/0022-in-memory-read-cache.md) accepted | Implemented on main: bounded generation-validated read cache; cache-bench slice and final budget evidence pending |
| Tier 16: mandatory SQLite interface migration | [mandatory-sqlite-interface-migration.md](specs/mandatory-sqlite-interface-migration.md) | [ADR 0021](architecture/adr/0021-sqlite-sole-persistence-layer.md) accepted | Implemented on main: flags/config/contract removed, MCP requires SQLite, kumonosu README/BDD updated; manual and release verification pending |
| Tier 17: MCP default write access | [mcp-default-write.md](specs/mcp-default-write.md) | [ADR 0023](architecture/adr/0023-mcp-write-default.md) accepted | Implemented: `kumonosu_store` default on single-bundle SQLite servers, `--read-only` opt-out, deprecated `--allow-write` no-op, workspace/multi-source read-only |
| Tier 17: hybrid search with keyword | [hybrid-search-keyword.md](specs/hybrid-search-keyword.md) | [ADR 0024](architecture/adr/0024-hybrid-search-keyword.md) accepted | Implemented: default/explicit hybrid = 0.20 keyword + 0.40 BM25 + 0.40 fuzzy, keyword/lexical/fuzzy explain evidence, recalibrated baselines |
| Tier 17: MCP tool surface consolidation | [mcp-tool-surface.md](specs/mcp-tool-surface.md) | none | Implemented: target 6-tool surface + default store, `kumonosu_graph`, `kumonosu://contract`/sources resources, legacy aliases callable; agent selection evaluation pending before alias removal |
| Tier 18: MCP `structuredContent` array defect (`kumonosu_list`, `kumonosu_sources`) | amend [mcp-server.md](specs/mcp-server.md) and [mcp-tool-surface.md](specs/mcp-tool-surface.md) | none | Reported against `v0.14.0` (`30fb71d`); wrap `kumonosu_list` in `{"items": [...]}` and `kumonosu_sources` in `{"sources": [...]}`; landing a `confirmed-defect` fix resets the 1.0 stability window |
| Tier 18: Knowledge UI integration | [knowledge-ui-integration.md](specs/knowledge-ui-integration.md) | none | Stable spec (Q1–Q7 resolved: schema v16, dedicated tools, `items` wrapper, dual sensitivity gates, revision cursor + optional MCP notification, single-bundle DB); ready for `kumonosu` BDD/TDD work |

### Dependencies

Arrows read "must come before". Items marked "soft" are preferred but not required.

Documentation integrity:

```text
backlog contradiction ─┐
ROADMAP hybrid row     │
privacy duplication    │
IPC phase wording ─────┼──────────────────────────────┐
                       │                              │
architecture status ───┼─► version narrative ◄─ version source
schema version ────────┘        │                     │
                                │                     │
register/backlog #42–#44 ───────┼─────────────────────┤
keyword register row ───────────┘                     ▼
                                              docs lint extension
```

Feature sequencing:

```text
Tier 12 writer removal ──► role registry ──► batching ──► parallel invocations
                               │   │              ▲
                               │   └─(soft)─► scaffold ──► authoring guide
                               │                  ▲
                               │             extensions check ──┘
                               │                  ▲
                               │       IPC spec wording (D12)
                               │
                               ├──► snapshot diff (also needs source-protocol ADR)
                               └──► tokenizer role (also needs non-goal ADR)

version negotiation ──► batching
version negotiation ──► enrichment caching
trust gate ──► authoring guide
per-type schemas ──(soft)──► SARIF output
mv ──(needs non-goal ADR)
field filters ──(soft)──► tokenizer (both change search evidence; sequence the calibration reviews)
```

Dependency table:

| Item | Depends on | Blocks |
| --- | --- | --- |
| Backlog contradiction | none | Register and backlog reconciliation |
| Architecture status removal | none | Version narrative |
| Schema version correction (done) | none | Version narrative |
| Version source | none | Version narrative, docs lint |
| Version narrative | architecture status removal, schema version, version source, ADR if policy changes | Docs lint |
| Register and backlog reconciliation | backlog contradiction | Docs lint |
| Keyword register row | none | Docs lint, promoting Tier 15 items |
| Docs lint extension | version source, version narrative, reconciliation, keyword register row | Gate for every new spec and register row |
| IPC spec wording | approval | Every IPC spec amendment (avoids conflicting edits) |
| Tier 12 writer removal | none | Role registry, snapshot diff |
| Role registry | Tier 12 writer removal | Batching, parallel invocations, tokenizer role, snapshot diff, scaffold (soft) |
| `extensions check` | IPC spec wording | Scaffold (soft), batching and parallelism tests, authoring guide |
| Scaffold | `extensions check` (soft), role registry (soft) | Authoring guide |
| Version negotiation | IPC spec wording | Batching, enrichment caching |
| Batching | version negotiation, role registry (soft), `extensions check` | Parallel invocations (soft) |
| Parallel invocations | batching (soft), ADR | none |
| Trust gate | IPC spec wording, ADR | Authoring guide |
| Enrichment caching | version negotiation | none |
| Snapshot diff | Tier 12 writer removal, role registry (soft), source-protocol ADR | none |
| Per-type schemas | ADR, contract additive change | SARIF (soft) |
| SARIF output | per-type schemas (soft) | none |
| `kumonosu mv` | non-goal ADR | none |
| Field filters | calibration review | Tokenizer role (soft) |
| Graph export | none | none |
| Tokenizer role | role registry, non-goal ADR, field filters (soft) | none |
| Authoring guide | `extensions check`, scaffold, trust gate | none |
| SQLite-authoritative persistence | ADR 0021 accepted | In-memory read cache (soft), mandatory SQLite interface migration |
| In-memory read cache | SQLite-authoritative persistence (soft: cache-core can start earlier) | none |
| Mandatory SQLite interface migration | SQLite-authoritative persistence, ADR 0021 accepted | Docs/CI/release migration |
| MCP default write access | MCP server, stored knowledge, SQLite persistence | agent write workflow |
| Hybrid search with keyword | keyword/fuzzy search, BM25, explain, calibration | default search behavior |
| MCP tool surface consolidation | MCP server, resources, default write policy | agent tool selection evaluation |
| fsnotify watch | none | none |

### Sequencing

Documentation integrity comes first. Within the tier:

1. **Now, no approval needed:** backlog contradiction, ROADMAP hybrid row, privacy duplication, architecture
   status removal, schema version resolution, keyword register row, version source, register and backlog
   reconciliation.
2. **Now, needs a decision:** ADR 0002 errata policy, version narrative policy (ADR or not), IPC wording
   approval.
3. **After steps 1–2:** version narrative, then the docs lint extension last, so it checks a consistent
   state.

Features follow the docs work:

1. Role registry (ADR 0013) with the additive `roles` key; Tier 12 writer removal is closed.
2. ADRs 0015–0020 are accepted; their specs are stable and implemented.
3. `extensions check`, version negotiation and the descriptor minimum shipped in v0.11.0.
4. Next step: cut the 0.13 line. The role registry, field filters, graph export, per-type schemas,
   trust gate, batching, parallel invocations, SARIF, enrichment caching, snapshot diff, tokenizer,
   `kumonosu mv` and the authoring guide are implemented.
5. fsnotify event delivery is implemented on `main` with polling fallback.
6. Tier 16 (implemented on main; review pending): ADR 0021/0022 accepted, SQLite-authoritative persistence, privacy/index tests, read cache integration and breaking interface migration landed; cache benchmarks, manual/status verification and release notes remain.
7. Tier 17 (implemented on main; verification pending): default MCP write with `--read-only` opt-out, default keyword+BM25+fuzzy hybrid with recalibrated explain/calibration, and consolidated MCP tool surface with legacy aliases callable; agent tool-selection evaluation remains before alias removal.

### Release Line

Behavior changes that add capability without changing an existing invocation, file, envelope or
default ship in the 0.X line. A change is breaking only if one of those changes meaning. ROADMAP §9
allows breaking changes in the v1 contract before 1.0 and requires `contract/v2` or `kumonosu.cli/v2`
only after 1.0. Breaking changes ship with release notes.

| Item | Classification | Line |
| --- | --- | --- |
| Batched envelopes | New behavior; extensions opt in with the `batch` capability | 0.X |
| Parallel invocations | New behavior; result order unchanged | 0.X |
| Trust gate, default-deny | Breaking for bundles that rely on `.kumonosu/bin`; owner chose default-deny on 2026-11-22 | 0.X, with release notes |
| Version negotiation, refusal | Breaking for installs running extensions with unmet requirements; decided by the owner, recorded in ADR 0014 | 0.X, with release notes |
| Enrichment caching | New behavior; opt-in or bypassed with `--force` | 0.X |
| Per-type schemas (opt-in config) | New behavior | 0.X |
| `kumonosu mv` | New command | 0.X |
| Search field filters | Additive flags | 0.X |
| Graph export formats | Additive output | 0.X |
| SARIF output | Additive output | 0.X |
| Tokenizer role | New opt-in role; default ranking unchanged | 0.X |
| Snapshot diff | New capability in `kumonosu-git` | 0.X |
| fsnotify watch events | New non-breaking behavior | 0.X eligible; implemented on `main` ahead of release |

Feature work on `main` does not reset the 1.0 gate by itself, but publishing any new minor or patch
release does. A confirmed defect fix also restarts the 30-day window, and the earliest 1.0.0 date is
2027-01-20 while no newer release or defect intervenes.

### Drift Analysis (2026-11-15)

Checked against the code, tags and migrations before any item was started:

- **Schema:** `storage/sqlite/schema.go` sets `schemaVersion = 12`. v8 creates the `sources` registry,
  v9 adds `provider` and `metadata_json`, v10 adds `extension_artifacts` and `extension_relations`,
  v11 adds bundle tokenizer identity columns plus document `search_keywords_json`, v12 adds
  per-document `origin` (`file` default, `inline` for stored knowledge), and v13 drops
  `search_vocabulary`, adds partial search/privacy indexes and delta-varints postings. Three specs
  and the architecture index named v10 for the registry; they are corrected in this commit.
- **Product version:** no version is stored in code. `release.yml` injects the git tag into
  `kumonosu version` with `-X main.version`. The latest tag is `v0.10.1`. Remaining drift is listed in the
  Tier 13 version rows: ADR 0009, architecture key decisions, the ROADMAP §2 and §3 headings and the
  backlog's "0.7 includes every tier".
- **Extension line:** `kumonosu-git` is tagged `v0.9.0` and `kumonosu-code` `v0.8.0`, but both have
  descriptor work on `main` that is not tagged. The generic boundary spec requires `>= 0.11.0` for both,
  which no tag provides. ROADMAP #44 calls the boundary shipped, so the claim holds on `main` only.
- **Legacy writers:** no non-test code writes `_code`, `_sources`, `_repo`, `_project`, `_package` or
  `_commit` literals. The only `_repo` in non-test code is a comment in `engine/operations/write.go`.
  The unchecked Tier 12 item appears complete; the owner should verify and close it.
- **Pending features, verified absent on 2026-11-15 (historical; all are now implemented in the
  pipeline rows below):** per-type schemas (no `.kumonosu/types` reference), `extensions check` and
  `extensions new` (no subcommand), SARIF, `kumonosu mv`, a `graph --format` flag (only `export` has
  `--format`), enrichment caching and a tokenizer or stemming path. Search has no type or tag filters;
  `list` has them (`cmd/kumonosu/flags.go`).
- **Matches the docs:** `.kumonosu/bin` is searched before `PATH` and the first match wins (`discoverDir`),
  the default timeout is 5 seconds, and the enrichment request carries `doc_path` and `bundle_root`.
  No goroutines in `engine/extensions`, so invocations are sequential as the spec states.

## Maintenance

Keep this file updated as pipeline phases advance. Checkboxes in the phase columns are toggled per feature as they complete.
