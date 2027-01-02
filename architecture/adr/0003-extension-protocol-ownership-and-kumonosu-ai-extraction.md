---
type: Architecture Decision Record
title: "ADR 0003: Extension Protocol Ownership and kumonosu-ai Extraction"
description: "Extracts kumonosu-ai into its own repository, keeps the kumonosu.cli/v1 JSON envelope as the contract, and defers a shared Go protocol module until a concrete trigger."
tags:
  - "architecture"
  - "adr"
  - "extensions"
  - "kumonosu-ai"
  - "release"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-11-02T00:00:00Z"
status: accepted
---

# ADR 0003: Extension Protocol Ownership and kumonosu-ai Extraction

## Status

Accepted on 2026-11-02. It complements [ADR 0002](0002-config-paths-and-db-location.md) and the
[Extension Subprocess IPC specification](../../specs/extension-ipc.md).

## Context

`kumonosu-ai` is the reference AI extension. At the time of this decision it lived in the `kumonosu`
repository at `cmd/kumonosu-ai`, imported no `github.com/prulloac/kumonosu` packages, and depended only on
the standard library and `gopkg.in/yaml.v3`. It speaks `kumonosu.cli/v1` over stdin/stdout like any
other `kumonosu-<name>` extension.

Four facts make its current location awkward:

- It is not part of the `kumonosu` release archives, so users must build it from a source checkout.
- It has an independent release cadence: model names, provider endpoints and prompt behavior change
  more often than the core index format.
- The protocol types are duplicated three ways: `engine/extensions` owns the Go structs,
  `cmd/kumonosu-ai` re-declares a subset, and the specification documents a third shape.
- Core already sends `doc_path`, `bundle_root` and `workspace`, which the specification does not
  describe. The extension ignores them.

The workspace policy prefers the published CLI/envelope contract over imports of `kumonosu` engine
internals. Extensions are separate processes and may be written in any language, so the Go API is
not the extension boundary.

## Decision Summary

| ID | Decision |
| --- | --- |
| D1 | Extract `kumonosu-ai` to its own repository as a behavior-neutral move |
| D2 | Extract first; do not require a shared Go protocol module |
| D3 | Keep `kumonosu.cli/v1` JSON as the authoritative contract and add a schema plus fixtures |
| D4 | Defer a standalone Go protocol module until a concrete trigger |
| D5 | Give `kumonosu-ai` independent tags, CI and release artifacts |
| D6 | Split BDD ownership between core behavior and extension behavior |

## D1 — Extract kumonosu-ai

### Decision

- Move `cmd/kumonosu-ai` to the new repository `prulloac/kumonosu-ai`, module
  `github.com/prulloac/kumonosu-ai`.
- Keep the binary name `kumonosu-ai`, the `kumonosu.cli/v1` envelopes and all current behavior unchanged.
- Core discovers and invokes it through the existing `kumonosu-<name>` mechanism
  (`--with-enricher ai`, `--rerank ai`); no core code path changes.
- `kumonosu` must not import `kumonosu-ai`. `kumonosu-ai` must not import `kumonosu` engine or storage packages.

### Rationale

The move is a pure relocation today: zero core imports, roughly 15 KiB of source plus tests. It
keeps the core binary free of model-provider code and keeps an HTTP client surface that only an
optional extension needs out of the core dependency graph.

### Consequences

- `kumonosu/README.md` links to the new repository instead of documenting a local build.
- The release archive for `kumonosu` remains `kumonosu` only; `kumonosu-ai` gains its own archive.
- Existing users keep the same binary name, configuration and flags.

## D2 — Extraction before a shared module

### Decision

Do not create a shared Go protocol module as a prerequisite for the extraction. Keep the current
local structs during the move and replace them later only if D4 triggers.

### Rationale

- The extraction is behavior-neutral. Creating the module first turns it into a refactor of the
  exported `engine/extensions` types used by `engine/operations` and its tests.
- The module boundary depends on fields that are currently undocumented, so designing it first
  would freeze an accidental shape.
- A nested module adds tooling and release costs to a repository whose `verify.sh` assumes one
  module: extra CI steps, a second tag stream and a local `replace` during development.
- The avoided follow-up migration is small: replacing roughly 40 lines of structs with imports in
  one file.

### Consequences

If the module is adopted later, `kumonosu-ai` takes one small migration instead of the extraction
taking a large one.

## D3 — Wire contract, schema and fixtures

### Decision

- The `kumonosu.cli/v1` JSON envelope remains the authoritative contract.
- Add `contract/v1/schema/extension-ipc.schema.json` and deterministic request/response fixtures
  for enrichment and reranking.
- Core and `kumonosu-ai` both test against the fixtures. Changes stay additive inside v1.
- Document the optional `doc_path`, `bundle_root` and `workspace` request fields in the
  [Extension Subprocess IPC specification](../../specs/extension-ipc.md).

### Rationale

A shared Go module would give compile-time convenience but not wire compatibility. Two builds can
use the same struct version and still emit incompatible JSON. Fixtures cover every implementation
language and expose undocumented fields.

### Consequences

The schema becomes part of the contract checks (`cmd/contract-export`, `cmd/schema-diff`). Fixture
values must be deterministic so both repositories can compare bytes or decoded objects.

## D4 — Deferred Go protocol module

### Decision

Introduce a standalone Go protocol module only when at least one trigger holds:

1. a second first-party Go extension needs the same types;
2. the core runner and `kumonosu-ai` drift in a way fixtures did not catch;
3. third-party Go extensions need shared types.

When triggered, prefer a nested module at `github.com/prulloac/kumonosu/protocol/v1` with its own
`protocol/vX.Y.Z` tag stream. Use a separate repository only if independence outweighs the extra
release coordination. The module contains envelopes, payloads and `ProtocolVersion` only; it must
not contain validation, behavior or engine imports.

### Rationale

A module is the right end state, but two consumers and a small payload do not justify the release
and tooling overhead yet. Defining triggers keeps the decision reversible and prevents a dormant
module from becoming a third source of truth.

### Consequences

If adopted, `verify.sh`, CI and release automation gain explicit nested-module steps, and core
must tag the submodule before releasing a `kumonosu` version that requires it.

## D5 — Independent release

### Decision

- `kumonosu-ai` gets its own semantic-version tags, CI, checksums and platform archives.
- The `kumonosu` release workflow continues to build and package only `kumonosu`.
- `kumonosu-ai` names the `kumonosu` versions it has been tested against in its release notes or README.

### Rationale

Provider and model updates should not wait for a core release, and a core release should not block
on a model endpoint. The compatibility surface is the protocol version, not a shared module.

### Consequences

The release checklist and documentation ownership split across two repositories. Both releases
keep the existing verification gates.

## D6 — BDD ownership

### Decision

- Core-side scenarios stay in `kumonosu/docs/bdd/ai-plugin.md` and `cmd/kumonosu/ai_bdd_test.go`:
  redaction, per-document consent, fallback behavior and envelope validation.
- Extension-side scenarios move with the code: provider shapes, configuration, protocol responses
  and error hygiene belong to `kumonosu-ai`.
- Both BDD indexes link to each other with absolute GitHub URLs.

### Rationale

A behavior scenario should live with the executable test that proves it. Keeping core redaction
tests in `kumonosu` preserves the privacy boundary; moving provider tests avoids testing an external
binary through a fake.

### Consequences

`kumonosu/docs/bdd/README.md` and the new repository's BDD index need reciprocal links. `testing.md`
in this repository names the new owner for extension tests.

## Delivery Sequence

| Step | Repository | Outcome |
| --- | --- | --- |
| 1 | `kumonosu-docs` | Accept this ADR and add the backlog row |
| 2 | `kumonosu-ai` | Scaffold the repository, move code and tests, add CI and release automation |
| 3 | `kumonosu` and `kumonosu-ai` | Add the IPC schema and fixtures, then run conformance tests on both sides |
| 4 | `kumonosu` | Remove `cmd/kumonosu-ai`, update README, BDD links and test mapping; release `kumonosu-ai` |
| 5 | Conditional | Adopt the Go protocol module when a D4 trigger holds |

## Rejected Alternatives

| Alternative | Why rejected |
| --- | --- |
| Shared module first | Refactors exported core types and adds nested-module tooling, tags and release ordering before the split is validated |
| Separate `kumonosu-protocol` repository now | Adds a third member and cross-repo release ordering for two consumers and a small payload |
| `kumonosu-ai` imports `kumonosu/contract/v1` | Ties the extension to the `kumonosu` module graph and release cadence; the wire schema is the contract |
| Keep `kumonosu-ai` in the `kumonosu` repository | No independent release, core builds an optional binary, and users still build from source |
| In-process extension or engine import | Breaks subprocess isolation, bounded timeouts, the privacy boundary and the polyglot reference model |

## Consequences

- Core stays free of AI provider code; `kumonosu-ai` owns model integration and its release cadence.
- The extraction must not change behavior. If it does, it needs its own specification change.
- Contract drift is mitigated by schema and fixtures, not by a shared Go module.
- Documentation changes span `kumonosu`, `kumonosu-ai` and `kumonosu-docs`, so the extraction PR links the
  spec and ADR in all three.
- A proposed ADR can be rejected without code changes; no core code moves until it is accepted.

## Related Documents

- [Extension Subprocess IPC specification](../../specs/extension-ipc.md)
- [Kumonosu AI Extension specification](../../specs/kumonosu-ai-plugin.md)
- [Privacy & Extensions architecture](../privacy-and-extensions.md)
- [ROADMAP](../../ROADMAP.md)
- [Backlog](../../backlog.md)
