#!/usr/bin/env python3
"""Build the static Kumonosu HTML documentation from html-src fragments."""

from __future__ import annotations

import html
import json
import re
import sys
import unicodedata
from pathlib import Path

from html_site import (
    GROUP_ORDER,
    OUT_DIR,
    PAGES,
    SNAPSHOT,
    SRC_DIR,
    UPDATED,
    out_path,
    page_by_slug,
    src_path,
)

HEADING_RE = re.compile(r"<h([23])([^>]*)>(.*?)</h\1>", re.IGNORECASE | re.DOTALL)
TAG_RE = re.compile(r"<[^>]+>")
ID_RE = re.compile(r"""\bid\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)
CLASS_RE = re.compile(r"""\bclass\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)
WS_RE = re.compile(r"\s+")
SLUG_RE = re.compile(r"[^a-z0-9]+")

BRAND_SVG = """<svg viewBox="0 0 64 64" width="24" height="24" aria-hidden="true">
  <g fill="none" stroke-linecap="round" stroke-width="4.6">
    <path d="M15 18c8 5 10 23 4 30" stroke="#6ac7b6"/>
    <path d="M29 14c-5 9-4 26 4 36" stroke="#e8b27f"/>
    <path d="M44 17c7 8 5 22-3 30" stroke="#6ac7b6"/>
    <path d="M15 38c9 5 21 5 31-1" stroke="#e8b27f" opacity=".9"/>
    <path d="M18 25c8 6 18 8 29 3" stroke="#d6e5de" opacity=".85"/>
  </g>
</svg>"""

SEARCH_SVG = """<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>"""

MOON_SVG = """<svg class="theme-moon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.5 14.2A8.5 8.5 0 0 1 9.8 3.5a8.5 8.5 0 1 0 10.7 10.7Z"/></svg>"""

SUN_SVG = """<svg class="theme-sun" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2v2.2M12 19.8V22M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M2 12h2.2M19.8 12H22M4.9 19.1l1.6-1.6M17.5 6.5l1.6-1.6"/></svg>"""


def plain_text(fragment: str) -> str:
    text = TAG_RE.sub(" ", fragment)
    return WS_RE.sub(" ", html.unescape(text)).strip()


VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
TOC_EXCLUDE_CLASSES = {"card", "cards", "callout", "diagram", "stat-grid", "stat", "keyvals", "metric", "figure"}


def excluded_heading_offsets(fragment: str) -> set[int]:
    """Find h2/h3 offsets nested inside cards/callouts/diagrams so they stay out of the TOC."""
    excluded: set[int] = set()
    stack: list[tuple[str, set[str]]] = []
    for token in re.finditer(r"<[^>]+>", fragment):
        text = token.group(0)
        if text.startswith("<!--") or text.startswith("<!"):
            continue
        if text.startswith("</"):
            name = re.match(r"</\s*([a-zA-Z0-9]+)", text)
            if not name:
                continue
            tag = name.group(1).lower()
            for index in range(len(stack) - 1, -1, -1):
                if stack[index][0] == tag:
                    del stack[index:]
                    break
            continue
        opening = re.match(r"<\s*([a-zA-Z][a-zA-Z0-9:-]*)", text)
        if not opening:
            continue
        tag = opening.group(1).lower()
        class_match = CLASS_RE.search(text)
        classes = set((class_match.group(1) or class_match.group(2) or "").split()) if class_match else set()
        if tag in ("h2", "h3"):
            if any(classes_here & TOC_EXCLUDE_CLASSES for _, classes_here in stack):
                excluded.add(token.start())
        if not text.rstrip().endswith("/>") and tag not in VOID_TAGS:
            stack.append((tag, classes))
    return excluded


def heading_id(text: str, used: set[str]) -> str:
    normalized = unicodedata.normalize("NFKD", plain_text(text)).encode("ascii", "ignore").decode("ascii")
    base = SLUG_RE.sub("-", normalized.lower()).strip("-") or "section"
    candidate = base
    suffix = 2
    while candidate in used:
        candidate = f"{base}-{suffix}"
        suffix += 1
    used.add(candidate)
    return candidate


def process_fragment(slug: str, fragment: str) -> tuple[str, list[dict], list[dict]]:
    fragment = fragment.strip() + "\n"
    for forbidden in ("<html", "<head", "<body", "<main", "<h1", "<script", "<style"):
        if re.search(forbidden, fragment, re.IGNORECASE):
            raise ValueError(f"{slug}: fragment must not contain {forbidden}> (the builder provides the shell)")
    excluded = excluded_heading_offsets(fragment)
    matches = [match for match in HEADING_RE.finditer(fragment) if match.start() not in excluded]
    if not matches:
        raise ValueError(f"{slug}: fragment needs at least one <h2> heading")
    used_ids: set[str] = set()
    headings: list[dict] = []
    parent_h2 = ""
    for match_index, match in enumerate(matches):
        level = int(match.group(1))
        attrs = match.group(2)
        raw_text = match.group(3)
        text = plain_text(raw_text)
        id_match = ID_RE.search(attrs)
        explicit = ((id_match.group(1) or id_match.group(2)) if id_match else "").strip()
        if explicit and explicit not in used_ids:
            ident = explicit
            used_ids.add(ident)
        else:
            ident = heading_id(text, used_ids)
        if level == 2:
            parent_h2 = text
        body_end = matches[match_index + 1].start() if match_index + 1 < len(matches) else len(fragment)
        section_text = plain_text(fragment[match.end():body_end])
        if len(section_text) > 1400:
            section_text = section_text[:1400].rsplit(" ", 1)[0] + "…"
        search = {
            "page": page_by_slug(slug)["nav"],
            "title": text,
            "section": "" if level == 2 else parent_h2,
            "href": f"{slug}.html#{ident}",
            "text": section_text,
            "kind": "section" if level == 2 else "subsection",
        }
        headings.append({
            "level": level,
            "id": ident,
            "text": text,
            "raw_text": raw_text,
            "attrs": attrs,
            "search": search,
        })

    # Rebuild the fragment with canonical ids and permalink anchors.
    parts: list[str] = []
    cursor = 0
    for match, heading in zip(matches, headings):
        parts.append(fragment[cursor:match.start()])
        extras = ""
        if heading["attrs"].strip():
            attrs = ID_RE.sub("", heading["attrs"]).strip()
            if attrs:
                extras = " " + attrs
        anchor = (
            f'<a class="anchor" href="#{html.escape(heading["id"], quote=True)}" '
            f'aria-label="Permalink to {html.escape(heading["text"], quote=True)}">#</a>'
        )
        parts.append(
            f'<h{heading["level"]} id="{html.escape(heading["id"], quote=True)}"{extras}>'
            f'{heading["raw_text"]}{anchor}</h{heading["level"]}>'
        )
        cursor = match.end()
    parts.append(fragment[cursor:])
    transformed = "".join(parts)
    page_title = page_by_slug(slug)["title"]
    toc = [
        {"level": h["level"], "id": h["id"], "text": h["text"]}
        for h in headings
        if h["text"] != page_title
    ]
    search_entries = [h["search"] for h in headings if h["text"] != page_title]
    transformed = enhance_tables(transformed)
    return transformed, toc, search_entries


TABLE_WRAP_RE = re.compile(r'<div class="table-wrap"([^>]*)>')
TH_RE = re.compile(r"<th(?![^>]*\bscope\s*=)([^>]*)>", re.IGNORECASE)


def enhance_tables(fragment: str) -> str:
    """Add accessible scope/region attributes to tables without changing their content."""
    fragment = TH_RE.sub(lambda match: f'<th scope="col"{match.group(1)}>', fragment)
    wrappers = list(TABLE_WRAP_RE.finditer(fragment))
    if not wrappers:
        return fragment
    heading_matches = [
        (match.start(), plain_text(match.group(3)))
        for match in HEADING_RE.finditer(fragment)
        if match.start() not in excluded_heading_offsets(fragment)
    ]
    pieces: list[str] = []
    cursor = 0
    for match in wrappers:
        attrs = match.group(1)
        preceding = [text for position, text in heading_matches if position < match.start()]
        label = f"{preceding[-1]} table" if preceding else "Data table"
        additions = ""
        if "role=" not in attrs:
            additions += ' role="region"'
        if "tabindex=" not in attrs:
            additions += ' tabindex="0"'
        if "aria-label=" not in attrs:
            additions += f' aria-label="{html.escape(label, quote=True)}"'
        pieces.append(fragment[cursor:match.start()])
        pieces.append(f'<div class="table-wrap"{attrs}{additions}>')
        cursor = match.end()
    pieces.append(fragment[cursor:])
    return "".join(pieces)


def render_page(page: dict, index: int) -> tuple[str, list[dict]]:
    slug = page["slug"]
    source = src_path(slug)
    if not source.exists():
        raise FileNotFoundError(f"missing fragment: {source}")
    fragment = source.read_text(encoding="utf-8")
    article, toc, search_entries = process_fragment(slug, fragment)
    page_entry = {
        "page": page["nav"],
        "title": page["title"],
        "section": "",
        "href": f"{slug}.html",
        "text": (page["lede"] + " " + plain_text(fragment))[:900],
        "kind": "page",
    }
    search_entries = [page_entry] + search_entries

    page_num = {p["slug"]: i for i, p in enumerate(PAGES)}
    current = page_num[slug]
    prev_page = PAGES[current - 1] if current > 0 else None
    next_page = PAGES[current + 1] if current + 1 < len(PAGES) else None

    nav_html = []
    number = 0
    for group in GROUP_ORDER:
        group_pages = [p for p in PAGES if p["group"] == group]
        if not group_pages:
            continue
        links = []
        for item in group_pages:
            number += 1
            current_attr = ' aria-current="page"' if item["slug"] == slug else ""
            links.append(
                f'<a class="nav-link" href="{item["slug"]}.html"{current_attr}>'
                f'<span class="nav-num">{number:02d}</span><span>{html.escape(item["nav"])}</span></a>'
            )
        nav_html.append(
            f'<div class="nav-group"><p class="nav-group-label">{html.escape(group)}</p>'
            f'<div class="nav-links">{"".join(links)}</div></div>'
        )

    toc_html = "\n".join(
        f'<a class="level-{entry["level"]}" href="#{html.escape(entry["id"], quote=True)}">'
        f'{html.escape(entry["text"])}</a>'
        for entry in toc
    )

    prev_html = '<span></span>'
    if prev_page:
        prev_html = (
            f'<a class="prev" href="{prev_page["slug"]}.html"><span class="dir">← Previous</span>'
            f'<span class="title">{html.escape(prev_page["nav"])}</span></a>'
        )
    next_html = '<span></span>'
    if next_page:
        next_html = (
            f'<a class="next" href="{next_page["slug"]}.html"><span class="dir">Next →</span>'
            f'<span class="title">{html.escape(next_page["nav"])}</span></a>'
        )

    title_full = (
        "Kumonosu Documentation — local-first OKF knowledge base"
        if page["slug"] == "index"
        else f'{page["title"]} · Kumonosu Documentation'
    )
    document = f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title_full)}</title>
  <meta name="description" content="{html.escape(page["lede"], quote=True)}">
  <meta name="color-scheme" content="light dark">
  <link rel="icon" href="assets/mark.svg" type="image/svg+xml">
  <script>
    (function () {{
      document.documentElement.classList.add("js");
      try {{
        var stored = localStorage.getItem("kumonosu-docs-theme");
        var theme = stored === "light" || stored === "dark" ? stored :
          (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
        document.documentElement.dataset.theme = theme;
      }} catch (error) {{
        document.documentElement.dataset.theme = "light";
      }}
    }})();
  </script>
  <link rel="stylesheet" href="assets/docs.css">
</head>
<body>
<a class="skip-link" href="#main">Skip to content</a>
<div class="site-shell">
  <aside class="sidebar" id="sidebar" aria-label="Documentation navigation">
    <a class="brand" href="index.html" aria-label="Kumonosu documentation home">
      <span class="brand-mark">{BRAND_SVG}</span>
      <span class="brand-text">
        <span class="brand-name">Kumonosu</span>
        <span class="brand-sub">Documentation</span>
      </span>
    </a>
    <nav class="nav-tree" aria-label="Documentation pages">
      {"".join(nav_html)}
    </nav>
    <div class="sidebar-footer">
      <p><strong>Local-first by design.</strong> Offline docs with no telemetry, external fonts or CDN assets.</p>
      <p>Snapshot: <code>{html.escape(SNAPSHOT)}</code><br>Updated {html.escape(UPDATED)}</p>
    </div>
  </aside>
  <div class="page-shell">
    <header class="topbar">
      <button class="nav-toggle" id="nav-toggle" type="button" aria-controls="sidebar" aria-expanded="false">☰ Menu</button>
      <nav class="breadcrumbs" aria-label="Breadcrumb">
        <a href="index.html">Docs</a>
        <span class="sep crumb-group">/</span>
        <span class="crumb-group">{html.escape(page["group"])}</span>
        <span class="sep sep-group">/</span>
        <span class="current" aria-current="page">{html.escape(page["nav"])}</span>
      </nav>
      <div class="topbar-actions">
        <button class="search-trigger" id="search-open" type="button" aria-label="Search documentation" title="Search documentation" aria-haspopup="dialog" aria-controls="search-modal">
          {SEARCH_SVG}<span>Search documentation…</span><kbd>/</kbd>
        </button>
        <button class="icon-btn" id="theme-toggle" type="button" aria-label="Toggle color theme" title="Toggle color theme">
          {MOON_SVG}{SUN_SVG}
        </button>
      </div>
    </header>
    <main class="content" id="main" tabindex="-1">
      <header class="page-header">
        <p class="eyebrow">{html.escape(page["group"])} · {index:02d} / {len(PAGES):02d}</p>
        <h1>{html.escape(page["title"])}</h1>
        <p class="lede">{html.escape(page["lede"])}</p>
        <div class="page-meta">
          <span class="meta-pill">{html.escape(SNAPSHOT)}</span>
          <span class="meta-pill">Updated {html.escape(UPDATED)}</span>
          <span class="meta-pill">Static · accessible · offline</span>
        </div>
      </header>
      <div class="content-grid">
        <article class="prose" id="article">
{article}
        </article>
        <aside class="toc" aria-label="On this page">
          <p class="toc-title">On this page</p>
          <nav id="toc-nav" aria-label="Section navigation">
{toc_html}
          </nav>
        </aside>
      </div>
      <nav class="page-nav" aria-label="Previous and next pages">
        {prev_html}
        {next_html}
      </nav>
      <footer class="site-footer">
        <p><strong>Kumonosu documentation</strong> · Snapshot {html.escape(SNAPSHOT)} · Updated {html.escape(UPDATED)}. This site runs entirely offline.</p>
        <p>Behavioral contracts live in <a href="https://github.com/prulloac/kumonosu-docs/tree/main/specs">kumonosu-docs/specs</a>; implementation and tests live in <a href="https://github.com/prulloac/kumonosu">prulloac/kumonosu</a>. Report documentation issues in the Kumonosu issue tracker.</p>
      </footer>
    </main>
  </div>
</div>
<div class="nav-scrim" id="nav-scrim" hidden></div>
<div class="search-modal" id="search-modal" hidden>
  <div class="search-dialog" role="dialog" aria-modal="true" aria-labelledby="search-title">
    <div class="search-head">
      {SEARCH_SVG}
      <h2 class="sr-only" id="search-title">Search documentation</h2>
      <input id="search-input" type="search" placeholder="Search features, commands, tables, concepts…" autocomplete="off" spellcheck="false" role="combobox" aria-label="Search documentation" aria-autocomplete="list" aria-expanded="true" aria-controls="search-results" aria-activedescendant="">
      <button class="search-close" id="search-close" type="button" aria-label="Close search">Esc</button>
    </div>
    <div class="search-results" id="search-results" role="listbox" aria-label="Search results"></div>
    <p class="sr-only" id="search-status" role="status" aria-live="polite"></p>
    <div class="search-foot">
      <span>↑ ↓ navigate</span><span>Enter open</span><span>Esc close</span><span>Works offline</span>
    </div>
  </div>
</div>
<script src="assets/search-index.js"></script>
<script src="assets/docs.js" defer></script>
</body>
</html>
'''
    return document, search_entries


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "assets").mkdir(parents=True, exist_ok=True)
    all_search: list[dict] = []
    for index, page in enumerate(PAGES, start=1):
        document, entries = render_page(page, index)
        destination = out_path(page["slug"])
        destination.write_text(document, encoding="utf-8")
        all_search.extend(entries)
    search_js = "window.KUMONOSU_DOCS_SEARCH = " + json.dumps(all_search, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (OUT_DIR / "assets" / "search-index.js").write_text(search_js, encoding="utf-8")
    print(f"built {len(PAGES)} HTML pages and {len(all_search)} search entries into {OUT_DIR}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001 - clear CLI error
        print(f"build_html_docs: {error}", file=sys.stderr)
        raise SystemExit(1)
