# Kumonosu HTML documentation source kit

This directory holds the content fragments for the static HTML manual under `../html/`.
The build wraps each fragment in the shared navigation, search, theme and table-of-contents shell.

## Build and validate

```sh
python3 scripts/build_html_docs.py     # generate ../html/*.html and assets/search-index.js
python3 scripts/check_html_docs.py     # verify links, anchors, assets, structure and sync
node --check html/assets/docs.js       # syntax-check the site script
```

Run from `kumonosu-docs/`.

## Authoring rules

- Write an HTML **fragment** only. Start directly with `<section>` / `<h2>`.
- Do **not** emit `<html>`, `<head>`, `<body>`, `<main>`, `<h1>`, `<script>` or `<style>` tags.
  The builder provides the page header, title, navigation, footer, CSS and scripts.
- Every `<h2>` and `<h3>` should have a stable explicit `id` (lowercase kebab-case, unique on the page).
  The builder also generates missing ids and permalink anchors.
- Use semantic HTML (`section`, `p`, `ul`, `ol`, `table`, `figure`, `dl`, `details`).
- Keep all content accurate to the current repository. When stating a behavior, verify it against
  the specs in `../specs/`, `../architecture/`, or the code in `../kumonosu/`. Prefer concrete examples
  and explain the “why” as well as the “how”.
- The manual describes the SQLite-only architecture (schema v15): SQLite is mandatory for every
  knowledge read and write; `--no-db`, `no_db` and `KUMONOSU_NO_DB` fail with migration errors;
  `search_tokens` is privacy-safe; and loaded read models may come from the bounded, generation-
  validated per-process read cache. Do not reintroduce transient or in-memory operating modes.
- Define jargon before using it. State limitations, security properties and non-goals honestly.
- Do not invent commands, flags, fields, error codes or file names. Use code paths and spec names
  in inline `<code>` when useful.
- Cross-link other HTML pages with flat relative links such as
  `<a href="architecture.html">architecture</a>` or
  `<a href="data-schema.html#sqlite-schema">the schema reference</a>`.
- External links must be full `https://` URLs (for example GitHub sources). No external scripts,
  stylesheets, fonts or images. Everything must work offline.
- Escape `<` and `&` inside `<pre><code>` examples. For code blocks use:

```html
<pre data-lang="sh"><code class="language-sh">kumonosu search ~/notes "token rotation"</code></pre>
```

## Shared components

Use these classes so all pages feel consistent. (Plain elements are also styled.)

### Intro and calls to action

```html
<p class="lead-in">A short opening paragraph that frames the page.</p>
```

### Cards (overview links or concept summaries)

```html
<div class="cards">
  <a class="card" href="architecture.html">
    <p class="card-kicker">Understand</p>
    <h3>Architecture</h3>
    <p>One sentence about the page or concept.</p>
    <span class="card-link">Explore architecture →</span>
  </a>
  <div class="card">
    <p class="card-kicker">At a glance</p>
    <h3>Pure-Go core</h3>
    <p>No CGO, no daemon, no browser UI.</p>
  </div>
</div>
```

Variants: `.cards.cols-2`, `.cards.cols-3`.

### Callouts

```html
<aside class="callout note">
  <p class="callout-title">Why it matters</p>
  <p>Short explanation.</p>
</aside>
```

Variants: `callout note`, `callout tip`, `callout warn`, `callout danger`.

### Tables

Always wrap tables in `.table-wrap`:

```html
<div class="table-wrap">
  <table>
    <caption>Optional caption</caption>
    <thead><tr><th>Column</th><th>Meaning</th></tr></thead>
    <tbody><tr><td>...</td><td>...</td></tr></tbody>
  </table>
</div>
```

Use `.table-compact` on dense tables if needed.

### Pills and badges

```html
<div class="pill-row">
  <span class="pill good">Stable</span>
  <span class="pill accent">Local-first</span>
  <span class="pill warn">Caveat</span>
  <span class="pill neutral">Optional</span>
</div>
```

Inline `<span class="pill good">...</span>` works too.

### Stat grid, key-values, steps

```html
<div class="stat-grid">
  <div class="stat">
    <p class="stat-label">Artifact</p>
    <p class="stat-value">SQLite</p>
    <p class="stat-hint">Default path: ~/.kumonosu/index.db</p>
  </div>
</div>

<dl class="keyvals">
  <div><dt>Key</dt><dd>Value</dd></div>
</dl>

<ol class="steps">
  <li>
    <h3>Step title</h3>
    <p>What happens and why.</p>
  </li>
</ol>
```

Use `<ul class="checks">` for positive lists and `<ul class="crosses">` for non-goals/limits.

### Glossary and comparisons

```html
<dl class="glossary">
  <div><dt>Term</dt><dd>Definition.</dd></div>
</dl>

<div class="compare">
  <div><h3>Mode A</h3><ul>...</ul></div>
  <div><h3>Mode B</h3><ul>...</ul></div>
</div>

<div class="split">
  <div><h3>Topic</h3><p>...</p></div>
  <div><h3>Topic</h3><p>...</p></div>
</div>
```

### Diagrams

Use an inline SVG inside `<figure class="diagram">` with a `<title>`, `<desc>` and `<figcaption>`.
The CSS supplies reusable diagram classes:

- Boxes: `.dg-box`, `.dg-box-soft`, `.dg-box-accent`, `.dg-box-warm`, `.dg-box-dark`
  (apply as `class="dg-box"` on `<rect>` / `<path>`; text inside dark boxes adapts).
- Lines: `.dg-line`, `.dg-line-accent`, `.dg-line-warm`, plus `.dg-dash`.
- Text: default, `.dg-muted`, `.dg-strong`, `.dg-small`, `.dg-mono`.

Keep diagrams readable at mobile width (avoid tiny text; use `viewBox`, e.g. `0 0 820 360`, and
scale to 100%). If you use arrow markers, give each marker a page-unique id such as
`arrow-arch-1`. Example:

```html
<figure class="diagram">
  <svg viewBox="0 0 760 220" role="img" aria-labelledby="flow-title flow-desc">
    <title id="flow-title">Request flow</title>
    <desc id="flow-desc">CLI to operations to engine and storage.</desc>
    <defs>
      <marker id="arrow-example" viewBox="0 0 10 10" refX="9" refY="5"
              markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M0 0 10 5 0 10z" fill="var(--muted)"/>
      </marker>
    </defs>
    <rect class="dg-box-accent" x="20" y="60" width="180" height="70" rx="10"/>
    <text class="dg-strong" x="110" y="90" text-anchor="middle">CLI</text>
    <text class="dg-small dg-muted" x="110" y="110" text-anchor="middle">cmd/kumonosu</text>
    <line class="dg-line" x1="200" y1="95" x2="300" y2="95" marker-end="url(#arrow-example)"/>
  </svg>
  <figcaption>Short caption explaining the diagram.</figcaption>
</figure>
```

### Inline HTML details

`<details><summary>...</summary> ... </details>` is styled if you need a collapsible aside.

## Quality checklist for a page

- Clear outcome in the first two sections; explains **what**, **why** and **how**.
- At least one worked example and one practical command or data example where relevant.
- Accurate tables/diagrams rather than vague prose.
- Terminology is defined; acronyms expanded once.
- Honest limitations, privacy/security notes and failure modes.
- Internal links checked against the page list in `../scripts/html_site.py`.
- No placeholder text, TODOs, or duplicated boilerplate.
