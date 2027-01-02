"""Shared metadata and paths for the Kumonosu HTML documentation site."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "html-src"
OUT_DIR = ROOT / "html"

SNAPSHOT = "kumonosu dd51591 · docs 4760e21"
UPDATED = "19 December 2026"

PAGES = [
    {
        "slug": "index",
        "group": "Start",
        "nav": "Overview",
        "title": "Kumonosu Documentation",
        "lede": "A local-first related-document database for OKF bundles — understand what Kumonosu does, how it works under the hood, and how to put it to work.",
    },
    {
        "slug": "getting-started",
        "group": "Start",
        "nav": "Getting started",
        "title": "Getting started with Kumonosu",
        "lede": "Install one static binary, ingest a bundle of Markdown documents, and go from a folder of notes to calibrated search results in two commands.",
    },
    {
        "slug": "capabilities",
        "group": "Start",
        "nav": "Capabilities",
        "title": "What Kumonosu can do",
        "lede": "From OKF parsing and weighted search to persistent storage, privacy directives, code analysis and MCP integration — a map of shipped capabilities and the problems they solve.",
    },
    {
        "slug": "architecture",
        "group": "Understand",
        "nav": "Architecture",
        "title": "How Kumonosu is built",
        "lede": "A single static CLI wrapped around a transport-neutral operations core, a local engine, pure-Go SQLite storage and optional subprocess extensions.",
    },
    {
        "slug": "data-schema",
        "group": "Understand",
        "nav": "Data & schema",
        "title": "Data model and SQLite schema",
        "lede": "How OKF documents become concepts, links, searchable indexes and durable SQLite rows — with every table, index, JSON shape and migration from schema v1 to v13.",
    },
    {
        "slug": "search-ranking",
        "group": "Understand",
        "nav": "Search & ranking",
        "title": "Search, ranking and explanations",
        "lede": "Keyword, weighted fuzzy, BM25, hybrid and semantic search are separate, inspectable signals. Here is exactly how each score is computed and how to debug it.",
    },
    {
        "slug": "extensions",
        "group": "Extend & integrate",
        "nav": "Extensions",
        "title": "Extension ecosystem",
        "lede": "Kumonosu stays small by running optional capabilities as standalone kumonosu-<name> subprocesses: enrichment, reranking, scoring, tokenizers, codecs, embeddings, source providers and crypto providers.",
    },
    {
        "slug": "mcp",
        "group": "Extend & integrate",
        "nav": "MCP server",
        "title": "MCP server and agent integration",
        "lede": "Expose Kumonosu's read-only knowledge operations — plus opt-in stored knowledge writes and sensitive access — to agents over stdio or TCP.",
    },
    {
        "slug": "guides",
        "group": "Extend & integrate",
        "nav": "Workflows & recipes",
        "title": "Workflows and recipes",
        "lede": "Practical patterns for personal knowledge, team runbooks, codebases, sensitive documents, multi-repository workspaces, AI enrichment and agent tooling.",
    },
    {
        "slug": "reference",
        "group": "Reference",
        "nav": "CLI & API reference",
        "title": "CLI, configuration and contract reference",
        "lede": "Every command, global flag, exit code, error code, config key, environment variable, envelope shape and MCP/extension surface in one place.",
    },
]

GROUP_ORDER = ["Start", "Understand", "Extend & integrate", "Reference"]


def page_by_slug(slug: str) -> dict:
    for page in PAGES:
        if page["slug"] == slug:
            return page
    raise KeyError(slug)


def out_path(slug: str) -> Path:
    return OUT_DIR / f"{slug}.html"


def src_path(slug: str) -> Path:
    return SRC_DIR / f"{slug}.html"
