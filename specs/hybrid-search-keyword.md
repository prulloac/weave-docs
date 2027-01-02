---
type: specification
title: "Hybrid Search with Keyword"
description: "Makes hybrid the default search mode everywhere and blends frontmatter keyword matching with normalized BM25 and fuzzy scoring."
tags:
  - "specification"
  - "search"
  - "hybrid"
  - "keyword"
  - "bm25"
  - "mcp"
status: draft
---

# Specification: Hybrid Search with Keyword

## 1. Overview

Hybrid is the default search mode for CLI, MCP and configuration, and hybrid
ranking uses three signals: frontmatter keyword matches, normalized BM25 lexical
ranking and weighted fuzzy token similarity. The legacy omitted-mode
keyword+fuzzy path is removed. The durable decision is
[ADR 0024](../architecture/adr/0024-hybrid-search-keyword.md).

## 2. Goals and Non-Goals

- Make omitted `--mode` / omitted MCP `mode` / default `search_mode` all resolve
  to the same hybrid algorithm.
- Include keyword matches in hybrid candidates, scores and explanation evidence.
- Keep explicit `keyword`, `fuzzy`, `bm25` and `semantic` modes available.
- Keep scoring deterministic, calibrated and inspectable.

Non-goals:

- Changing keyword, fuzzy or BM25 formulas within their own modes.
- Adding semantic vectors to hybrid.
- Changing the MCP tool count or read-tool consolidation.
- Changing privacy exclusions or tokenizer protocol semantics.

## 3. Contracts

### 3.1 Default mode resolution

| Surface | Omitted mode behavior |
| --- | --- |
| CLI `kumonosu search` | Resolves to hybrid |
| CLI `kumonosu explain` | Resolves to hybrid |
| MCP `kumonosu_search` / `kumonosu_explain` | Resolves to hybrid |
| Config `search_mode` default | `hybrid` uses the same hybrid algorithm |
| Explicit `--mode` keyword, fuzzy, bm25 or semantic | Unchanged dedicated mode behavior |

The former snapshot quirk where omitted mode used legacy keyword+fuzzy while
reporting `mode: "hybrid"` is removed.

### 3.2 Hybrid scoring

- Hybrid candidates are the union of the keyword, BM25 and fuzzy top-K lists
  (deduplicated by document ID, deterministic order).
- Each component score is normalized to `[0,1]` using its existing per-mode
  normalization:
  - keyword score from exact/prefix keyword matching;
  - normalized BM25 score (raw BM25 divided by best raw hit);
  - normalized fuzzy score from field-weighted token similarity.
- The hybrid total is a deterministic weighted blend of the three normalized
  components: `total_score = 0.20 * keyword_score + 0.40 * lexical_score + 0.40 * fuzzy_score`.
  The weights are calibration-owned constants (`HybridKeywordWeight`,
  `HybridLexicalWeight`, `HybridFuzzyWeight`) recorded in `engine/search`,
  this specification and `engine/search/testdata/calibration.json`.
- Tie-breaking remains score descending, then document ID ascending (and source
  ordering in multi-source merges), deterministic across runs.

### 3.3 Result and explain shape

- `SearchResponse` continues to include `keyword`, `fuzzy`, `hybrid` and
  `lexical` lists for hybrid queries; `HybridHit` carries `keyword_score`,
  `lexical_score`, `fuzzy_score`, `total_score`, matched keywords/fields and
  snippet as applicable.
- `ExplainResult` for hybrid includes keyword token evidence, BM25 lexical
  evidence, fuzzy field evidence and the hybrid weights/total.
- No existing result fields are removed; any additive fields update schemas,
  goldens and `schema-diff`.

### 3.4 Calibration and performance

- The labeled calibration corpus records the hybrid weights and keyword-aware
  hybrid cases. The main baseline is `NDCG@10 >= 0.97`, `MRR@10 >= 1.0`
  (measured `0.9766 / 1.0`); the BM25 hybrid baseline is `NDCG@10 >= 0.98`,
  `MRR@10 >= 1.0` (measured `0.9853 / 1.0`). BM25-only calibration remains
  `0.7 / 0.6`.
- Keep component scores rounded to four decimals and deterministic.
- Hybrid latency remains covered by `cmd/bench` and the Wave 5 budget; any
  release verification records the current 10k measurement.

## Ownership

Product paths are relative to the `kumonosu` repository; documentation changes in
`kumonosu-docs` are controller-owned.

| Slice | Paths | Symbols | Notes |
| --- | --- | --- | --- |
| `search-core` | `engine/search/**` | hybrid scoring, calibration helpers, similarity/weights | `serialized: includes calibration testdata and baseline updates` |
| `sqlite-hybrid` | `storage/sqlite/**` | keyword/BM25/fuzzy persistent query helpers and hybrid assembly | — |
| `operations-search` | `engine/operations/**`, `mcp/**` | default-mode dispatch, search/explain response assembly | — |
| `docs-bdd` | `README.md`, `docs/**` | search/MCP/explain docs and BDD scenarios | `serialized: after behavior lands` |

## Design

1. Define one hybrid scoring function in `engine/search` that accepts keyword,
   lexical and fuzzy hit lists and returns deterministic `HybridHit` ordering and
   scores; keep explicit modes on their existing paths.
2. Route omitted/`hybrid` mode through persistent hybrid search for CLI and MCP;
   remove the legacy `CombineHybrid` fallback from default search. Keep
   `explain` on the same hybrid formula and evidence.
3. Update calibration and golden outputs; document the final weights and
   evidence fields in the existing search specs/manual/BDD.
4. Preserve privacy behavior: encrypted docs excluded, tokenized/hashed aliases
   handled by BM25 query expansion, persistent fuzzy postings restricted to
   `privacy_policy='none'`.

## Testing

- Default omitted mode equals explicit `hybrid` on CLI and MCP for the same
  bundle/query/top-K.
- Hybrid includes keyword-only matches that BM25/fuzzy alone would miss, and
  component lists/scores are present in responses and explain evidence.
- Explicit keyword, fuzzy, bm25 and semantic modes keep their existing results.
- Calibration NDCG@K/MRR@K floors and deterministic goldens pass; hybrid
  latency stays within budget.
- MCP tool schema/dispatch, CLI help/config tests, docs-lint and Markdown checks
  pass.

## Acceptance Criteria

1. Omitted mode and explicit hybrid are identical across CLI, MCP and config.
2. Hybrid ranks using keyword + normalized BM25 + fuzzy and exposes all three
   component scores/evidence.
3. Explicit non-hybrid modes and privacy exclusions remain correct.
4. Calibration, performance, goldens, contract and docs checks pass.

## Resolved questions

- **H1 — hybrid weights:** `0.20 keyword + 0.40 normalized BM25 + 0.40 fuzzy`
  are the calibration-owned constants, exported as `HybridKeywordWeight`,
  `HybridLexicalWeight` and `HybridFuzzyWeight`.
- **H2 — keyword normalization:** keyword scores use the existing per-hit
  exact `1.0` / prefix `0.75` values directly before blending.
- **H3 — MCP evidence shape:** no new contract fields were needed;
  `kumonosu_explain` populates existing keyword, lexical and fuzzy evidence plus
  `hybrid.keyword_weight`, `hybrid.lexical_weight` and `hybrid.fuzzy_weight`.

## Related Documents

- [ADR 0024: Default Hybrid Search Includes Keyword](../architecture/adr/0024-hybrid-search-keyword.md)
- [Keyword + Fuzzy Search](keyword-fuzzy-search.md)
- [BM25 Ranking](bm25-ranking.md)
- [Kumonosu Explain](kumonosu-explain.md)
- [MCP Server](mcp-server.md)
- [Configuration](configuration.md)
- [ROADMAP](../ROADMAP.md)
