# Kumonosu Roadmap

> Kumonosu loads OKF bundles into a required persistent SQLite index, relates documents as a graph, and answers calibrated keyword, BM25 and fuzzy top-K searches through a Go CLI.

Status: **v0.15.1 is the current pre-1.0 release for `kumonosu`.** `kumonosu-git` v0.12.0 remains the
current git provider; `kumonosu-code` remains at v0.11.0, `kumonosu-ai` at v0.9.0, and `kumonosu-codec-lz4`
and `kumonosu-image` at v0.8.0. The tag and publish record lives in
[release-checklist.md](release-checklist.md). The core engine, introspection commands, mandatory
SQLite persistence and read cache, incremental sync, watch reload, BM25, permissive ingestion,
privacy directives, body compression, extension IPC with enrichment/rerank, workspaces, blob assets,
codecs, embeddings, semantic search, pluggable scoring, code knowledge, git sources, release
automation, the MCP server, the generic extension output boundary, extension conformance checks,
descriptor requirement enforcement, search field filters, graph export, source snapshot diff, the
extension role table, fsnotify watch events, the extension scaffold, stored knowledge writes,
default MCP writes with `--read-only`, default keyword-aware hybrid search and the consolidated MCP
tool surface are shipped. The 0.14 feature set shipped in v0.14.0; 1.0 remains the stability
target.

## 1. What Kumonosu Is

Kumonosu is a **local-first, related-document knowledge database**:

- **Core wave (shipped):** ingest OKF/Markdown bundles into a required persistent SQLite index,
  build a graph, search by mandatory keywords, weighted fuzzy similarity and BM25 lexical ranking,
  navigate with `show`, `backlinks` and `path`, audit bundle quality with `kumonosu audit`, explore
  graph neighborhoods with `kumonosu relate`, explain ranking with `kumonosu explain`, ingest non-OKF
  Markdown permissively, and sync indexed bundles incrementally.
- **Platform wave (shipped):** persist and incrementally sync bundles into SQLite, lexical BM25,
  permissive Markdown ingestion, explicit privacy directives, and external enrichment/reranking and
  crypto extensions.
- **MCP wave (shipped):** expose the same operations through a SQLite-backed, sensitive-aware MCP
  server with a consolidated tool surface and default inline writes on single-bundle servers.

It is **CLI-first**, local, offline-capable, and has **no UI**.

## 2. Current Capabilities (shipped)

| Capability | Status | Notes |
| --- | --- | --- |
| OKF bundle parsing | Shipped | Go, `yaml.v3`, UTF-8 strict, recursive directories |
| Mandatory `keywords` | Shipped | Missing keywords invalidate the document; kept for graph/fuzzy |
| Link extraction | Shipped | Inline, titled, angle, reference, collapsed and shortcut links |
| Link resolution | Shipped | Fragments/queries stripped; bundle-relative and external targets |
| Symlink handling | Shipped | One directory level with realpath cycle guard |
| Node/edge graph | Shipped | `link` and `related` edges, dangling targets, degrees |
| BFS pathfinding | Shipped | `kumonosu path` |
| Keyword index | Shipped | Exact + prefix, AND semantics |
| Fuzzy index | Shipped | Field token postings + trigram index |
| Levenshtein + trigram Dice | Shipped | Max of both, threshold `0.55` |
| Weighted fields | Shipped | Title `1.00`, description `0.60`, body `0.30` |
| Hybrid ranking | Shipped | Keyword `0.20` + normalized BM25 `0.40` + fuzzy `0.40`; default mode everywhere |
| Top-K | Shipped | Default 10, max 100 |
| Parse cache | Shipped | Opt-in engine, enabled by CLI, concurrency-safe |
| Calibration | Shipped | NDCG@K and MRR@K baselines |
| Conformance | Shipped | Bundle, graph and search goldens |
| Bundle audit | Shipped | Stable finding codes, `--fail-on` gate, JSON and human reports |
| Graph relate | Shipped | Bounded depth/direction graph neighborhoods |
| Search explain | Shipped | Per-token keyword and per-field fuzzy score breakdowns |
| SQLite storage | Shipped | Required `~/.kumonosu/index.db` (or `--db`/`KUMONOSU_DB`/config), bundle-scoped; no transient mode |
| Permissive ingestion | Shipped | Synthetic Markdown documents with warnings; exact keyword excluded |
| Incremental sync | Shipped | SHA-256 add/update/remove/skip with cascade and dangling links |
| BM25 lexical ranking | Shipped | SQLite FTS5 `--mode bm25` with field weights and phrases |
| Blob assets | Shipped | Native blob documents with `content_metadata`, generic retrieval and export |
| Embeddings and semantic search | Shipped | Durable embeddings with per-space `vec0` KNN |
| Codec extensions | Shipped | `kumonosu-codec-<name>` raw-byte codecs; LZ4 is the first-party extension |
| Code knowledge | Shipped (0.8) | `kumonosu-code` project analysis, eleven languages, code relations, optional symbols and `_code` export |
| Workspaces and sources | Shipped | Manifest, persisted source registry, `--workspace` writes, MCP catalog |
| Extension data API | Shipped | Extension-owned opaque artifacts with list/get/gc |

## 3. Platform Scope

Everything below ships; there are no open stretch items. The Target column names the delivery wave. There is no separate v2 platform; phases
are internal delivery waves, not product versions.

| Capability | Target | Notes |
| --- | --- | --- |
| Persistent SQLite storage | 0.7 | Shipped: pure-Go `modernc.org/sqlite`, bundle-scoped, WAL |
| Incremental sync | 0.7 | Shipped: SHA-256 add/update/remove/skip with cascade |
| Watch mode | 0.7 | Shipped: watch loop and MCP live reload; `fsnotify` event delivery with polling fallback is implemented on `main` (#40) |
| Permissive ingestion | 0.7 | Shipped: synthetic Markdown documents with warnings |
| BM25 lexical ranking | 0.7 | Shipped: SQLite FTS5 `--mode bm25` |
| BM25 calibration | 0.7 | Shipped: BM25 + fuzzy hybrid corpus and baseline |
| BM25 explain | 0.7 | Shipped: lexical raw/normalized scores, fields and term evidence |
| Memory/body compression | 0.7 | Shipped: text-readable bodies raw; binary blobs zstd; LZ4/others via codec extensions |
| Codec extensions | 0.7 | Shipped: raw-byte `kumonosu-codec-<name>`; LZ4 is the first-party extension |
| Privacy directives | 0.7 | Shipped: `encrypt`, `tokenize`, `hash`, key resolution, `show --decrypt` |
| Extension runner | 0.7 | Shipped: subprocess IPC (`kumonosu-<name>`) over `kumonosu.cli/v1` stdio |
| Enrichment extension | 0.7 | Shipped: `--with-enricher`, inferred keywords and metadata |
| Rerank extension | 0.7 | Shipped: `--rerank`, 0.5/0.5 blend and fallback |
| External crypto providers | 0.7 | Shipped: `kumonosu-crypto-<name>` providers, capabilities, key versions |
| AI plugin | 0.7 | Shipped: [`kumonosu-ai`](https://github.com/prulloac/kumonosu-ai) reference extension (Ollama, OpenAI, Gemini); split recorded in [ADR 0003](architecture/adr/0003-extension-protocol-ownership-and-kumonosu-ai-extraction.md) |
| Explainable search | 0.7 | Shipped: per-token/per-field `kumonosu explain` |
| Bundle audit | 0.7 | Shipped: stable finding codes, `--fail-on` gate, JSON and human reports |
| Graph relate | 0.7 | Shipped: bounded depth/direction subgraphs |
| MCP server | 0.7 | Tools, transport, auth, resources, watch reload and sensitive access shipped |
| Release automation | 0.7 | Shipped: tag-driven verified builds and draft GitHub Releases |
| User-level installers | 0.7 | Shipped: checksum-verifying `install.sh`/`install.ps1` for first-party binaries (`kumonosu`, `kumonosu-ai`, `kumonosu-code`, `kumonosu-codec-lz4`, `kumonosu-git`, `kumonosu-image`, `kumonosu-skills`); no admin rights |
| Bundle export | 0.7 | Shipped: raw plaintext (confirmed) and encrypted OKF export |
| Multiple bundle sources | 0.7 | Shipped: repeatable `--source` aliases across CLI and MCP |
| Generic blob assets | 0.7 | Shipped: native blob documents, `content_metadata`, generic retrieval |
| Image knowledge extension | 0.7 | Shipped: `kumonosu-image` OCR/EXIF/vision enrichment |
| AI vision and embeddings | 0.7 | Shipped: `kumonosu-ai` vision and embedding requests |
| Semantic search | 0.7 | Shipped: durable embeddings and per-space `vec0` KNN |
| Optimization program | Shipped (Wave 5) | O1–O4 slices, O5 space tuning and O6 regression gate delivered; all 10k corpus budgets pass |
| Global configuration | 0.7 | Shipped: YAML config, `KUMONOSU_*` variables and `kumonosu config` |
| Workspaces and sources | 0.7 | Shipped: manifest, persisted source registry, `--workspace` writes and MCP re-reconciliation |

## 4. CLI Surface

### Shipped

```sh
kumonosu contract --json
kumonosu parse <path> [--source <alias=path>] --json
kumonosu graph <path> [--source <alias=path>] [--relation <kind,...>] --json
kumonosu search <path> <query> [--mode hybrid|keyword|fuzzy|bm25|semantic] [--top-k <n>] [--embedder <name>] [--rerank <name>] [--scorer <name>] [--scorer-weight <0..1>] [--candidate-k <n>] [--timeout <d>] --json
kumonosu list <path> [--type <t>] [--tag <t>] [--status <s>] [--limit <n>] --json
kumonosu show <path> <id|file> [--out <file>] [--decrypt] [--provider <name>] --json
kumonosu backlinks <path> <id|file> --json
kumonosu path <path> <id|file> <id|file> [--relation <kind,...>] --json
kumonosu audit <path> [--fail-on error|warning|none] [--verify-keys] --json
kumonosu relate <path> <id|file> [--depth <n>] [--direction out|in|both] [--relation <kind,...>] --json
kumonosu explain <path> <query> [--id <id>] [--mode hybrid|keyword|fuzzy|bm25] [--top-k <n>] [--scorer <name>] [--scorer-weight <0..1>] [--candidate-k <n>] --json
kumonosu ingest <path>|--workspace <dir> [--db <file>] [--strict|--permissive] [--codec zstd|none|<name>] [--assets|--no-assets] [--asset-types <mime,...>] [--with-enricher <name>] [--with-embedder <name>] [--dry-run] --json
kumonosu rebuild <path>|--workspace <dir> [--db <file>] [--strict|--permissive] [--codec zstd|none|<name>] [--assets|--no-assets] [--asset-types <mime,...>] [--with-enricher <name>] [--with-embedder <name>] --json
kumonosu sync <path>|--workspace <dir> [--db <file>] [--strict|--permissive] [--codec zstd|none|<name>] [--assets|--no-assets] [--asset-types <mime,...>] [--with-enricher <name>] [--with-embedder <name>] [--dry-run] [--watch [--events]] --json
kumonosu embeddings list|rebuild|drop <path> [--model <model>] [--dim <n>] [--keep-source] --json
kumonosu codecs list [<path>] --json
kumonosu export <path> --out <dir> --format raw|encrypted [--key-id <id>] [--yes] [--force] --json
kumonosu workspace init|show|path [--workspace <dir>] --json
kumonosu source add|remove|list|show [--workspace <dir>] [--prune] --json
kumonosu config show|get|paths|path|init [--json]
kumonosu extensions list [<path>] [--short] --json
kumonosu extensions data list|get|gc <path> [--extension <name>] [--doc <id>] [--out <file>] [--dry-run] --json
kumonosu completion bash|zsh|fish
kumonosu mcp --bundle <path>|--workspace <dir> [--stdio|--listen <addr>] [--token <t>] [--db <file>] [--watch] [--allow-sensitive]
kumonosu version --json
```

Bundle-reading commands use `~/.kumonosu/index.db` by default; `--db <file>`, `KUMONOSU_DB` or config
`db` selects another database. There is no transient/no-DB mode.

Multi-source reads and writes use repeatable `--source <alias=path>` flags; see the
[README](https://github.com/prulloac/kumonosu/blob/main/README.md#multiple-bundle-sources).

## 5. Search Semantics

### Shipped

- **Keyword:** exact token `1.0`, prefix `0.75`, AND across query tokens.
- **Fuzzy:** max of normalized Levenshtein and trigram Dice, threshold `0.55`.
- **Field weights:** title `1.00`, description `0.60`, body `0.30`.
- **Hybrid:** default and explicit hybrid use `0.20 * keyword + 0.40 * normalized BM25 + 0.40 * fuzzy`;
  keyword, BM25 and fuzzy candidates form the union, ties break by total then id.
- **BM25:** SQLite FTS5 `--mode bm25`, OR terms, phrases, negative terms.
- **Semantic:** `--mode semantic` runs per-space `vec0` KNN over durable embeddings; it requires an
  embedder extension and the persistent database.
- **Top-K:** default 10, max 100.

### Current

- **Lexical:** BM25 explain evidence is shipped.
- **Fuzzy:** unchanged.
- **Hybrid:** `0.20 * keyword + 0.40 * BM25 + 0.40 * fuzzy`; an optional reranker blends its score after core scoring.
- **Extensions:** rerankers may adjust ranking after core scoring.

## 6. Privacy Semantics (shipped)

Privacy is **explicitly declared**, never heuristic.

| Directive | Storage | Search behavior |
| --- | --- | --- |
| `encrypt` | AES-256-GCM ciphertext | Excluded from index; masked snippets; restored only with key |
| `tokenize` | Pseudonym | Indexed and searchable as the pseudonym |
| `hash` | HMAC-SHA256 digest | Exact digest match only; fuzzy/trigram bypassed |

- Frontmatter file-level policy: `privacy.policy: encrypt`.
- Inline block directives: `<!-- kumonosu:encrypt -->`, `<!-- kumonosu:tokenize -->`,
  `<!-- kumonosu:hash -->`.
- Keys resolve from `KUMONOSU_KEY_<ID>` and `.kumonosu/security.yaml`.
- Missing keys are audit warnings; `show --decrypt` fails with exit `3`.

Full contract: [Privacy Directives](specs/privacy-directives.md). Extension IPC:
[Privacy & Extensions](architecture/privacy-and-extensions.md). External key stores:
[External Crypto Providers](specs/external-crypto-providers.md).

## 7. Architecture

### Current

```text
cmd/kumonosu (CLI) + kumonosu mcp (stdio/TCP)
                  |
          engine/operations
 ingest · sync · search · audit · relate · explain · export · config
                  |
   ┌──────────────┼───────────────┬────────────────┐
engine/okf     engine/search   engine/privacy  engine/extensions
Goldmark AST   FTS5 + BM25     AES / HMAC      subprocess IPC
Links          fuzzy/trigram   key resolver    enrichment / rerank
Frontmatter    explain evidence
   └──────────────┼───────────────┴────────────────┘
                  |
            storage/sqlite
    WAL · modernc.org/sqlite
    docs · edges · FTS · postings · vocabularies · enrichments
                  |
             contract/v1
    schemas · Go types · goldens
```

`watch` polls the filesystem and calls the same sync path used by the CLI. Extensions are optional
subprocesses; the core binary has no network or UI dependency.

## 8. Phased Roadmap

### Feature Register

Every roadmap feature has exactly one authoritative spec and exactly one backlog row. This register
is the completeness check: no feature is considered planned until it appears here and in
[`backlog.md`](backlog.md). Delivery status lives here; pipeline state lives in the backlog.

| # | Feature | Authoritative spec | Backlog | Depends on | Wave / gate | Status |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Introspection contract types | [audit](specs/kumonosu-audit.md), [relate](specs/kumonosu-relate.md), [explain](specs/kumonosu-explain.md) | Tier 3 | `contract/v1`, operations | 1 / Phase 2 | shipped |
| 2 | `kumonosu relate` | [kumonosu-relate.md](specs/kumonosu-relate.md) | Tier 3 | graph, contract | 1 / Phase 2 | shipped |
| 3 | `kumonosu audit` | [kumonosu-audit.md](specs/kumonosu-audit.md) | Tier 3 | parser, graph, root index, contract | 1 / Phase 2 | shipped |
| 4 | `kumonosu explain` | [kumonosu-explain.md](specs/kumonosu-explain.md) | Tier 3 | search scoring, contract | 1 / Phase 2 | shipped |
| 5 | Permissive ingestion | [permissive-ingestion.md](specs/permissive-ingestion.md) | Tier 5 | parser validation | 1 / Phase 2 | shipped |
| 6 | SQLite storage | [storage-and-sync.md](specs/storage-and-sync.md) | Tier 5 | parser, graph, contract | 2 / Phase 3 | shipped |
| 7 | Incremental sync | [storage-and-sync.md](specs/storage-and-sync.md) | Tier 5 | storage, parser, graph | 3 / Phase 3 | shipped |
| 8 | Watch mode | [watch-mode.md](specs/watch-mode.md) | Tier 5 | incremental sync | 4 / Phase 3 | shipped |
| 9 | BM25 lexical ranking | [bm25-ranking.md](specs/bm25-ranking.md) | Tier 5 | storage/FTS5, search contract | 3 / Phase 3 | shipped |
| 10 | BM25 calibration | [bm25-ranking.md](specs/bm25-ranking.md) | Tier 5 | BM25, calibration corpus | 3 / Phase 3 | shipped |
| 11 | Compression | [compression.md](specs/compression.md) | Tier 5 | storage schema | 3 / Phase 3 | shipped |
| 12 | Privacy directives | [privacy-directives.md](specs/privacy-directives.md) | Tier 5 | parser, storage, search, contract, key resolver | 4 / Phase 4 | shipped |
| 13 | Extension subprocess IPC | [extension-ipc.md](specs/extension-ipc.md) | Tier 5 | operations, contract | 5 / Phase 5 | shipped |
| 14 | Enrichment extension | [extension-ipc.md](specs/extension-ipc.md) | Tier 5 | sync, extension runner | 5 / Phase 5 | shipped |
| 15 | Rerank extension | [extension-ipc.md](specs/extension-ipc.md) | Tier 5 | search, extension runner | 5 / Phase 5 | shipped |
| 16 | AI plugin | [kumonosu-ai-plugin.md](specs/kumonosu-ai-plugin.md) | Tier 5 | extension runner | 6 / Phase 5 | shipped |
| 17 | External crypto providers | [external-crypto-providers.md](specs/external-crypto-providers.md) | Tier 5 | privacy directives, extension runner | 6 / Phase 5 | shipped |
| 18 | Sensitive MCP policies | [mcp-sensitive.md](specs/mcp-sensitive.md) | Tier 6 | privacy directives, MCP in-memory | 5 / Phase 6 | shipped |
| 19 | MCP in-memory | [mcp-server.md](specs/mcp-server.md) | Tier 6 | operations, relate/audit/explain | 3 / Phase 6 (can be pulled earlier) | shipped |
| 20 | MCP persistent | [mcp-server.md](specs/mcp-server.md) | Tier 6 | MCP in-memory, storage, sync, watch, privacy | 6 / Phase 6 | shipped |
| 21 | BM25 explain evidence | [kumonosu-explain.md](specs/kumonosu-explain.md), [bm25-ranking.md](specs/bm25-ranking.md) | Tier 5 | BM25, storage, explain | 3 / Phase 3 | shipped |
| 22 | MCP stdio/TCP transport | [mcp-server.md](specs/mcp-server.md) | Tier 6 | MCP in-memory | 6 / Phase 6 | shipped |
| 23 | MCP resources | [mcp-server.md](specs/mcp-server.md) | Tier 6 | MCP transport | 6 / Phase 6 | shipped |
| 24 | MCP watch reload | [watch-mode.md](specs/watch-mode.md), [mcp-server.md](specs/mcp-server.md) | Tier 6 | incremental sync, MCP persistent | 4 / Phase 3 | shipped |
| 25 | Release automation | [release-automation.md](specs/release-automation.md) | Tier 7 | contract, CI | 7 / P1 | shipped |
| 26 | Bundle export | [bundle-export.md](specs/bundle-export.md) | Tier 7 | storage, privacy, contract | 7 / P1 | shipped |
| 27 | Multiple bundle sources | [multi-bundle.md](specs/multi-bundle.md) | Tier 7 | storage, operations, contract | 7 / P2 | shipped |
| 28 | MCP multiple sources | [multi-bundle.md](specs/multi-bundle.md) | Tier 6 | multi-bundle CLI, MCP resources | 7 / P3 | shipped |
| 29 | Performance and maintainability | [optimization.md](specs/optimization.md) | Tier 7 | all packages | 7 / P3 | shipped |
| 30 | Global configuration | [configuration.md](specs/configuration.md) | Tier 7 | CLI, contract, optimization | 8 / P2 | shipped |
| 31 | Pluggable scoring | [extension-scoring.md](specs/extension-scoring.md) | Tier 7 | search, extension IPC, contract | 0.7 / P1 | shipped |
| 32 | Extension data API | [extension-data.md](specs/extension-data.md) | Tier 7 | extension IPC, storage, contract | 0.7 / P1 | shipped |
| 33 | User-level installers | [release-automation.md](specs/release-automation.md) | Tier 7 | release automation | 9 / P1 | shipped |
| 34 | AI vision and embeddings | [kumonosu-ai-plugin.md](specs/kumonosu-ai-plugin.md) | Tier 7 | extension runner, contract | 9 / P1 | shipped |
| 35 | Generic blob assets | [blob-assets.md](specs/blob-assets.md) | Tier 7 | parser, storage, contract, extension IPC | 9 / P1 | shipped |
| 36 | Image knowledge extension | [kumonosu-image.md](specs/kumonosu-image.md) | Tier 7 | blob assets, AI vision | 9 / P1 | shipped |
| 37 | Embeddings and semantic search | [embeddings.md](specs/embeddings.md) | Tier 7 | AI embeddings, storage, search, contract | 9 / P1 | shipped |
| 38 | Codec extensions | [codec-extensions.md](specs/codec-extensions.md) | Tier 7 | compression, extension runner, storage | 9 / P1 | shipped |
| 39 | Workspace and source registry | [workspace.md](specs/workspace.md) | Tier 8 | multi-bundle, storage, MCP, watch | 10 / P1 | shipped |
| 40 | Watch event delivery (`fsnotify`) | [watch-mode.md](specs/watch-mode.md) | Tier 5 | watch mode, incremental sync | Post-1.0 | shipped |
| 41 | 1.0 stability gate and issue policy | [stability-gate.md](specs/stability-gate.md) | Tier 9 | release readiness, issue tracker | 1.0 / P1 | shipped |
| 42 | Code knowledge extension | [kumonosu-code.md](specs/kumonosu-code.md) | Tier 10 | blob assets, extension IPC, graph, project analysis | 0.8 / P1 | shipped |
| 43 | Git source provider | [kumonosu-git.md](specs/kumonosu-git.md) | Tier 11 | workspace, extension IPC, graph, source cache | 0.9 / P1 | shipped |
| 44 | Generic extension output boundary | [extension-output-boundary.md](specs/extension-output-boundary.md) | Tier 12 | extension IPC, graph, contract, storage | 0.11 / P1 | shipped |
| 45 | Keyword and fuzzy search | [keyword-fuzzy-search.md](specs/keyword-fuzzy-search.md) | Tier 2, Tier 3 | parser, graph | 0 / Phase 1 | shipped |
| 46 | OKF bundle parser | [okf-bundle-parser.md](specs/okf-bundle-parser.md) | Tier 1 | none | 0 / Wave 0 | shipped |
| 47 | Node graph engine | [node-graph-engine.md](specs/node-graph-engine.md) | Tier 2 | OKF bundle parser | 0 / Wave 0 | shipped |
| 48 | Search field filters | [search-field-filters.md](specs/search-field-filters.md) | Tier 15 | keyword and fuzzy search, BM25 | 0.12 / Tier 15 | shipped |
| 49 | Graph export formats | [graph-export.md](specs/graph-export.md) | Tier 15 | node graph engine, relate | 0.12 / Tier 15 | shipped |
| 50 | SARIF audit output | [sarif-output.md](specs/sarif-output.md) | Tier 15 | kumonosu audit | 0.13 / Tier 15 | shipped |
| 51 | Enrichment caching | [enrichment-caching.md](specs/enrichment-caching.md) | Tier 15 | extension IPC, storage | 0.13 / Tier 15 | shipped |
| 52 | Extension authoring guide | [extension-authoring.md](specs/extension-authoring.md) | Tier 14 | extension IPC, codec extensions | 0.13 / Tier 14 | shipped |
| 53 | Extension conformance check | [extension-ipc.md](specs/extension-ipc.md) | Tier 14 | extension runner, codec extensions | 0.11 / Tier 14 | shipped |
| 54 | Bundle-local extension trust gate | [extension-ipc.md](specs/extension-ipc.md) | Tier 14 | extension runner | 0.13 / Tier 14 | shipped |
| 55 | Batched extension envelopes | [extension-ipc.md](specs/extension-ipc.md) | Tier 14 | extension runner | 0.13 / Tier 14 | shipped |
| 56 | Parallel extension invocations | [extension-ipc.md](specs/extension-ipc.md) | Tier 14 | batched envelopes | 0.13 / Tier 14 | shipped |
| 57 | Source snapshot diff | [source-diff.md](specs/source-diff.md) | Tier 11 | kumonosu-git, source protocol | 0.12 / Tier 11 | shipped |
| 58 | Pluggable tokenizer role | [tokenizer.md](specs/tokenizer.md) | Tier 15 | BM25, extension runner | 0.13 / Tier 15 | shipped |
| 59 | Document move with link rewriting | [document-move.md](specs/document-move.md) | Tier 15 | parser, graph, storage | 0.13 / Tier 15 | shipped |
| 60 | Per-type frontmatter schemas | [per-type-schemas.md](specs/per-type-schemas.md) | Tier 15 | parser, audit, ingest | 0.13 / Tier 15 | shipped |
| 61 | Stored knowledge writes | [stored-knowledge.md](specs/stored-knowledge.md) | Tier 15 | persistent storage, operations, MCP, export | 0.14 / Tier 15 | shipped |
| 62 | SQLite-authoritative persistence | [sqlite-authoritative-persistence.md](specs/sqlite-authoritative-persistence.md) | Tier 16 | SQLite storage, search, privacy, operations, MCP | 0.14 / Tier 16 | shipped |
| 63 | In-memory read cache | [in-memory-read-cache.md](specs/in-memory-read-cache.md) | Tier 16 | SQLite-authoritative persistence | 0.14 / Tier 16 | shipped |
| 64 | Mandatory SQLite interface migration | [mandatory-sqlite-interface-migration.md](specs/mandatory-sqlite-interface-migration.md) | Tier 16 | SQLite-authoritative persistence, ADR 0021 | 0.14 / Tier 16 | shipped |
| 65 | MCP default write access | [mcp-default-write.md](specs/mcp-default-write.md) | Tier 17 | MCP server, stored knowledge, SQLite persistence | 0.14 / Tier 17 | shipped |
| 66 | Hybrid search with keyword | [hybrid-search-keyword.md](specs/hybrid-search-keyword.md) | Tier 17 | keyword/fuzzy/BM25 search, explain, calibration | 0.14 / Tier 17 | shipped |
| 67 | MCP tool surface consolidation | [mcp-tool-surface.md](specs/mcp-tool-surface.md) | Tier 17 | MCP server, resources, agent tool selection | 0.14 / Tier 17 | shipped |
| 68 | Knowledge UI integration | [knowledge-ui-integration.md](specs/knowledge-ui-integration.md) | Tier 18 | stored knowledge, SQLite persistence, MCP server, privacy | Tier 18 | planned |

Rules:

- A feature may have several specs only when the behavior is genuinely shared (introspection types,
  sensitive MCP); the first listed spec owns the contract.
- A spec may own several features only when they share one delivery boundary (storage/sync,
  extension runner, MCP in-memory/persistent).
- If a feature is added to the roadmap without a spec and backlog row, the register is incomplete.
- Delivery gate means the phase in which the feature's acceptance criteria must pass before the
  phase is considered done.

### Feature Dependency Map

The phases below are not arbitrary; they follow this dependency graph.

| Feature | Hard dependencies | Enables |
| --- | --- | --- |
| Introspection contract types | `contract/v1`, operations | audit, relate, explain, MCP tool schemas |
| `kumonosu relate` (shipped) | graph, contract | graph workflows, MCP relate |
| `kumonosu audit` (shipped) | parser validation, graph, root index, contract | CI docs gate, MCP audit, privacy key checks |
| `kumonosu explain` (shipped) | search scoring internals, contract | ranking debugging, calibration, MCP explain |
| Permissive ingestion (shipped) | parser/validation | ingestion of dirty Markdown trees |
| SQLite storage | parser, graph, contract | sync, BM25, compression, privacy storage, MCP persistent |
| Incremental sync (shipped) | storage, parser, graph | watch, enrichment, MCP persistent |
| Watch mode | incremental sync | live MCP reload |
| Watch event delivery (`fsnotify`) | watch mode, incremental sync | lower idle watch CPU and I/O |
| BM25 lexical ranking (shipped) | storage/FTS5, search contract, calibration | BM25 hybrid ranking |
| Compression | storage | memory/body budgets |
| Privacy directives | parser, storage, search, CLI, contract, key resolver | decrypt, audit key checks, sensitive MCP, crypto plugins |
| Extension runner | operations/contract | enrichment, rerank, AI and crypto plugins |
| Enrichment extension | sync + extension runner | persisted enrichment metadata |
| Rerank extension | search + extension runner | optional ranking |
| AI plugin | extension runner | inferred keywords, embeddings |
| External crypto plugins | privacy + extension runner | Age, Vault, KMS |
| MCP in-memory | operations + relate/audit/explain | in-memory agent retrieval |
| MCP persistent | MCP in-memory + storage/sync/watch/privacy | persistent, sensitive-aware MCP |
| Workspace and source registry | multi-bundle + storage + MCP + watch | dynamic multi-source serving, CLI/MCP parity |
| SQLite-authoritative persistence | SQLite storage, search, privacy, operations, MCP | in-memory read cache, mandatory SQLite interface migration |
| In-memory read cache | SQLite-authoritative persistence | none |
| Mandatory SQLite interface migration | SQLite-authoritative persistence, ADR 0021 | docs, CI and release migration |
| MCP default write access | MCP server, stored knowledge, SQLite persistence | agent write workflow |
| Hybrid search with keyword | keyword/fuzzy search, BM25, explain, calibration | default search behavior |
| MCP tool surface consolidation | MCP server, resources, ADR 0023 default write | agent tool selection |

```text
contract/v1
  ├── okf parser ──┬── graph ──┬── relate
  │                │           ├── audit
  │                │           └── path/show/backlinks
  │                ├── permissive ingestion
  │                └── storage/sqlite ──┬── sync ──┬── watch
  │                                      │          └── enrichment
  │                                      ├── BM25
  │                                      └── compression
  ├── search (keyword/fuzzy/hybrid) ──┬── explain
  │                                   ├── privacy search rules
  │                                   └── rerank
  └── operations ──┬── CLI
                   ├── MCP in-memory
                   └── extension runner ──┬── AI plugin
                                          └── external crypto
privacy directives ──┬── show --decrypt
                     ├── audit --verify-keys
                     ├── sensitive MCP
                     └── crypto plugins
```

### Topological Execution Order

**Wave 0 — shipped:** parser, graph, keyword/fuzzy search, CLI, calibration.

**Wave 1 — introspection and adoption (parallel):**

- contract types for audit/relate/explain,
- `kumonosu relate`,
- `kumonosu audit`,
- `kumonosu explain`,
- permissive ingestion.

**Wave 2 — storage foundation:**

- SQLite storage.

**Wave 3 — storage consumers (parallel):**

- incremental sync,
- BM25 lexical ranking, calibration and explain evidence,
- compression,
- MCP in-memory (independent of persistence; can be pulled earlier if desired).

**Wave 4 — lifecycle and privacy:**

- watch mode (shipped),
- privacy directives (after storage + search),
- `show --decrypt` and `audit --verify-keys`.

**Wave 5 — extensions:**

- extension runner,
- enrichment (after sync),
- rerank (after search),
- sensitive MCP policies (shipped).

**Wave 6 — ecosystem and persistent MCP:**

- AI plugin (shipped),
- external crypto plugins (shipped),
- MCP persistent with storage/watch/privacy.

**Wave 7 — delivery and data portability (priority order):**

1. release automation (shipped),
2. bundle export (raw with confirmation, encrypted; shipped),
3. multiple bundle sources (aliases and merged search; CLI and MCP shipped).

**Wave 8 — optimization program (qualitative first, then measured):**

- maintainability refactors and analysis gates (shipped),
- UX optimization (help, errors, safety, config paths/provenance, pinned machine output,
  feedback, onboarding, completion and local-first trust; shipped),
- benchmarks and budgets (corpus, harness, baseline and regression-gate CI shipped),
- time/space hotspots (O4 slices, zstd pooling, key-resolution caching, compact postings and
  O5 space tuning shipped; all latency, memory and space budgets pass),
- continuous performance gate (delivered).

**Wave 9 — media and embeddings:**

1. `kumonosu-ai` vision and embedding requests,
2. generic blob assets and content metadata,
3. codec extensions and the zstd-only compression policy,
4. durable embeddings and `vec0` spaces,
5. `kumonosu-image` as the first blob consumer,
6. semantic search, retrieval and release integration.

Release order: `kumonosu-ai v0.8.0` → `kumonosu-codec-lz4 v0.8.0` → `kumonosu v0.8.0` →
`kumonosu-code v0.8.0` → `kumonosu-image v0.8.0` → `kumonosu-skills v0.8.0`. The tag and verification record
lives in [release-checklist.md](release-checklist.md).

**Wave 10 — workspaces and dynamic sources:**

1. workspace manifest and persisted source registry,
2. `kumonosu workspace` and `kumonosu source` commands,
3. `kumonosu mcp --workspace` with runtime source re-reconciliation,
4. multi-source watch and single-writer index ownership.

Spec: [Workspace and Source Registry](specs/workspace.md); ADR
[0007](architecture/adr/0007-workspace-and-source-registry.md). Status: accepted/stable; shipped in
v0.7.0 (schema v8 registry, workspace/source CLI, `--workspace` writes, MCP re-reconciliation and
single-writer index ownership).

**Wave 11 — code knowledge:**

1. core media type preservation and extension-provided graph relations,
2. project analysis protocol and `kumonosu-code` file documents,
3. Go and Python parsing with lexical fallback,
4. remaining languages and cross-file relations,
5. optional symbol documents, external dependency documents and export manifests.

Spec: [Kumonosu Code Extension](specs/kumonosu-code.md). Status: stable specification; shipped in v0.8.0.
Core contract decision:
[ADR 0010](architecture/adr/0010-extension-provided-graph-relations-and-project-analysis.md).

**Wave 12 — git sources:**

1. source-provider extension contract and snapshot cache,
2. local and remote git URI resolution with commit pinning,
3. repository node with README body, description and provenance,
4. workspace source provenance and read-only MCP resources,
5. manifest-backed monorepo `Project` and `ExternalPackage` nodes with `depends_on` edges,
6. opt-in commit history and deterministic host URLs.

Spec: [Kumonosu Git Source Extension](specs/kumonosu-git.md). Status: stable specification; decision
[ADR 0011](architecture/adr/0011-git-repositories-as-source-providers.md). Local and remote
acquisition, commit pinning, repository nodes, manifest projects/dependencies, opt-in history and
offline cache reuse are implemented and released in `kumonosu v0.9.0` and `kumonosu-git v0.9.0`.

Release order: `kumonosu v0.9.0` → `kumonosu-git v0.9.0`. The tag and verification record lives in
[release-checklist.md](release-checklist.md).

**Wave 13 — generic extension output boundary:**

1. manifest-declared document and artifact namespaces,
2. generic synthetic documents, relations and scope containment,
3. extension relation-kind registry and default traversal policy,
4. opaque provider options and source metadata,
5. generic artifact export and MCP provenance,
6. legacy adapters, producer migration and removal.

Spec: [Generic Extension Output Boundary](specs/extension-output-boundary.md). Status: stable
specification; decision
[ADR 0012](architecture/adr/0012-extension-owned-documents-and-opaque-options.md). Core descriptor
application, artifact persistence/export, relation-default policy, opaque provider options, generic
source metadata and a non-git fixture are implemented and the legacy adapters are removed.
Descriptor-capable `kumonosu-git >= 0.11.0` and `kumonosu-code >= 0.11.0` are required.

**Critical path:**

```text
contract/v1 -> parser/graph/search -> storage/sqlite -> sync -> BM25 -> privacy -> extension runner -> MCP persistent
```

`audit`, `relate`, `explain`, permissive ingestion, compression and MCP in-memory are parallel
tracks, not prerequisites for the critical path.

### Phase 1 — Core search (shipped)

- Mandatory keywords validation.
- In-memory keyword/fuzzy/hybrid top-K search.
- Link resolution and BFS pathfinding.
- Calibration suite (current floors: NDCG@10 ≥ 0.97, MRR@10 ≥ 1.0).
- Pure Go CLI with contract goldens.

### Phase 2 — Introspection and adoption (complete)

- `kumonosu audit` (shipped): bundle conformance, graph validation, keyword/index consistency.
- `kumonosu relate` (shipped): bounded graph neighborhoods by depth and direction.
- `kumonosu explain` (shipped): per-token, per-field score decomposition.
- Permissive ingestion mode (shipped): warn instead of fail on dirty Markdown trees.

Specs: [audit](specs/kumonosu-audit.md), [relate](specs/kumonosu-relate.md),
[explain](specs/kumonosu-explain.md), [permissive ingestion](specs/permissive-ingestion.md).

### Phase 3 — Persistent storage and sync (0.7)

- Pure-Go SQLite (`modernc.org/sqlite`) in WAL mode.
- Default bundle-scoped database at `~/.kumonosu/index.db`.
- `kumonosu ingest`, `kumonosu rebuild`, `kumonosu sync` and `--mode bm25` shipped.
- `sha256` content hashes, cascading graph updates and a polling watch loop shipped; `fsnotify`
  event delivery with polling fallback is implemented on `main` (register #40).
- Body compression: text-readable content is raw, binary blobs use zstd by default, and LZ4/other
  codecs are extension-provided in 0.7; `kumonosu sync --watch` and `kumonosu mcp --watch` are wired;
  posting lists use delta-encoded varints and all measured 10k budgets pass.

Specs: [Storage & Sync](specs/storage-and-sync.md),
[Watch Mode](specs/watch-mode.md), [BM25 Ranking](specs/bm25-ranking.md),
[Compression](specs/compression.md).

### Phase 4 — Privacy primitives (complete)

- Standard-library `aes-256-gcm`, `sha256`, `hmac-sha256` (shipped).
- Frontmatter and inline privacy directives (shipped).
- Key resolution via environment and `.kumonosu/security.yaml` (shipped).
- Audit key-availability checks (shipped).

Specs: [Privacy Directives](specs/privacy-directives.md),
[Privacy & Extensions](architecture/privacy-and-extensions.md).

### Phase 5 — Extension architecture (complete)

- `kumonosu-<name>` subprocess plugins over `kumonosu.cli/v1` stdio (shipped).
- Enrichment during ingest, rebuild and sync (shipped).
- Reranking, pluggable scoring, embeddings, codecs, project analysis and git source providers
  (shipped).
- Conformance checks, requirement enforcement and the descriptor minimum (shipped in 0.11).
- Role declarations, the trust gate, batching and parallel invocation (0.12).
- Optional [`kumonosu-ai`](https://github.com/prulloac/kumonosu-ai) plugin for local/cloud keyword
  extraction and embeddings.
- External crypto providers (Age, Vault, KMS).

Specs: [Extension Subprocess IPC](specs/extension-ipc.md),
[Privacy & Extensions](architecture/privacy-and-extensions.md),
[Kumonosu AI Extension](specs/kumonosu-ai-plugin.md),
[External Crypto Providers](specs/external-crypto-providers.md).

### Phase 6 — MCP server (0.7)

- TCP MCP server over operations.
- Bind to persistent storage and support watch-based reload (shipped).
- Tools: `kumonosu_search`, `kumonosu_explain`, `kumonosu_show`, `kumonosu_list`, `kumonosu_graph`,
  `kumonosu_audit`, plus default single-bundle `kumonosu_store`; legacy tools remain callable aliases.
- Strict sensitive-data boundary; encrypted fields require explicit opt-in (shipped).
- M4 polish (request-rate limits, metrics/logging and service examples) is post-1.0 work and is not
  scheduled.

Spec: [MCP Server](specs/mcp-server.md).

The operations layer makes MCP transport-independent; it can be pulled earlier than Phase 6 if
needed.

## 9. Quality Gates and Runtime

### Versioning Policy

- **Product:** the current release is stated once, in the status line at the top of this document.
  Every feature marked `shipped` in the register ships in the current release line; `stretch` and
  `deferred` items do not. Phases are internal delivery waves, not
  separate releases. 1.0 is the stability milestone, not a separate feature set.
- **Contract:** `kumonosu.contract/v1` is authoritative. Until 1.0.0 it may still evolve in place;
  after 1.0.0, breaking changes require `contract/v2`. Additive fields and enum values remain
  allowed throughout.
- **CLI and extensions:** `kumonosu.cli/v1` is authoritative. Additive messages and fields are allowed
  before and after 1.0; breaking changes after 1.0 require `kumonosu.cli/v2`.
- **Storage:** the SQLite schema uses `PRAGMA user_version` with explicit migrations, independent of
  the product and contract versions.
- **Feature status:** the roadmap uses `shipped`, `stretch`, `deferred`, `planned` and `in progress`; the backlog
  uses pipeline states. 1.0 is a stability claim, not a feature label.

### 1.0 Stability Gate

1.0.0 opens only after **30 consecutive days** without a declared defect on `main` and without a new
minor or patch release, with no open `confirmed-defect` issue in `prulloac/kumonosu`. Only the Kumonosu
repository accepts issues; the other product repositories are closed and point here. The full rule,
supported issue types and triage timeline are in
[1.0 Stability Gate and Issue Policy](specs/stability-gate.md). The current window started on
**2026-12-31**, the date `v0.15.0` was tagged; the earliest 1.0.0 date is **2027-01-30**. Every
new minor or patch release resets the window to its publication date.

### Quality gates

- `go test -race ./...`
- `go vet ./...`
- `gofmt`
- contract goldens regenerate with zero drift
- `TestCalibration` baseline
- `go run ./cmd/docs-lint`
- Markdown lint in CI

### Runtime and packaging

- Go 1.27 module.
- Pure Go binary: `go build -o kumonosu ./cmd/kumonosu`.
- Zero CGO in core and SQLite (`modernc.org/sqlite`).
- No Node, Bun, Python or UI runtime dependencies.
- `kumonosu.cli/v1` is authoritative across CLI, MCP and extensions.

## 10. Limitations and Non-Goals

- The core remains in-memory-first; 0.7 includes optional SQLite persistence. It is not an
  enterprise search cluster.
- Core semantic search ships in 0.7 through local embeddings and `vec0` KNN; no external vector
  database or ANN cluster.
- No custom retrieval engines or external index plugins. Pluggable scoring reorders a bounded core
  candidate set; the opt-in tokenizer role supplies stems and query expansions.
- Core does not interpret media. It stores opaque blobs and generic metadata; extensions provide
  image, video, audio and PDF semantics.
- Stemming and synonyms are opt-in through the tokenizer role ([ADR 0018](architecture/adr/0018-pluggable-tokenizer-role.md));
  the default tokenizer is unchanged.
- No native PDF/HTML/web parsing; extensions may ingest them as opaque blobs.
- Bundles stay read-only except `kumonosu mv`, which moves one document and rewrites its relative links
  and `related` ids ([ADR 0019](architecture/adr/0019-document-move-with-link-rewriting.md)).
- No HTTP REST API.
- No browser UI, mount server, renderer or lens.
- No multi-tenant remote MCP hosting.

## 11. Use Cases

- Documentation reliability gates.
- Service catalogs, ownership and runbooks.
- Incident response under degraded conditions.
- Compliance/policy/control mapping.
- Data catalogs and lineage.
- ADR/architecture knowledge.
- Offline and air-gapped field knowledge.
- Curriculum/prerequisite graphs.
- Local retrieval for agents and MCP clients.

## 12. Specifications

- [Keyword + Fuzzy Search](specs/keyword-fuzzy-search.md)
- [Kumonosu Audit](specs/kumonosu-audit.md)
- [Kumonosu Relate](specs/kumonosu-relate.md)
- [Kumonosu Explain](specs/kumonosu-explain.md)
- [Permissive Ingestion](specs/permissive-ingestion.md)
- [Storage & Sync](specs/storage-and-sync.md)
- [Watch Mode](specs/watch-mode.md)
- [BM25 Ranking](specs/bm25-ranking.md)
- [Compression](specs/compression.md)
- [Privacy Directives](specs/privacy-directives.md)
- [Extension Subprocess IPC](specs/extension-ipc.md)
- [Release Automation](specs/release-automation.md)
- [Bundle Export](specs/bundle-export.md)
- [Multiple Bundle Sources](specs/multi-bundle.md)
- [Workspace and Source Registry](specs/workspace.md)
- [Extension Data API](specs/extension-data.md)
- [Pluggable Scoring](specs/extension-scoring.md)
- [Performance and Maintainability](specs/optimization.md)
- [Configuration](specs/configuration.md)
- [Node Graph Engine](specs/node-graph-engine.md)
- [OKF Bundle Parser](specs/okf-bundle-parser.md)
- [Release Readiness](specs/release-readiness.md)
- [1.0 Stability Gate and Issue Policy](specs/stability-gate.md)
- [Kumonosu Code Extension](specs/kumonosu-code.md)
- [Privacy & Extensions](architecture/privacy-and-extensions.md)
- [External Crypto Providers](specs/external-crypto-providers.md)
- [Kumonosu AI Extension](specs/kumonosu-ai-plugin.md)
- [Generic Blob Assets](specs/blob-assets.md)
- [Kumonosu Image Extension](specs/kumonosu-image.md)
- [Embeddings](specs/embeddings.md)
- [Codec Extensions](specs/codec-extensions.md)
- [ADR 0003: Extension Protocol Ownership and kumonosu-ai Extraction](architecture/adr/0003-extension-protocol-ownership-and-kumonosu-ai-extraction.md)
- [ADR 0004: Generic Blob Assets and Content Metadata](architecture/adr/0004-generic-blob-assets-and-content-metadata.md)
- [ADR 0005: Embeddings and CGo-Free vec0 Index](architecture/adr/0005-embeddings-and-cgo-free-vec0-index.md)
- [ADR 0006: Codec Extensions and zstd-only Core](architecture/adr/0006-codec-extensions-and-zstd-only-core.md)
- [ADR 0007: Workspace and Source Registry](architecture/adr/0007-workspace-and-source-registry.md)
- [ADR 0008: Agent Skills as a Standalone Distribution](architecture/adr/0008-agent-skills-standalone-distribution.md)
- [MCP Server](specs/mcp-server.md)
- [MCP Sensitive Access](specs/mcp-sensitive.md)
- [SQLite-Authoritative Persistence](specs/sqlite-authoritative-persistence.md)
- [In-Memory Read Cache](specs/in-memory-read-cache.md)
- [Mandatory SQLite Interface Migration](specs/mandatory-sqlite-interface-migration.md)
- [ADR 0021: SQLite as the Sole Persistence Layer](architecture/adr/0021-sqlite-sole-persistence-layer.md)
- [ADR 0022: In-Memory Read Cache](architecture/adr/0022-in-memory-read-cache.md)
- [MCP Default Write Access](specs/mcp-default-write.md)
- [Hybrid Search with Keyword](specs/hybrid-search-keyword.md)
- [ADR 0023: Enable MCP Knowledge Writes by Default](architecture/adr/0023-mcp-write-default.md)
- [ADR 0024: Default Hybrid Search Includes Keyword](architecture/adr/0024-hybrid-search-keyword.md)
- [MCP Tool Surface Consolidation](specs/mcp-tool-surface.md)
- [Architecture](architecture/index.md)
- [Backlog](backlog.md)
