---
type: Architecture Decision Record
title: "ADR 0024: Default Hybrid Search Includes Keyword"
description: "Make hybrid the default search mode everywhere and include frontmatter keyword matching alongside normalized BM25 and fuzzy scoring in the hybrid ranking."
tags:
  - "architecture"
  - "search"
  - "hybrid"
  - "keyword"
  - "mcp"
status: accepted
---

# ADR 0024: Default Hybrid Search Includes Keyword

## Context

The current persistent search path has two hybrid behaviors:

- an omitted CLI/MCP mode uses legacy keyword + fuzzy scoring and reports
  `mode: "hybrid"`; and
- an explicit `--mode hybrid` (or MCP `"mode":"hybrid"`) uses 50/50 normalized
  BM25 + fuzzy, with no keyword component.

That split makes the default mode surprising and prevents agents and CLI users
from benefiting from curated frontmatter keyword matches in hybrid results.
The owner has decided that hybrid must be the default and that hybrid must also
use keyword search.

## Decision

1. **Hybrid is the default search mode.** An omitted `--mode` in the CLI, an
   omitted `mode` in MCP `kumonosu_search`, and the default config `search_mode`
   all resolve to the same hybrid algorithm. The legacy omitted-mode
   keyword+fuzzy path is removed.
2. **Hybrid includes keyword, BM25 and fuzzy signals.** Hybrid candidates are
   the union of the keyword, BM25 and fuzzy top-K lists. Each component is
   normalized to `[0,1]`; the hybrid score is a deterministic weighted blend of
   keyword, normalized BM25 and fuzzy scores. Exact weights are calibration
   constants fixed in the hybrid search specification and calibration corpus.
3. **Keep component evidence visible.** `SearchResponse` continues to expose
   keyword, fuzzy, hybrid and lexical hit lists and `HybridHit` component
   scores; `keyword_score`, `lexical_score`, `fuzzy_score` and `total_score` are
   populated consistently. `kumonosu_explain` includes keyword, BM25 and fuzzy
   evidence and the hybrid weights.
4. **One default everywhere.** CLI `search`, MCP `kumonosu_search`, `kumonosu_explain`
   defaults and `search_mode: hybrid` use this hybrid path. There is no
   omitted-mode compatibility quirk; the behavior is covered by deterministic
   tests and calibration.
5. **Re-baseline calibration explicitly.** Including keyword changes ranking
   output; the NDCG@K and MRR@K calibration corpus and committed baselines must
   be reviewed and updated together with the formula. Existing keyword/BM25/fuzzy
   mode behavior remains available through explicit modes.
6. **Contract and documentation updates.** Add any required additive evidence
   fields to schemas/goldens; update CLI/MCP/help/config/search/explain docs,
   manual, BDD scenarios and release notes. The change is a behavior-breaking
   default change in the pre-1.0 line and must be called out in release notes.

## Alternatives Considered

| Alternative | Decision |
| --- | --- |
| Keep legacy keyword+fuzzy as default and require explicit hybrid | Rejected by the owner: default should be the strongest hybrid ranking |
| Keep explicit hybrid as BM25+fuzzy only | Rejected: curated keyword matches should contribute to hybrid ranking |
| Use keyword only as a tie-breaker | Rejected: keyword matches should materially affect ranking and evidence |
| Make every mode use keyword | Rejected: keyword-only, BM25-only and fuzzy-only modes remain useful diagnostics |
| Introduce a new `--mode` name | Rejected: `hybrid` is the natural and documented default |

## Consequences

**Positive**

- Default search is consistent across CLI, MCP and configuration.
- Curated keywords, lexical full-text matching and typo-tolerant fuzzy matching
  contribute to one ranking.
- Explain output gives agents a complete picture of why a hit ranked.

**Negative / risks**

- Rankings change for existing default searches; calibration and golden results
  must be reviewed and updated.
- More component lists and scoring work per hybrid query; performance budgets
  must be re-measured.
- Hybrid weights require calibration judgment and must not silently drift.
- Existing documentation and tests asserting the omitted-mode keyword+fuzzy
  quirk must be updated.

## Revisit criteria

Revisit the weights if calibration shows a component consistently degrades
NDCG@K or MRR@K, or if hybrid latency exceeds the published budget after the
new component is included.

## Related Documents

- [Hybrid Search with Keyword](../../specs/hybrid-search-keyword.md)
- [Keyword + Fuzzy Search](../../specs/keyword-fuzzy-search.md)
- [BM25 Ranking](../../specs/bm25-ranking.md)
- [Kumonosu Explain](../../specs/kumonosu-explain.md)
- [MCP Server](../../specs/mcp-server.md)
- [ROADMAP](../../ROADMAP.md)
