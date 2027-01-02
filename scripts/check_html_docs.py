#!/usr/bin/env python3
"""Validate the generated Kumonosu HTML documentation and its fragments."""

from __future__ import annotations

import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from build_html_docs import render_page
from html_site import OUT_DIR, PAGES, page_by_slug, out_path

SKIP_PREFIXES = ("http://", "https://", "mailto:", "tel:", "data:", "javascript:")


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.duplicate_ids: list[str] = []
        self.links: list[tuple[str, str]] = []
        self.assets: list[tuple[str, str]] = []
        self.headings: list[tuple[int, str]] = []
        self.title = ""
        self.has_viewport = False
        self.has_description = False
        self.lang = ""
        self.main_ids: list[str] = []
        self.main_attrs: dict[str, str] = {}
        self.nav_links = 0
        self.active_nav_links = 0
        self.article_links: list[str] = []
        self.aria_refs: list[tuple[str, str]] = []
        self.inline_handlers: list[str] = []
        self.table_wraps = 0
        self.bad_table_wraps: list[str] = []
        self.table_count = 0
        self.th_missing_scope = 0
        self.ids_ordered: list[str] = []
        self._in_title = False
        self._in_article = 0
        self._heading_level: int | None = None
        self._heading_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        if tag == "html":
            self.lang = values.get("lang", "")
        if tag == "title":
            self._in_title = True
        if tag == "meta" and values.get("name") == "viewport":
            self.has_viewport = True
        if tag == "meta" and values.get("name") == "description":
            self.has_description = True
        if tag == "main":
            self.main_ids.append(values.get("id", ""))
            self.main_attrs = values
        if tag == "article":
            self._in_article += 1
        if tag == "div" and "table-wrap" in values.get("class", "").split():
            self.table_wraps += 1
            missing = [name for name in ("role", "tabindex", "aria-label") if not values.get(name)]
            if missing:
                self.bad_table_wraps.append(",".join(missing))
        if tag == "table":
            self.table_count += 1
        if tag == "th" and not values.get("scope"):
            self.th_missing_scope += 1
        for key, value in values.items():
            if key.startswith("on"):
                self.inline_handlers.append(key)
            if key in ("aria-labelledby", "aria-controls", "aria-describedby"):
                for ident in value.split():
                    self.aria_refs.append((key, ident))
        if tag in ("h1", "h2", "h3", "h4"):
            self._heading_level = int(tag[1])
            self._heading_text = []
        if tag == "script" and "src" in values:
            self.assets.append(("script", values["src"]))
        if tag == "link" and values.get("rel") in ("stylesheet", "icon"):
            self.assets.append((values.get("rel", "link"), values.get("href", "")))
        if tag == "img" and "src" in values:
            self.assets.append(("img", values["src"]))
        if tag == "a":
            self.links.append(("href", values.get("href", "")))
            if self._in_article > 0:
                self.article_links.append(values.get("href", ""))
            classes = values.get("class", "").split()
            if "nav-link" in classes:
                self.nav_links += 1
                if values.get("aria-current") == "page":
                    self.active_nav_links += 1
        if "id" in values:
            ident = values["id"]
            self.ids_ordered.append(ident)
            if ident in self.ids:
                self.duplicate_ids.append(ident)
            else:
                self.ids.append(ident)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag == "article" and self._in_article > 0:
            self._in_article -= 1
        if tag in ("h1", "h2", "h3", "h4"):
            if self._heading_level is not None:
                text = " ".join("".join(self._heading_text).split())
                if text:
                    self.headings.append((self._heading_level, text))
            self._heading_level = None
            self._heading_text = []

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title += data
        if self._heading_level is not None:
            self._heading_text.append(data)


def parse_page(path: Path) -> PageParser:
    parser = PageParser()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    return parser


def local_target_exists(base: Path, raw: str) -> tuple[bool, str]:
    target = raw.split("#", 1)[0].split("?", 1)[0]
    if not target:
        return True, ""
    resolved = (base / unquote(target)).resolve()
    try:
        resolved.relative_to(base.resolve())
    except ValueError:
        return False, target
    return resolved.exists() and resolved.is_file(), target


def main() -> int:
    errors: list[str] = []
    pages = {page["slug"]: page for page in PAGES}
    expected_search: list[dict] = []
    parsed: dict[str, PageParser] = {}
    graph: dict[str, set[str]] = {slug: set() for slug in pages}
    content_graph: dict[str, set[str]] = {slug: set() for slug in pages}
    pending_links: dict[str, list[str]] = {}

    for index, page in enumerate(PAGES, start=1):
        slug = page["slug"]
        path = out_path(slug)
        if not path.exists():
            errors.append(f"{path.name}: missing generated page")
            continue
        expected, entries = render_page(page, index)
        expected_search.extend(entries)
        if path.read_text(encoding="utf-8") != expected:
            errors.append(f"{path.name}: out of date with html-src/{slug}.html (run scripts/build_html_docs.py)")
        parser = parse_page(path)
        parsed[slug] = parser
        if parser.lang != "en":
            errors.append(f"{path.name}: <html lang> must be 'en'")
        if not parser.has_viewport:
            errors.append(f"{path.name}: missing viewport meta")
        if not parser.has_description:
            errors.append(f"{path.name}: missing description meta")
        if not parser.title.strip():
            errors.append(f"{path.name}: missing title")
        if parser.main_ids != ["main"]:
            errors.append(f"{path.name}: expected exactly <main id=\"main\">, got {parser.main_ids}")
        if parser.main_attrs.get("tabindex") != "-1":
            errors.append(f"{path.name}: <main id=\"main\"> must have tabindex=\"-1\" for the skip link")
        if parser.inline_handlers:
            errors.append(f"{path.name}: inline event handlers found: {', '.join(sorted(set(parser.inline_handlers)))}")
        if parser.table_wraps != parser.table_count:
            errors.append(f"{path.name}: {parser.table_count} tables but {parser.table_wraps} table-wrap regions")
        if parser.bad_table_wraps:
            errors.append(f"{path.name}: table-wrap missing attributes: {parser.bad_table_wraps[:3]}")
        if parser.th_missing_scope:
            errors.append(f"{path.name}: {parser.th_missing_scope} <th> cells lack scope")
        id_set = set(parser.ids)
        for key, ident in parser.aria_refs:
            if ident not in id_set:
                errors.append(f"{path.name}: {key} references missing id {ident!r}")
        for expected_id in ("search-open", "search-modal", "search-input", "search-results", "nav-toggle", "nav-scrim"):
            if expected_id not in id_set:
                errors.append(f"{path.name}: missing required control #{expected_id}")
        if "aria-label=\"Search documentation\"" not in path.read_text(encoding="utf-8"):
            errors.append(f"{path.name}: search control lacks an accessible name")
        if parser.duplicate_ids:
            errors.append(f"{path.name}: duplicate ids {', '.join(parser.duplicate_ids)}")
        h1s = [text for level, text in parser.headings if level == 1]
        if len(h1s) != 1:
            errors.append(f"{path.name}: expected exactly one h1, got {len(h1s)}")
        h2s = [text for level, text in parser.headings if level == 2]
        if not h2s:
            errors.append(f"{path.name}: expected at least one h2 heading")
        if parser.nav_links != len(PAGES):
            errors.append(f"{path.name}: expected {len(PAGES)} sidebar nav links, got {parser.nav_links}")
        if parser.active_nav_links != 1:
            errors.append(f"{path.name}: expected exactly one active nav link, got {parser.active_nav_links}")

        for kind, raw in parser.assets:
            if not raw:
                errors.append(f"{path.name}: empty {kind} asset")
                continue
            lowered = raw.lower()
            if lowered.startswith(("http://", "https://", "//")):
                errors.append(f"{path.name}: external asset {raw} (docs must work offline)")
                continue
            if lowered.startswith("data:"):
                continue
            exists, target = local_target_exists(OUT_DIR, raw)
            if not exists:
                errors.append(f"{path.name}: missing {kind} asset {raw}")
            if any(part in target for part in ("http://", "https://")):
                errors.append(f"{path.name}: malformed asset path {raw}")

        pending_links[slug] = [raw for _kind, raw in parser.links]

    for slug, path_name in ((page["slug"], f'{page["slug"]}.html') for page in PAGES):
        parser = parsed.get(slug)
        if parser is None:
            continue
        for raw in pending_links.get(slug, []):
            if not raw:
                errors.append(f"{path_name}: empty link")
                continue
            lowered = raw.lower()
            if lowered.startswith(SKIP_PREFIXES):
                continue
            if raw.startswith("#"):
                if raw[1:] and raw[1:] not in parser.ids:
                    errors.append(f"{path_name}: broken in-page link {raw}")
                continue
            exists, target = local_target_exists(OUT_DIR, raw)
            if not exists:
                errors.append(f"{path_name}: broken local link {raw}")
                continue
            parts = urlsplit(raw)
            target_name = Path(unquote(parts.path)).name
            if target_name.endswith(".html") and target_name[:-5] in pages:
                target_slug = target_name[:-5]
                graph[slug].add(target_slug)
                if parts.fragment:
                    target_parser = parsed.get(target_slug)
                    if target_parser is not None and unquote(parts.fragment) not in target_parser.ids:
                        errors.append(f"{path_name}: broken anchor {raw}")

    # Build content-only reachability graph from links inside <article>.
    for slug, parser in parsed.items():
        for raw in parser.article_links:
            if not raw or raw.startswith("#") or raw.lower().startswith(SKIP_PREFIXES):
                continue
            target_name = Path(unquote(urlsplit(raw).path)).name
            if target_name.endswith(".html") and target_name[:-5] in pages:
                content_graph[slug].add(target_name[:-5])

    # Validate page titles/lede from metadata.
    for slug, page in pages.items():
        parser = parsed.get(slug)
        if parser is None:
            continue
        if page["title"] not in parser.title:
            errors.append(f"{slug}.html: title does not include page title {page['title']!r}")

    # Every page must be reachable from index.html through article content links.
    if "index" in content_graph:
        reachable = {"index"}
        stack = ["index"]
        while stack:
            current = stack.pop()
            for target in content_graph.get(current, set()):
                if target in pages and target not in reachable:
                    reachable.add(target)
                    stack.append(target)
        for slug in sorted(set(pages) - reachable):
            errors.append(f"{slug}.html: page is not reachable from index.html article links")

    # Verify generated search index matches fragments and has no broken hrefs.
    search_path = OUT_DIR / "assets" / "search-index.js"
    expected_search_js = (
        "window.KUMONOSU_DOCS_SEARCH = "
        + json.dumps(expected_search, ensure_ascii=False, separators=(",", ":"))
        + ";\n"
    )
    if not search_path.exists():
        errors.append("assets/search-index.js: missing generated search index")
    elif search_path.read_text(encoding="utf-8") != expected_search_js:
        errors.append("assets/search-index.js: out of date (run scripts/build_html_docs.py)")
    seen_search: set[tuple[str, str, str]] = set()
    for entry in expected_search:
        parts = urlsplit(entry["href"])
        slug = Path(parts.path).stem
        if slug not in pages:
            errors.append(f"search index: unknown page {entry['href']}")
            continue
        if parts.fragment and slug in parsed and unquote(parts.fragment) not in parsed[slug].ids:
            errors.append(f"search index: broken anchor {entry['href']}")
        key = (entry["page"], entry["title"].lower(), entry["href"])
        if key in seen_search:
            errors.append(f"search index: duplicate entry {entry['href']}")
        seen_search.add(key)

    for asset in ("docs.css", "docs.js", "mark.svg"):
        if not (OUT_DIR / "assets" / asset).exists():
            errors.append(f"assets/{asset}: missing required site asset")

    if errors:
        for error in errors:
            print(f"FAIL {error}")
        print(f"check-html-docs: {len(errors)} failures")
        return 1
    print(
        f"check-html-docs: {len(PAGES)} pages, "
        f"{sum(len(parser.links) for parser in parsed.values())} links, "
        f"{len(expected_search)} search entries, 0 failures"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
