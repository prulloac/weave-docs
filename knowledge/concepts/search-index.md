---
type: Concept
title: "Keyword + Fuzzy Search"
description: "In-memory keyword and weighted fuzzy search over related OKF documents, returning keyword, fuzzy and hybrid top-K results."
tags:
  - "architecture"
  - "search"
  - "fuzzy"
  - "keywords"
  - "index"
  - "offline"
generated:
  by: opencode/big-pickle
  at: "2026-08-06T00:00:00Z"
verified:
  - by: "human:developer"
    at: "2026-08-06T00:00:00Z"
status: draft
---

# Keyword + Fuzzy Search

## Summary

Kumonosu keeps an in-memory search index beside the graph. Search has two dimensions: mandatory
frontmatter keywords and weighted fuzzy matching over title, description and body. Every query
returns top-K results.

## Details & Contracts

| Contract | Guarantee |
| --- | --- |
| Keyword input | Required `keywords` frontmatter list |
| Keyword matching | Exact token (1.0) or prefix (0.75), AND across query tokens |
| Fuzzy fields | Title 1.00, description 0.60, body 0.30 |
| Fuzzy similarity | Normalized Levenshtein and trigram Dice, maximum |
| Modes | `keyword`, `fuzzy`, `hybrid` (plus `bm25`/`semantic` in core) |
| Default mode | `hybrid` (keyword 0.20 + normalized BM25 0.40 + fuzzy 0.40) |
| Result shape | Keyword, fuzzy and hybrid top-K lists with component scores |
| Default K | 10; maximum 100 |
| Operational mode | SQLite-persisted read model with bounded cache, offline, deterministic |
| Calibration | Labeled corpus with NDCG@K and MRR@K baselines |

Documents missing keywords are invalid for the Kumonosu profile: they remain available for graph
navigation and fuzzy search but never appear in keyword results.

## Related Concepts

- Indexes [OKF Bundle](okf-bundle.md)
- Built alongside [Node Graph Engine](node-graph-engine.md)
- Specified by [Keyword + Fuzzy Search](../../specs/keyword-fuzzy-search.md)
- Implements [Kumonosu Vision](kumonosu-vision.md)
