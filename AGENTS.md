# AGENTS.md

`kumonosu-docs` owns the project's internal documentation: roadmap, backlog, specifications,
architecture, architecture decisions, knowledge and documentation style. End-user documentation and
BDD behavior scenarios stay in the sibling `kumonosu` repository.

## Scope

- Put specs, ADRs, architecture notes, roadmap, backlog, knowledge and docs style here.
- Keep user-facing docs (`README.md`, guides) and BDD scenarios in `kumonosu`.
- Do not duplicate content; link to the owning repository.
- Link from specs to BDD scenarios in `kumonosu` with absolute GitHub URLs.

## Layout

```text
README.md               this index
ROADMAP.md              delivery status, scope and Feature Register
backlog.md              pipeline state for tracked work
STYLE.md                documentation structure and cross-reference rules
release-checklist.md    release state
specs/                  behavioral contracts, one per feature
architecture/           current design and boundaries
architecture/adr/       immutable decisions
knowledge/              vision and concepts
html/                   generated offline HTML manual (entry: index.html)
html-src/               HTML manual content fragments and authoring kit
scripts/check-links.py  local link checker
scripts/check-consistency.py  release status, register, backlog and spec index checker
scripts/build_html_docs.py    build html/ from html-src/ fragments and assets
scripts/check_html_docs.py    validate HTML pages, links, anchors, assets and search index
```

## Commands

- Markdown lint: `npx --yes markdownlint-cli2 "**/*.md"`
- Link and reachability check: `python3 scripts/check-links.py`
- Consistency (release status, Feature Register, backlog statuses, spec index): `python3 scripts/check-consistency.py`
- HTML manual: `python3 scripts/build_html_docs.py && python3 scripts/check_html_docs.py && node --check html/assets/docs.js`
- Both Markdown and HTML docs: `python3 scripts/check-links.py && python3 scripts/check-consistency.py && npx --yes markdownlint-cli2 "**/*.md" && python3 scripts/check_html_docs.py`

This repository has no Go build or test target; the product and its tests live in `kumonosu`.

## Conventions

- Read `STYLE.md` before adding or moving docs.
- Specs are contracts: get explicit user approval before the corresponding BDD/TDD work starts in
  `kumonosu`.
- Specs use frontmatter `type: specification` and `status: draft|stable|deprecated`.
- ADRs use `type: Architecture Decision Record`, contiguous `NNNN-kebab-title.md` names, and an
  `ADR NNNN` title and heading.
- Status belongs in frontmatter; delivery status belongs in `ROADMAP.md` and `backlog.md`.
- Every spec appears in `specs/README.md`; every ADR in `architecture/adr/README.md`; every document
  is reachable from `README.md` (checked by `scripts/check-links.py`).
- Use relative links inside this repository. Use `https://github.com/prulloac/kumonosu/blob/main/...`
  for `kumonosu` documents and code, and `https://github.com/prulloac/kumonosu-docs/blob/main/...` only
  when linking from `kumonosu` back here.
- Update `ROADMAP.md` and `backlog.md` together when a phase changes.
- Keep the HTML manual accurate: edit fragments in `html-src/` (never hand-edit generated `html/*.html`), then run the build/check commands. Generated pages, assets and `html/assets/search-index.js` are committed.
- A `review` backlog row may be marked `done` after at least 5 different end-to-end tests run
  against real services and connections with no mocked services or connections (test data may be
  mocked); the cases must differ meaningfully and be designed to catch bugs, and no bugs may be
  detected while the feature expectation and use case are met. A PR is not required for `review`
  or closure.
