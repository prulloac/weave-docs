---
type: specification
title: "Extension Subprocess IPC Specification"
description: "Git-style kumonosu-<name> subprocess protocol for extension roles over kumonosu.cli/v1, with conformance checks and version negotiation."
tags:
  - "specification"
  - "extensions"
  - "ipc"
  - "v1"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-10-28T00:00:00Z"
status: stable
---

# Specification: Extension Subprocess IPC

## 1. Overview

Kumonosu extensions are standalone executables named `kumonosu-<name>`. Core starts one process per
invocation, writes one JSON request to stdin, reads one JSON response from stdout and waits for exit.
The runner serves the enrichment, project-analysis, reranking and embedding roles defined in §2:
**enrichment during writes** and **reranking during search** are the reference consumers.

Extension IPC is the shared transport for later crypto providers; that contract remains in
[External Crypto Providers](external-crypto-providers.md) and is out of scope here.

Non-goals:

- Long-lived extension processes or daemons.
- Extension writes to the bundle or index; all persistence stays in core transactions.
- Automatic extension discovery beyond `.kumonosu/bin/` and `$PATH`.
- Sandboxing, signature verification or network policy.
- AI plugin packaging and external crypto providers.

## 2. Contracts

### 2.1 Discovery

- Valid names match `[a-z0-9][a-z0-9-]*`; anything else is `EXTENSION_NOT_FOUND`.
- Resolution order:
  1. `<bundle-root>/.kumonosu/bin/kumonosu-<name>`
  2. `$PATH` entries named `kumonosu-<name>`
- The file must be executable; a non-executable match is skipped.
- A bundle-local extension wins over a `$PATH` extension with the same name.
- Discovery never follows symlinks outside the bundle or PATH entry.

`kumonosu extensions list [<path>] --json` returns:

```json
{
  "extensions": [
    {"name": "keywords", "path": "/notes/.kumonosu/bin/kumonosu-keywords", "source": "bundle"},
    {"name": "rerank", "path": "/usr/local/bin/kumonosu-rerank", "source": "path"}
  ]
}
```

- Sorted by name, then source (`bundle` before `path`).
- `path` is optional; without it only `$PATH` is scanned.
- Human output prints `name`, `source` and `path` columns, followed by a `searched:` line.
- `--short` prints only extension names, one per line, in the same deterministic order. It omits the
  `source` and `path` columns and the `searched:` line so scripts and shell completion can consume
  the list directly.
- `--short` is a presentation flag: with `--json` the envelope is unchanged and `--short` has no
  effect.
- When discovery finds nothing, stdout stays empty, the installation hint goes to stderr, and the
  exit status remains `0` in both human modes.

An extension may expose a machine-readable capability manifest with
`kumonosu-<name> --describe --json`:

```json
{
  "v": "kumonosu.extension/v1",
  "name": "image",
  "asset_types": ["image/jpeg", "image/png", "image/webp", "image/gif"],
  "analysis_modes": ["document"],
  "requires": [
    {"name": "kumonosu", "min_version": "0.8.0"},
    {"name": "kumonosu-ai", "min_version": "0.8.0"}
  ]
}
```

- `asset_types`, `requires`, `version`, `protocols`, `roles` and `cache_key` are optional. `version`
  and `protocols` are defined in §2.9.
- `roles` lists the roles an extension implements: `enrichment`, `project`, `source`, `rerank`,
  `scorer`, `embedder` or `tokenizer`. It is an additive alias for the older keys: `analysis_modes`
  with `"document"` or absent implies `enrichment`, `"project"` implies `project`, and a non-empty
  `source_providers` implies `source`. `source_providers` still names the providers the extension
  supports. When both forms are present, `roles` wins and the old keys remain descriptive.
- `cache_key` is an optional opaque string that an extension changes when its output changes without
  a version change, such as a different model or prompt. Core uses it in the enrichment cache key
  (§2.3) and the tokenizer identity. It must not contain secrets.
- `analysis_modes` is optional and defaults to `["document"]`. `"project"` declares that the
  extension accepts a project-wide analysis request; see §2.4.
- `source_extensions` is optional and used by a project analyzer to declare the source file
  extensions it handles, for example `[".go", ".py"]`.
- Core uses `asset_types` to filter blob discovery when `--asset-types` is absent.
- `requires` is enforced at selection (§2.9) and checked by `kumonosu extensions check` (§2.8). Installers
  apply it only if the proposal in §2.10 is adopted.
- `capabilities` is informational except for source providers, where `"diff"` enables
  [Source Snapshot Diff](source-diff.md). Other unknown manifest fields are ignored by core.
- A bundle-local `kumonosu-<name>` executable runs only after the user trusts it; see §2.11.
- A missing or malformed manifest degrades to explicit `--asset-types`; it never blocks text
  enrichment.
- Codec extensions use the same manifest shape but are named `kumonosu-codec-<name>` and use raw byte
  pipes rather than `kumonosu.cli/v1` JSON. See [Codec Extensions](codec-extensions.md).

### 2.2 Transport

- One request object per process invocation, newline-terminated on stdin.
- One response object on stdout, optionally followed by whitespace.
- Stderr is captured as diagnostics and never parsed.
- Requests and responses are bounded to 1 MiB; larger output is `EXTENSION_PROTOCOL`. Role-specific
  specs may raise a bound: scoring requests use 8 MiB, enrichment responses use 4 MiB and project
  analysis requests and responses use 64 MiB. Direct extension-to-extension vision calls
  (`kumonosu-image` → `kumonosu-ai`) are outside this transport and define their own larger bound.
- Every envelope carries `"v": "kumonosu.cli/v1"`.
- Unknown response fields are ignored; unknown `v` is `EXTENSION_PROTOCOL`.
- Canonical request and response examples live in
  [`contract/v1/golden/extension-ipc`](https://github.com/prulloac/kumonosu/blob/main/contract/v1/golden/extension-ipc);
  the matching schema is
  [`extension-ipc.schema.json`](https://github.com/prulloac/kumonosu/blob/main/contract/v1/schema/extension-ipc.schema.json).
- Default timeout is 5 seconds, configurable with `--timeout` (Go duration, e.g. `750ms`, `10s`).
- Invocations are sequential and deterministic by default; §2.2.2 defines the opt-in bound.
- The child inherits the process environment and working directory.

#### 2.2.1 Batching

An extension may declare `"batch"` in `capabilities`. Core then sends one process a `batch_request`
instead of one process per document:

```json
{
  "v": "kumonosu.cli/v1",
  "type": "batch_request",
  "requests": [
    {"type": "enrichment_request", "doc_id": "a.md", "title": "A", "frontmatter": {}, "body": "..."},
    {"type": "enrichment_request", "doc_id": "b.md", "title": "B", "frontmatter": {}, "body": "..."}
  ]
}
```

The response is a `batch_response` whose `results` are in request order:

```json
{
  "v": "kumonosu.cli/v1",
  "type": "batch_response",
  "results": [
    {"type": "enrichment_response", "v": "kumonosu.cli/v1", "inferred_keywords": ["a"]},
    {"ok": false, "error": {"code": "EXTENSION_PROTOCOL", "message": "inferred_keywords is not a list"}}
  ]
}
```

- The batch is limited to 128 requests and the existing size bounds apply to the whole envelope.
  A larger batch is `EXTENSION_PROTOCOL`.
- Each result is either the role response object or `{"ok": false, "error": {...}}`. Core validates
  every result with the same validator it uses for a single response.
- One failed result does not invalidate the others; the failure is applied in that item's position.
- One timeout covers the batch. A timeout, exit or malformed envelope fails every item in it.
- An extension that does not declare `batch` is invoked per request as before; core never sends a
  batch to an undeclared extension.
- The batch envelope is opt-in per role and per extension; no role is required to support it.

#### 2.2.2 Parallel Invocation

- Without `--extension-parallelism`, invocations are sequential.
- `--extension-parallelism N` accepts `1` through `8`, default `1`; other values are
  `INVALID_REQUEST`, exit `2`.
- The bound applies to the whole command. Each item still gets its own process, stdin, stdout,
  stderr and timeout; there is no shared worker.
- Results, warnings, keyword merges and extension-data writes are applied in input order after the
  invocations settle. Output is identical to the sequential run with the same inputs.
- A failed item does not cancel in-flight items and is never retried. MCP stays sequential because it
  has no per-call flag.

### 2.3 Enrichment

Request:

```json
{
  "v": "kumonosu.cli/v1",
  "type": "enrichment_request",
  "doc_id": "docs/adr-004.md",
  "doc_path": "docs/adr-004.md",
  "media_type": "text/markdown",
  "bundle_root": "/home/user/notes",
  "workspace": "/tmp/kumonosu-extension-12345",
  "title": "Database Storage Selection",
  "frontmatter": {"type": "adr", "keywords": ["database", "storage"]},
  "body": "We decided to adopt pure-Go SQLite..."
}
```

- `body` is truncated to 64 KiB.
- `doc_id`, `title` and `frontmatter` are always present; `frontmatter` may be empty.
- `doc_path`, `bundle_root` and `workspace` are optional additive fields; an extension may ignore
  them. `doc_path` is bundle-relative, `bundle_root` is an absolute path to the bundle root, and
  `workspace` is an absolute per-invocation temporary directory containing a `files/` directory.
  Core removes the workspace after the invocation.
- `media_type` is optional and defaults to `text/markdown`. Blob documents use their stored MIME
  type; extensions may use it to skip unrelated documents.
- `body` is `body_raw` when present. For binary blobs it is empty; the extension reads bytes from
  `bundle_root`/`doc_path` and never receives blob bytes over IPC.

Response:

```json
{
  "v": "kumonosu.cli/v1",
  "inferred_title": "Database Storage Selection",
  "inferred_description": "Why Kumonosu uses pure-Go SQLite.",
  "inferred_text": "We decided to adopt pure-Go SQLite.",
  "inferred_text_source": "ocr",
  "inferred_content_metadata": {
    "v": 1,
    "text": "We decided to adopt pure-Go SQLite.",
    "text_source": "ocr",
    "attributes": {"width": 1280, "height": 960}
  },
  "inferred_keywords": ["sqlite", "cgo-free", "wal"],
  "custom_metadata": {"summary": "Selection of pure-Go SQLite."}
}
```

- At most 32 inferred keywords are accepted; each is trimmed and must be 1–128 bytes.
- Invalid entries are dropped; a response with no valid keywords and no metadata is still valid.
- Inferred keywords are appended to the document's stored keywords, after declared keywords,
  de-duplicated case-insensitively. Declared keywords always win.
- `inferred_title` and `inferred_description` fill empty document fields only. Declared values win.
- `inferred_text` and `inferred_text_source` populate `content_metadata.text` only for binary blobs
  with no text already present. They are ignored for text-readable documents whose `body_raw` is
  already searchable. Local OCR/extraction text wins over AI transcription.
- `inferred_content_metadata` merges into `content_metadata`; `v` is core-owned, existing attribute
  keys are preserved, and new keys are additive.
- `warnings` is an optional string array. Core counts one report warning per entry and may print it
  as an extension diagnostic. A response with warnings is still applied.
- Extensions cannot set `content_kind`, `media_type`, `content_hash`, `body_raw`, `body_compressed`,
  `body_codec` or `file_path`.
- `custom_metadata` is stored in the `enrichments` table keyed by bundle, document and enricher.
- Re-running the same enricher replaces its stored enrichment and inferred keywords.
- A failed, timed-out or malformed response keeps the previous enrichment and adds one warning.

The blob-specific envelope and limits are defined in [Generic Blob Assets](blob-assets.md).

### 2.4 Project Analysis

A project analyzer resolves cross-document relationships in one pass. Core invokes it once per
ingest, rebuild or sync when the named enricher declares `"analysis_modes": ["project"]`.

Request:

```json
{
  "v": "kumonosu.cli/v1",
  "type": "project_analysis_request",
  "bundle_root": "/home/user/repo",
  "files": [
    {"id": "src/main.go", "path": "src/main.go", "media_type": "text/x-go", "content_hash": "sha256:..."}
  ],
  "options": {
    "symbol_documents": false,
    "relations": ["imports", "declares", "references", "calls", "inherits", "implements"]
  }
}
```

Response:

```json
{
  "v": "kumonosu.cli/v1",
  "documents": [
    {
      "id": "src/main.go",
      "title": "main package",
      "description": "Command entrypoint.",
      "keywords": ["go", "main"],
      "content_metadata": {"v": 1, "language": "go", "package": "main"}
    }
  ],
  "external_documents": [],
  "relations": [
    {"from": "src/main.go", "to": "src/server.go", "kind": "imports"}
  ],
  "warnings": []
}
```

Rules:

- `files` is ordered by ID and contains only files selected by `source_extensions`, the bundle
  filter, or explicit asset types.
- Core does not send file bytes; the analyzer reads `bundle_root`/`path`.
- `content_hash` lets the analyzer reuse an extension-owned cache outside the bundle.
- The response must contain every requested file once, unless the file failed; failures return a
  warning and keep a file document.
- Relations use the code relation kinds defined in [ADR 0010](../architecture/adr/0010-extension-provided-graph-relations-and-project-analysis.md).
- One project invocation is allowed per write. The default timeout is 120 seconds and `--timeout`
  overrides it.
- Request and response bounds are 64 MiB.
- Project analysis runs only for persistent writes; there is no transient/no-DB write path.
- A missing or malformed response follows the normal extension failure rules.

The code-specific document and relation contract is in [Kumonosu Code Extension](kumonosu-code.md).

### 2.5 Reranking

Request:

```json
{
  "v": "kumonosu.cli/v1",
  "type": "rerank_request",
  "query": "zero cgo database",
  "candidates": [
    {"id": "docs/adr-004.md", "keyword_score": 0.82, "lexical_score": 0.82, "fuzzy_score": 0.45}
  ]
}
```

- Candidates are the current top-K of the selected search mode.
- Scores are normalized to `[0,1]`; unavailable dimensions are `0`.

Response:

```json
{
  "v": "kumonosu.cli/v1",
  "ranked_candidates": [
    {"id": "docs/adr-004.md", "rerank_score": 0.95}
  ]
}
```

- The response must contain every candidate id exactly once, with no additions or duplicates.
- `rerank_score` is clamped to `[0,1]`; non-numeric values are `EXTENSION_PROTOCOL`.
- Final score is `0.5 * core_score + 0.5 * rerank_score`, where `core_score` is the selected mode's
  score (`keyword`, `fuzzy`, `hybrid` or normalized `bm25`).
- Results are sorted by final score descending, then id ascending, and rounded like other scores.
- The response reuses the existing hit shapes and adds optional `rerank_score` per hit.
- A failed, timed-out or malformed response returns the unchanged core results plus a stderr warning.

### 2.6 Embeddings

An embedder is a `kumonosu-<name>` extension selected with `--with-embedder <name>`.

Request:

```json
{
  "v": "kumonosu.cli/v1",
  "type": "embedding_request",
  "text": "Searchable text or query",
  "media_type": "text/plain",
  "model": "configured model"
}
```

Response:

```json
{
  "v": "kumonosu.cli/v1",
  "model": "nomic-embed-text",
  "dim": 768,
  "vector": "<base64 float32 little-endian>"
}
```

- `text` is truncated to 8 KiB before the request.
- Core validates `model`, `dim`, vector length and finite values; it normalizes the vector.
- The response model selects the embedding space; it must match the embedder's configured model.
- A malformed, oversized or timed-out response fails that embedding with one warning; the document
  write still succeeds.
- Embedding spaces, `vec0` tables and semantic search are defined in
  [Embeddings](embeddings.md).

### 2.7 CLI

```sh
kumonosu extensions list [<path>] [--short] [--json]
kumonosu extensions check <name> [<path>] [--timeout 5s] [--json]
kumonosu extensions new --role <role> <name> [--out <dir>] [--json]
kumonosu ingest  <path> --with-enricher <name> [--with-embedder <name>] [--tokenizer <name>] [--timeout 5s] --json
kumonosu rebuild <path> --with-enricher <name> [--with-embedder <name>] [--tokenizer <name>] [--assets|--no-assets] [--asset-types <mime,...>] [--timeout 5s] --json
kumonosu sync    <path> --with-enricher <name> [--with-embedder <name>] [--tokenizer <name>] [--assets|--no-assets] [--asset-types <mime,...>] [--timeout 5s] --json
kumonosu search  <path> <query> --rerank <name> [--timeout 5s] --json
kumonosu search  <path> <query> --scorer <name> [--scorer-weight <0..1>] [--timeout 5s] --json
kumonosu search  <path> <query> [--tokenizer <name>] [--extension-parallelism <n>] --json
kumonosu search  <path> <query> --mode semantic [--embedder <name>] --json
kumonosu ingest  <path> --assets [--asset-types <mime,...>] [--with-enricher <name>] --json
kumonosu codecs list [<path>] --json
```

- `--with-enricher`, `--with-embedder`, `--embedder`, `--tokenizer`, `--rerank` and `--scorer` accept
  one extension name.
- `--short` is only valid for `kumonosu extensions list`; other commands reject it with
  `INVALID_REQUEST` (exit `2`). `--help` still takes precedence.
- `--role` is only valid for `kumonosu extensions new`; it accepts the seven role names in §2.1 and is
  required. See §2.12. Codec extensions are not scaffolded by this command.
- `--out` on `extensions new` selects the target directory; without it the target is `./<name>`.
  Overwrite is always refused. See §2.12.
- An enricher that declares `"analysis_modes": ["project"]` is invoked once for the write; others run
  per document. See §2.4.
- A missing or invalid name fails before any write with `EXTENSION_NOT_FOUND`, exit `2`.
- `--tokenizer` is defined by [Pluggable Tokenizer Role](tokenizer.md). A missing tokenizer is
  `TOKENIZER_NOT_FOUND`, exit `2`.
- `--timeout` requires a positive duration; invalid values exit `2`.
- `--timeout` without an extension role is a usage error, except for `extensions check`, where it
  bounds the manifest and role checks.
- `--extension-parallelism` is defined in §2.2.2.
- `--assets` enables blob scanning; `--asset-types` filters by MIME type or suffix wildcard.
  Extension capability discovery is defined in [Generic Blob Assets](blob-assets.md).
- `kumonosu codecs list --json` reports built-in and extension codecs; `--codec` resolution is defined
  in [Codec Extensions](codec-extensions.md).
- Enrichment warnings are counted in `IngestReport.warnings` or `SyncReport.warnings`; search
  warnings only go to stderr and do not change the exit code.
- JSON stdout stays a single valid envelope; diagnostics go to stderr.

### 2.8 Conformance Check

```sh
kumonosu extensions check <name> [<path>] [--timeout 5s] [--json]
```

- Resolves `<name>` with the discovery rules in §2.1. When `<path>` is given, the bundle-local
  `.kumonosu/bin` is searched first. An unknown name fails with `EXTENSION_NOT_FOUND`, exit `2`.
- Runs `kumonosu-<name> --describe --json` and validates the manifest as §2.1 requires. A failed
  manifest is reported as a failed `manifest` check; no role checks run.
- For each declared role except codecs, sends the canonical request for that role from the
  `contract/v1/golden/extension-ipc` corpus and validates the response with the validator used at
  runtime. Roles that are not declared are not checked. Codec extensions use raw byte pipes, so their
  check is not defined by this section; it is defined by
  [Codec Extensions §13](codec-extensions.md) and is invoked as
  `kumonosu extensions check codec-<name>`.
- Enrichment has no explicit manifest key: when `roles` is absent, it is checked when the manifest
  declares no `source_providers` and `analysis_modes` is empty or contains `document`. The `project`
  role is checked when `analysis_modes` contains `project`, and `source` when `source_providers` is
  non-empty. When `roles` is present, every listed role is checked: `enrichment`, `project`, `source`,
  `rerank`, `scorer`, `embedder` and `tokenizer`. The last four are the new declarations from §2.1;
  an unknown role name is a failed `manifest` check.
- A bundle-local extension that the user has not trusted fails the `requirements` check with
  `EXTENSION_UNTRUSTED` before any role is invoked; see §2.11.
- Unsatisfied requirements (§2.9) fail the `requirements` check.
- Uses canned requests only. The check never reads bundle documents and never writes to a bundle or
  database. The only bundle access is the `.kumonosu/bin` lookup described above. It makes no network call
  beyond what the extension performs itself.
- `--timeout` applies to each invocation, with the default from §2.2.
- A role whose response fails validation fails with the code the runtime would report:
  `EXTENSION_PROTOCOL` for malformed output and `EXTENSION_TIMEOUT` for timeouts, as defined in §5.
- JSON output uses the standard success envelope; the `result` payload is:

```json
{
  "v": "kumonosu.cli/v1",
  "extension": "rerank",
  "ok": false,
  "checks": [
    {"check": "manifest", "status": "pass"},
    {"check": "rerank", "status": "fail", "code": "EXTENSION_PROTOCOL", "message": "rerank_score is not numeric"}
  ]
}
```

- `manifest` is always present. `requirements` appears when the manifest declares `requires`, when a
  descriptor-role minimum applies (§2.9) or when a development build emits a comparison warning.
  `protocols` appears when the manifest declares `protocols`.
- Checks are sorted by name. The payload `ok` is `true` only when every check passes.
- Human output prints one line per check and a final summary line.
- The exit status is `0` when every check passes and `1` when any check fails. A failed check is not a
  usage error, so it never exits `2`. The outer envelope `ok` stays `true` because the check itself
  completed, exactly as for a completed audit with findings.

### 2.9 Version Negotiation

- Manifests may declare `version`, the extension's semantic version, and `protocols`, a list of
  protocol identifiers the extension speaks, for example `["kumonosu.cli/v1"]`. Core ignores protocol
  identifiers it does not know; `extensions check` reports them. Protocol identifiers are exact
  strings today; declared protocol ranges are a future addition, not negotiated.
- Each `requires` entry names a dependency and a `min_version`. The dependency is `kumonosu` (the running
  core) or another extension by name. Versions are compared with semantic versioning.
- A requirement is unsatisfied when the dependency is missing, when its version is below `min_version`,
  or when another extension declares no `version`.
- Core also declares a minimum for the roles that depend on the generic descriptor contract. A source
  provider or project analyzer must declare `version` at or above `0.11.0`. One that declares no
  `version`, or a lower one, is refused like an unmet requirement; core never falls back to a legacy
  provider or analyzer. Other roles keep the rules above and are not refused for an absent `version`.
- An extension with an unsatisfied requirement is **not loaded**. Core never invokes it for any role.
  Selecting it (`--with-enricher`, `--with-embedder`, `--rerank`, `--scorer`, `--git` or a codec or
  crypto provider) fails the command before any write or search with `EXTENSION_REQUIREMENT_UNMET`,
  exit status `1`, and the unmet entries in the message. Core never falls back silently.
- A core build without a release version (`dev`) cannot compare versions. A `requires` entry naming
  `kumonosu` then emits one warning to stderr for the invocation and is treated as satisfied.
- `kumonosu extensions list` does not run extensions and does not evaluate requirements. Its output is
  unchanged by this section.
- `kumonosu extensions check` reports unsatisfied requirements as a failed `requirements` check.
- Installation rules are a proposal and not current behavior; see §2.10.
- Refusing extensions changes behavior for installations that run such extensions today. It is
  recorded in [ADR 0014](../architecture/adr/0014-extension-requirement-enforcement.md) before the
  behavior is implemented.

### 2.10 Installation (proposal — not current behavior)

> **Proposal, not current behavior.** `kumonosu` has no extension install step today. The installers in
> this repository place only the `kumonosu` binary, and extension installers live in their own repositories.
> The rules below are the proposed behavior for a future `kumonosu extensions install <name>` subcommand or
> for installers that follow this specification. Whether an incompatible install is refused, and how,
> is an open decision for discussion. Selection-time refusal in §2.9 is not affected.

The proposed rules for any installer that places a `kumonosu-<name>` executable in a bin directory:

1. Stage the downloaded executable in a temporary location. Read its manifest with
   `kumonosu-<name> --describe --json`, using the timeout in §2.2.
2. Evaluate each `requires` entry against the installed `kumonosu` version (`kumonosu version --json`) and
   against the `version` of any installed companion extension named in `requires`. A `kumonosu` that is not
   installed leaves its requirement unsatisfied.
3. If any requirement is unsatisfied, exit with status `1` and print `EXTENSION_REQUIREMENT_UNMET`,
   the unmet entries and the requirement the user must satisfy. The staged file is discarded.
4. An existing executable with the same name is left unchanged on failure.
5. Proposed: installers do not downgrade this check to a warning and provide no flag that skips it.

Open: whether `kumonosu extensions install` is added, and whether these rules are mandatory or advisory
for third-party installers. The owner kept this as a proposal on 2026-11-22: there is no install
step, and requirement refusal stays at selection.

### 2.11 Bundle-Local Trust

An executable in `<bundle>/.kumonosu/bin/` is not run until the user trusts its exact path and bytes,
because a cloned bundle would otherwise execute its own code on the first command that discovers it.
The decision is [ADR 0015](../architecture/adr/0015-bundle-local-extension-trust-gate.md).

- Trust lives in the user's `~/.kumonosu/trust.yaml` (or `KUMONOSU_HOME`), keyed by extension name to the
  absolute executable path and its SHA-256. A bundle file never grants trust.
- An extension found on `$PATH` is not gated; installing it there is already a user action.
- An untrusted bundle-local extension is skipped with one warning when it is discovered for a role
  that was not named on the command line. Core behavior continues.
- Naming it explicitly (`--with-enricher`, `--with-embedder`, `--embedder`, `--rerank`, `--scorer`,
  `--tokenizer`, `--git`, a codec, a crypto provider or `extensions check`) fails before invocation
  with `EXTENSION_UNTRUSTED`, exit `1`, and a hint naming the trust command.
- `kumonosu extensions trust <name> [<path>]` records the resolved path and hash; `untrust <name>`
  removes it; `trusted [<path>]` reports path, hash and whether the file still matches. Hand-editing
  the file is valid. No command prompts interactively.
- Replacing the executable or moving the bundle changes the path or hash and requires trust again.
- `extensions list` stays a plain scan and reports no trust state; `extensions trusted` is the read
  surface.

### 2.12 Extension Scaffold

`kumonosu extensions new` creates a working starting point for one extension role:

```sh
kumonosu extensions new --role <role> <name> [--out <dir>] [--json]
```

- `<name>` is the extension name, not the executable filename; it follows the `[a-z0-9][a-z0-9-]*`
  rule in §2.1. The command does not strip a prefix: the executable is always `kumonosu-<name>`.
- `--role` is required and accepts one of the seven role names in §2.1: `enrichment`, `project`,
  `source`, `rerank`, `scorer`, `embedder` or `tokenizer`. Codec extensions are separate: they are
  named `kumonosu-codec-<name>`, use raw byte pipes and declare `kind: codec` in their manifest. Codec
  scaffolding is out of scope for this contract, and `--role codec` is `INVALID_REQUEST`, exit `2`.
- `--out <dir>` selects the target directory. Without it the target is `./<name>`, resolved against
  the current working directory.
- The target must not exist, and its parent directory must exist. The command does not create parent
  directories, follow a symlink target or overwrite an existing file, directory or symlink. An
  existing target is refused with `INVALID_REQUEST` (`OUTPUT_EXISTS` message), exit `2`, and nothing
  is changed. There is no `--force` flag.
- The command writes only the target directory and its contents. It performs no network access,
  invokes no extension, and does not read or write a bundle, index database, config file or trust
  store. A failed write removes any partial scaffold it created.

The generated scaffold writes exactly three files under the target directory:

| File | Mode | Content |
| --- | --- | --- |
| `kumonosu-<name>` | `0755` | Self-contained POSIX shell script with an explicit `#!/bin/sh` shebang |
| `fixtures/<request>.json` | `0644` | Verbatim copy of the role's canonical request fixture |
| `fixtures/<response>.json` | `0644` | Verbatim copy of the role's canonical response fixture |

- Directories are created with mode `0755`.
- The fixtures are copied byte-for-byte from the canonical golden corpus in
  [`contract/v1/golden/extension-ipc`](https://github.com/prulloac/kumonosu/blob/main/contract/v1/golden/extension-ipc).
- There is no separate manifest file: the executable answers `kumonosu-<name> --describe --json` with
  the manifest. Otherwise it reads one JSON request from stdin and writes the role's canonical
  response to stdout. Diagnostics go to stderr and successful calls exit `0`. The executable is
  self-contained and does not read the fixtures at runtime.
- The scaffold copies only the request and response pair for the chosen role; batch and
  source-diff fixtures are not copied.

| `--role` | Manifest `roles` | Manifest `protocols` | `fixtures/<request>.json` | `fixtures/<response>.json` |
| --- | --- | --- | --- | --- |
| `enrichment` | `["enrichment"]` | `["kumonosu.cli/v1"]` | `enrichment-request.json` | `enrichment-response.json` |
| `project` | `["project"]` | `["kumonosu.cli/v1"]` | `project-analysis-request.json` | `project-analysis-response.json` |
| `source` | `["source"]` | `["kumonosu.source/v1"]` | `source-request.json` | `source-response.json` |
| `rerank` | `["rerank"]` | `["kumonosu.cli/v1"]` | `rerank-request.json` | `rerank-response.json` |
| `scorer` | `["scorer"]` | `["kumonosu.cli/v1"]` | `scorer-request.json` | `scorer-response.json` |
| `embedder` | `["embedder"]` | `["kumonosu.cli/v1"]` | `embedding-request.json` | `embedding-response.json` |
| `tokenizer` | `["tokenizer"]` | `["kumonosu.cli/v1"]` | `tokenizer-request.json` | `tokenizer-response.json` |

- Every generated manifest declares `v: "kumonosu.extension/v1"`, `name: "<name>"`, the `roles` and
  `protocols` values in the table and a `version`.
- `version` is `0.11.0` for `project` and `source`, meeting the descriptor-role minimum in §2.9, and
  `0.1.0` for the other five roles. Optional keys such as `requires`, `capabilities`, `cache_key`,
  `asset_types`, `analysis_modes` and `source_providers` are omitted.
- The scaffold is conformant without edits: copy `kumonosu-<name>` to `<bundle>/.kumonosu/bin/` (or a
  `$PATH` directory), run `kumonosu extensions trust <name> <bundle>` for a bundle-local copy, and
  `kumonosu extensions check <name> <bundle>` exits `0` with `manifest`, `protocols` and the selected
  role passing; `requirements` also passes for `project` and `source`. The `new` command itself does
  not install, trust or run the extension.

Human output prints the target, one `created <relative-path>` line per file sorted by relative path,
and a final `next:` line:

```sh
kumonosu extensions new --role enrichment keywords --out ./keywords
```

```text
scaffolded keywords (enrichment) in keywords
created fixtures/enrichment-request.json
created fixtures/enrichment-response.json
created kumonosu-keywords
next: kumonosu extensions check keywords <path>
```

- With `--json`, stdout is one standard success envelope whose `result` payload is:

```json
{
  "name": "keywords",
  "role": "enrichment",
  "directory": "/home/user/keywords",
  "files": [
    "fixtures/enrichment-request.json",
    "fixtures/enrichment-response.json",
    "kumonosu-keywords"
  ]
}
```

- `directory` is the absolute cleaned target path. `files` are relative to `directory`, use `/`
  separators and are sorted lexicographically. `--json` does not change what is written.
- Exit status is `0` on success. Usage validation failures exit `2` with `INVALID_REQUEST`; filesystem
  permission failures exit `3` with `PERMISSION_DENIED`.

## 3. Behavior

### 3.1 Write flow

1. Parse the bundle.
2. Resolve the enricher; fail fast when missing.
3. For each concept, invoke the enricher with the bounded request.
4. Merge valid inferred keywords and collect custom metadata.
5. Write documents, merged keywords, enrichments and edges in one transaction.
6. On extension failure, keep the previous enrichment for that document and count one warning.

### 3.2 Search flow

1. Run the core search for the requested mode and top-K.
2. Build rerank candidates from the result list.
3. Invoke the reranker.
4. Validate the response covers the candidate set exactly.
5. Blend scores, sort and return the same hit shapes with `rerank_score` set.

### 3.3 Storage

The `enrichments` table already exists:

```sql
CREATE TABLE enrichments (
    bundle_root TEXT NOT NULL,
    doc_id TEXT NOT NULL,
    enricher_id TEXT NOT NULL,
    data_json TEXT NOT NULL,
    PRIMARY KEY (bundle_root, doc_id, enricher_id)
);
```

- `data_json` stores `{"name": "<enricher>", "response": {...}}` exactly as returned.
- Enrichments cascade-delete with their document.
- `LoadBundle` does not re-run enrichments; merged keywords are persisted on the document row.
- Removing `--with-enricher` leaves previously stored enrichments and keywords in place; `rebuild`
  without an enricher removes both.

## 4. Data Flow

```text
CLI --with-enricher
  -> engine/extensions runner  (discover, invoke, validate)
  -> operations                (merge keywords, collect metadata)
  -> storage/sqlite            (documents.keywords_json, enrichments rows)
  -> engine/search             (inferred keywords are searchable)

CLI search --rerank
  -> engine/search             (core top-K)
  -> engine/extensions runner
  -> operations                (validate, blend, sort)
  -> CLI/MCP response          (rerank_score fields)
```

## 5. Validation and Errors

| Condition | Code | Behavior |
| --- | --- | --- |
| Unknown or invalid extension name | `EXTENSION_NOT_FOUND` | Exit `2` before writes |
| Non-executable or missing binary | `EXTENSION_NOT_FOUND` | Exit `2` before writes |
| Timeout | `EXTENSION_TIMEOUT` | Warning; fallback to core behavior |
| Non-zero exit | `EXTENSION_FAILED` | Warning; fallback |
| Malformed JSON, wrong `v`, oversized output | `EXTENSION_PROTOCOL` | Warning; fallback |
| Rerank misses/duplicates/adds candidates | `EXTENSION_PROTOCOL` | Warning; unchanged results |
| Invalid timeout | `INVALID_REQUEST` | Exit `2` |
| Unsatisfied `requires` at selection, or a failed `requirements` check | `EXTENSION_REQUIREMENT_UNMET` | Exit `1` before writes or searches; never falls back |
| Untrusted bundle-local executable selected explicitly | `EXTENSION_UNTRUSTED` | Exit `1` before invocation; auto-discovered use is skipped with a warning |
| Provider does not advertise a requested source capability | `SOURCE_UNSUPPORTED` | Exit `2` before invocation |
| Missing or unknown `--role`, `--role codec`, missing or extra `<name>` or malformed scaffold name | `INVALID_REQUEST` | Exit `2`; nothing written |
| Scaffold target exists or its parent is missing | `INVALID_REQUEST` (`OUTPUT_EXISTS` message when the target exists) | Exit `2`; existing target unchanged |
| Scaffold files cannot be created or written | `PERMISSION_DENIED` | Exit `3`; partial scaffold removed |

- Extension diagnostics include the extension name, a short reason and the exit status; they never
  include request bodies or document content.
- A failing extension never aborts a write or a search.

## 6. Testing

- Discovery order: bundle-local wins over PATH; non-executable skipped; invalid names rejected.
- `kumonosu extensions list` output and ordering.
- `kumonosu extensions list --short` prints names only and keeps `--json` output unchanged.
- Enrichment merges keywords, dedupes, caps at 32 and persists metadata.
- Enrichment failure/timeout/malformed response keeps previous data and adds one warning.
- Rerank reorders, blends at 0.5/0.5, sets `rerank_score` and preserves hit shapes.
- Rerank failure returns the unchanged core ordering.
- Timeout flag validation and exit codes.
- Conformance check: manifest validation, one check per declared role, the `requirements` check, the
  JSON envelope, and bundle access limited to the `.kumonosu/bin` lookup.
- Version negotiation: an unmet `requires` entry refuses selection with `EXTENSION_REQUIREMENT_UNMET`
  and never falls back; a `dev` core build warns once and treats the entry as satisfied.
- Descriptor-role minimum: a source provider or project analyzer with no `version`, or one below
  `0.11.0`, is refused even when its own `requires` entries are satisfied.
- No enrichment invocation on read-only commands.
- Roles: `roles` selects the checked and invoked roles and takes precedence over the older keys; an
  unknown role name fails the manifest check.
- Trust: an untrusted bundle-local extension is skipped with a warning, and explicit selection fails
  with `EXTENSION_UNTRUSTED`; a changed hash requires trust again.
- Batching: a declared `batch` capability produces one `batch_response` per batch, results stay in
  request order, and one failed item does not fail the others.
- Parallelism: `--extension-parallelism 8` produces byte-identical output to `N=1`, including
  warnings and keyword order.
- Scaffold: each of the seven roles creates an executable `kumonosu-<name>` with mode `0755`, a manifest
  matching the role and protocol table, and the two canonical fixture files copied byte-for-byte;
  batch and source-diff fixtures are not copied.
- Scaffold output: default `./<name>` and `--out` targets, human `created` lines and `next:` line,
  JSON result payload with sorted `files`, and deterministic output across repeated runs.
- Scaffold safety: invalid name, missing or unknown role, `--role codec`, existing target and missing
  parent all exit `2` with `INVALID_REQUEST` before writing; a permission failure exits `3` with no
  partial scaffold; no file outside the target, bundle, index, trust store or network is touched.
- Scaffold conformance: for every role, a generated executable copied into `.kumonosu/bin` and trusted
  passes `kumonosu extensions check <name> <bundle> --json` with exit `0`.
- Determinism across repeated runs with the same fixture extension.
- Full gate: `go test ./...`, `go test -race ./...`, `go vet ./...`, `./scripts/verify.sh`,
  docs-lint, markdownlint; calibration unchanged.

Fixture extensions live in `cmd/kumonosu/testdata/extensions/` and are shell-free Go test binaries or
checked-in scripts with explicit shebangs.

## 7. Acceptance Criteria

- Extensions resolve from `.kumonosu/bin/` before `$PATH` and are listed deterministically.
- `kumonosu extensions list --short` prints one name per line with no paths or search summary.
- Enrichment adds searchable inferred keywords and persists custom metadata.
- Reranking blends core and extension scores deterministically and annotates hits.
- Missing extensions fail fast; runtime extension failures degrade to core behavior with warnings.
- Extensions with unmet `requires` are refused at selection, and `extensions check` reports them as a
  failed `requirements` check.
- Extensions never receive index paths or write access through the protocol.
- `kumonosu extensions new --role <role> <name>` scaffolds an executable, manifest and canonical
  fixtures for each of the seven roles; codecs, invalid names and existing targets are refused
  without writing.
- Every generated scaffold passes `kumonosu extensions check <name>` for its declared role after
  installation and bundle-local trust, without manual edits.
- Codec extensions resolve `--codec` names and decode stored rows; missing codecs fail reads with
  `CODEC_UNAVAILABLE`.
- The full verification gate stays green and ranking calibration is unchanged.

## Related Documents

- [Privacy & Extensions](../architecture/privacy-and-extensions.md)
- [External Crypto Providers](external-crypto-providers.md)
- [Codec Extensions](codec-extensions.md)
- [Kumonosu AI Extension](kumonosu-ai-plugin.md)
- [Storage & Sync](storage-and-sync.md)
- [Keyword + Fuzzy Search](keyword-fuzzy-search.md)
- [BM25 Ranking](bm25-ranking.md)
- [Pluggable Scoring](extension-scoring.md) — custom scorer contract
- [Extension Data](extension-data.md) — opaque artifact API
- [ROADMAP](../ROADMAP.md)
