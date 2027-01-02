# Kumonosu Project Documentation

This repository owns the project's internal documentation: roadmap, backlog, specifications,
architecture, architecture decisions, knowledge and documentation style. End-user documentation and
BDD behavior scenarios stay in the sibling [`kumonosu`](https://github.com/prulloac/kumonosu) repository.

## Start here

- [HTML documentation](html/index.html) — a readable offline manual covering capabilities, architecture, data schema, search ranking, extensions, MCP, workflows and reference ([source fragments](html-src/README.md)).
- [Roadmap](ROADMAP.md) — delivery status, scope and the Feature Register.
- [Backlog](backlog.md) — pipeline state for tracked work.
- [Specifications](specs/README.md) — one behavioral contract per feature.
- [Architecture](architecture/index.md) — current layers, topology and boundaries.
- [Architecture decisions](architecture/adr/README.md) — accepted, proposed and superseded ADRs.
- [Knowledge](knowledge/index.md) — vision and concepts.
- [Documentation style](STYLE.md) — structure, status and cross-reference rules.
- [Release checklist](release-checklist.md) — release state.
- [HTML manual source kit](html-src/README.md) — fragment layout, CSS components and build/check commands.

## Repository split

| Content | Repository |
| --- | --- |
| Install, quickstart, commands, configuration, OKF usage | [`kumonosu/README.md`](https://github.com/prulloac/kumonosu/blob/main/README.md) |
| Offline HTML manual (source fragments in `html-src/`) | [`html/index.html`](html/index.html) |
| BDD behavior scenarios and Go test mapping | [`kumonosu/docs/bdd`](https://github.com/prulloac/kumonosu/blob/main/docs/bdd/README.md) |
| Roadmap, backlog, specs, architecture, ADRs, knowledge, style | this repository |

Specs link to their BDD scenarios in `kumonosu` with absolute GitHub URLs. The `kumonosu` repository keeps
end-user documentation, BDD scenarios and repository instructions.

## Issues

This repository does not accept issues. Report first-party defects and documentation errors in
[`prulloac/kumonosu`](https://github.com/prulloac/kumonosu/issues/new/choose); security reports use private
vulnerability reporting there. The triage policy is in
[1.0 Stability Gate and Issue Policy](specs/stability-gate.md).

## Contributing

- Read [AGENTS.md](AGENTS.md) before changing docs.
- Run `python3 scripts/build_html_docs.py`, `python3 scripts/check_html_docs.py`, `node --check html/assets/docs.js`, `python3 scripts/check-consistency.py`, `python3 scripts/check-links.py` and `npx --yes markdownlint-cli2 "**/*.md"`.
- The link check also enforces that every Markdown document is reachable from this README; the HTML check validates pages, assets, anchors, search index and content-link reachability from `html/index.html`.
- Keep links relative inside this repository; use absolute GitHub URLs for `kumonosu`.
