---
type: Integration Contract
title: "Integration Contracts"
description: "CLI-first contracts for documents with mandatory keywords, graph navigation and keyword/fuzzy/hybrid search."
tags:
  - "architecture"
  - "integration"
  - "cli"
  - "search"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-10-25T00:00:00Z"
status: draft
---

# Integration Contracts

The primary integration contract is **CLI I/O**. There is no HTTP, DOM or presentation contract.
The UI is retired by [ADR 0001](../adr/0001-keyword-fuzzy-search-and-ui-retirement.md).

## 1. CLI Contract

### Commands

The canonical command surface lives in [ROADMAP §4](../../ROADMAP.md) and the
[CLI layer](../layers/cli-go.md); this contract applies to every command family. The stable
families are:

```text
contract · parse · graph · search · list · show · backlinks · path
audit · relate · explain
ingest · rebuild · sync · export
workspace · source · embeddings · codecs · extensions · config · completion
mcp · version
```

Guarantees:

- stdout is one JSON envelope in `--json` mode.
- stderr is diagnostics.
- Exit codes: 0 success, 1 runtime/no match, 2 usage/confirmation, 3 permission/privacy.
- No network, daemon or UI.
- Bundle reads use `~/.kumonosu/index.db` by default; `--db <file>`, `KUMONOSU_DB` or config `db`
  selects another database. There is no transient/no-DB mode.
- An unindexed bundle returns `BUNDLE_NOT_INDEXED`; missing databases are `INVALID_REQUEST`.
- Parse cache enabled by default; `--no-cache` disables it.

### Envelope

Success:

```json
{
  "contract": "kumonosu.contract/v1",
  "cli": "kumonosu.cli/v1",
  "ok": true,
  "result": {}
}
```

Failure:

```json
{
  "contract": "kumonosu.contract/v1",
  "cli": "kumonosu.cli/v1",
  "ok": false,
  "error": {
    "code": "INVALID_REQUEST",
    "message": "top_k must be between 1 and 100",
    "details": {"top_k": 0}
  }
}
```

## 2. Document Contract

Concept documents require:

- `type`: non-empty string.
- `keywords`: non-empty list of non-empty strings.

Missing keywords produce `has_keywords: false` and `validation.valid: false`. The document remains
available for graph navigation and fuzzy search, but never appears in keyword results.

See [Contract layer](../layers/contract.md) for full fields.

## 3. Search Contract

`search` returns:

```json
{
  "query": "oauth tokn",
  "mode": "hybrid",
  "top_k": 10,
  "keyword": [],
  "fuzzy": [],
  "hybrid": [],
  "lexical": [],
  "semantic": []
}
```

- `mode` is `keyword`, `fuzzy`, `hybrid`, `bm25` or `semantic`.
- Top-K default 10; valid range 1..100.
- Keyword, fuzzy and hybrid lists are independently capped; `lexical` and `semantic` are additive.
- Keyword exact = 1.0, prefix = 0.75, AND across query tokens.
- Fuzzy weights: title 1.00, description 0.60, body 0.30.
- Hybrid = keyword 0.20 + normalized BM25 0.40 + fuzzy 0.40; explicit keyword/fuzzy keep auxiliary 0.50/0.50.
- Scores are deterministic and rounded to four decimals.
- `find` is removed.

## 4. Go Package API

Optional for Go hosts:

```go
eng, err := engine.Open(ctx, root, engine.Options{})
response, err := eng.Search("oauth", contractv1.SearchHybrid, 10)

server, err := mcp.New(operations.New(version, engine.Options{}), mcp.Options{Bundle: root, DB: dbPath})
result, err := server.Call(ctx, "kumonosu_search", map[string]any{"query": "oauth"})
```

Guarantees:

- `Open` parses once; queries are read-only and concurrency-safe.
- Search returns the same `SearchResponse` as the CLI.
- The CLI remains the compatibility promise; the Go API follows module semver.

## 5. Filesystem Contract

| Rule | Guarantee |
| --- | --- |
| Input | OKF v0.2 bundle directory |
| Required | `type` and `keywords` |
| Reserved | `index.md`, `log.md` |
| Encoding | UTF-8; invalid files reported and skipped |
| Symlinks | Files followed; directories one level with cycle guard |
| Writes | Never write into the target bundle |
| Cache | Optional, outside the target tree |
| Database | Default `~/.kumonosu/index.db`, bundle-scoped; never written into the source bundle |

## Compatibility

| Component | Contract | CLI |
| --- | --- | --- |
| Go engine v1 | v1 | n/a |
| Go operations v1 | v1 | `kumonosu.cli/v1` |
| Go CLI v1 | v1 | `kumonosu.cli/v1` |
| Old TypeScript/UI | retired | removed |

## Related Documents

- [ADR 0001](../adr/0001-keyword-fuzzy-search-and-ui-retirement.md)
- [Contract layer](../layers/contract.md)
- [Operations layer](../layers/operations.md)
- [CLI layer](../layers/cli-go.md)
- [Engine layer](../layers/engine-go.md)
- [Keyword + Fuzzy Search spec](../../specs/keyword-fuzzy-search.md)
- [Integration testing](testing.md)
