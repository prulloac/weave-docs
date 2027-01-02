---
type: specification
title: "Generic Blob Assets Specification"
description: "Core-owned opaque blob documents with content_kind, media_type, versioned content_metadata and generic retrieval."
tags:
  - "specification"
  - "blobs"
  - "assets"
  - "storage"
  - "extensions"
  - "0.7"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-11-03T00:00:00Z"
status: stable
---

# Specification: Generic Blob Assets

## 1. Overview

Kumonosu stores Markdown documents and opaque blob documents in one document model. A blob document has
a title, description, keywords and one primary blob. Core does not interpret the blob; an extension
supplies searchable text and kind-specific attributes.

An image is the first blob consumer, but core contains no image logic. Video, audio, PDF and future
formats use the same path by declaring different media types.

## 2. Non-Goals

- Native parsing, rendering, OCR, transcription, MIME-specific validation or transcoding.
- Multiple primary blobs per document in the first slice.
- Automatic ingestion of every non-Markdown file in a bundle.
- Extension-created tables or direct database access.
- Semantic/vector search; that is [Embeddings](embeddings.md).
- Encrypted export of opaque blob bytes in the first slice.

## 3. Data Model

### 3.1 Document additions

Schema version 7 adds:

```sql
content_kind TEXT NOT NULL DEFAULT 'document', -- document | blob | symbol
media_type TEXT NOT NULL DEFAULT 'text/markdown',
content_metadata TEXT NOT NULL DEFAULT '{}',
body_raw TEXT,                    -- text-readable bodies, or NULL
body_compressed BLOB,             -- binary blob bodies, or NULL
body_codec TEXT,                  -- codec for body_compressed, or NULL
size INTEGER NOT NULL DEFAULT 0,  -- original body bytes
stored_size INTEGER NOT NULL DEFAULT 0, -- stored body bytes
CHECK ((body_raw IS NULL) != (body_compressed IS NULL)),
CHECK ((body_raw IS NOT NULL AND body_codec IS NULL)
    OR (body_compressed IS NOT NULL AND body_codec IS NOT NULL))
```

- Existing rows migrate to `content_kind='document'` and `media_type='text/markdown'`; their decoded
  text body moves to `body_raw`, and `size`/`stored_size` are backfilled from it.
- Text-readable content uses `body_raw` and leaves `body_compressed`/`body_codec` NULL.
- Binary blobs use `body_compressed` and leave `body_raw` NULL; `body_codec` is non-null.
- `media_type` is a lowercase MIME type without parameters.
- `body_codec` is `zstd`, `none` or an extension codec name such as `lz4`, and applies only to
  `body_compressed`.
- `content_hash` and `size` are over the original bytes, not the stored bytes; `stored_size` records
  the body column length.
- For text rows `size` and `stored_size` are equal.
- `doc_type` may carry an extension-provided label (`Image`, `Video`, `PDF`, `Code`, `CodeSymbol`,
  `CodeExternal`); core never branches on it.
- `content_kind='symbol'` marks synthetic symbol and external dependency documents. They use
  `body_raw` for signatures or summaries, are not source files, and are excluded from the raw export
  file tree. See [Kumonosu Code Extension](kumonosu-code.md).

### 3.2 `content_metadata` envelope

```json
{
  "v": 1,
  "text": "Searchable extracted text",
  "text_source": "ocr",
  "attributes": {
    "width": 4032,
    "height": 3024
  }
}
```

| Field | Required | Rules |
| --- | --- | --- |
| `v` | yes | integer; `1` in this slice |
| `text` | no | UTF-8 string, at most 1 MiB |
| `text_source` | no | 1–64 bytes; opaque label (`ocr`, `transcript`, `pdf-text`, ...) |
| `attributes` | no | JSON object, at most 256 KiB; opaque keys and values |

- Total serialized `content_metadata` is limited to 2 MiB.
- Core validates the envelope and size; unknown attributes are preserved.
- Core does not interpret `text_source` or any attribute key.
- Invalid metadata fails the enrichment with a warning; the document remains with empty metadata.
- Core never writes body bytes into `content_metadata`.
- `content_metadata.text` is for extracted text from a binary blob (OCR, transcript, PDF text). It is
  not used for text-readable bodies; those are indexed from `body_raw` directly.

### 3.3 Searchable text

- FTS `body` is `body_raw` when present.
- For binary blobs (`body_raw` NULL), FTS `body` is `content_metadata.text`.
- A blob with no extracted text remains searchable by title, description and keywords.
- Source file documents use `body_raw`; symbol and external dependency documents use `body_raw` for
  their signature or summary.
- `kumonosu search` snippets come from `body_raw` or the extracted text.
- `kumonosu explain` reports the FTS field as `body`; the spec does not add a media-specific field.

### 3.4 Per-row compression

- Text-readable content uses `body_raw` and leaves `body_compressed` and `body_codec` NULL:
  Markdown, `.txt`, JSON, XML, CSV and source code. Core classifies text through `content_kind`, text
  MIME types whose bytes are valid UTF-8 without NUL, and a generic printable heuristic; there is no
  language-extension allowlist.
- Binary blobs use `body_compressed` and a non-null `body_codec`. They use `zstd` by default, always,
  even when zstd output is larger than the input.
- `--codec` applies to binary blobs only. It accepts `zstd`, `none`, or an extension codec name such
  as `lz4`. Text-readable content ignores `--codec` with a warning and stays `body_raw`.
- `none` and `zstd` are the only built-in codecs. LZ4 and other algorithms are `kumonosu-codec-<name>`
  extensions; see [Codec Extensions](codec-extensions.md).
- The codec is recorded per compressed row in `body_codec`; there is no bundle-wide or media-wide
  assumption. Different binary rows in the same bundle may use different codecs.
- `body_codec` is core-owned; extensions cannot set or override it.
- `show --out`, MCP reads and export write `body_raw` directly or decode `body_compressed` using the
  stored codec. A missing codec fails with `CODEC_UNAVAILABLE`, not an empty body.
- `show --json` reports the body form, `body_codec` (null for text), and original/stored sizes.
- `content_metadata` is plain JSON and is not compressed by the body codec; it is separately
  size-limited.

## 4. Discovery and Ingestion

### 4.1 Explicit asset types

```sh
kumonosu ingest ~/notes --assets --asset-types image/jpeg,image/png,application/pdf
kumonosu sync ~/notes --no-assets
```

- `--assets` enables blob scanning for `ingest`, `rebuild` and `sync`. A bundle with no stored asset
  filter stays Markdown-only.
- `--asset-types` accepts comma-separated MIME types and suffix wildcards such as `image/*`; it
  implies `--assets`.
- `--assets` without `--asset-types`, an extension capability, or a stored bundle filter exits `2`
  with `ASSET_TYPES_REQUIRED`.
- The resolved filter is stored per bundle in `bundles.asset_types_json`. `rebuild` and `sync` reuse
  it when neither flag is given, so blobs stay indexed without repeating flags.
- `--asset-types` on a later run replaces the stored filter.
- `--no-assets` clears the stored filter; the next ingest, rebuild or sync removes the bundle's blob
  rows. Combining it with `--assets` or `--asset-types` exits `2` with `INVALID_REQUEST`.
- Blob ingestion requires persistent SQLite storage; the removed `--no-db` is rejected with the
  migration error.
- Files are matched by detected media type, not by hardcoded core extensions.

### 4.2 Project analyzer discovery

When `--with-enricher code` names an extension that declares `"analysis_modes": ["project"]`, core
scans the extension's `source_extensions` automatically. This path does not require `--assets` or
`--asset-types`; it discovers only the declared source extensions and stores the resolved filter like
any other asset scan. A write without the code enricher remains Markdown-only.

The source extension table and limits are defined in [Kumonosu Code Extension](kumonosu-code.md).

### 4.3 Extension capability declaration

An extension may expose a machine-readable description:

```sh
kumonosu-image --describe --json
```

```json
{
  "v": "kumonosu.extension/v1",
  "name": "image",
  "asset_types": ["image/jpeg", "image/png", "image/webp", "image/gif"],
  "requires": [
    {"name": "kumonosu", "min_version": "0.8.0"},
    {"name": "kumonosu-ai", "min_version": "0.8.0"}
  ]
}
```

- When `--asset-types` is absent and `--with-enricher <name>` is set, core uses the extension's
  `asset_types`; otherwise the stored bundle filter applies.
- When both are present, `--asset-types` wins.
- `requires` is informational for core and authoritative for the extension installer/runtime.
- The human `--describe` output remains valid; `--json` is the machine contract.

### 4.4 Media type detection

- Core maps known extensions and magic bytes to a MIME type.
- Known source extensions keep their language media type (`text/x-go`, `text/x-python`,
  `text/x-rust`, and so on) when the bytes are valid UTF-8 without NUL. Content sniffing must not
  downgrade them to `text/plain`.
- A mismatch warning is not emitted for a known text or source extension whose bytes are text.
- Unknown binaries use `application/octet-stream`.
- A mismatch between extension and magic bytes is a warning; the detected type is stored.
- Core does not reject a type merely because it does not understand it; the asset filter and
  extension decide.

### 4.5 Limits

| Limit | Value | Behavior |
| --- | --- | --- |
| Single blob | 32 MiB | Warning and skip; `--strict` fails |
| Blob per bundle | 1 GiB | Warning and skip; `--strict` fails |
| `content_metadata` | 2 MiB | Warning; metadata discarded, document kept |
| `text` | 1 MiB | Truncated or rejected by the extension |
| Enrichment response | 4 MiB | `EXTENSION_PROTOCOL`; the bound carries 2 MiB metadata |

Symlinks that escape the bundle and non-regular files are rejected. `.git` and `node_modules` are
ignored, as in the Markdown parser.

### 4.6 Blob document shape

- `id` and `file_path` are the bundle-relative path.
- `title` starts empty; `kumonosu list`/`show` fall back to the filename when empty.
- `description` and `keywords` start empty.
- Blob documents are exempt from OKF `type`/`keywords` validation; they are not Markdown concepts.
- `content_metadata` starts `{"v":1}`.
- Text-readable blobs use `body_raw` and leave `body_codec` NULL.
- Source code files use `content_kind='blob'`, `doc_type='Code'`, a language media type and
  `body_raw`.
- Symbol and external dependency documents use `content_kind='symbol'` and a synthetic path; their
  `body_raw` is the signature or summary, never the whole source file.
- Binary blobs use `body_compressed` and a non-null `body_codec`.
- `doc_type` may be set by the extension.
- The title/description/keywords precedence is defined in §5.

## 5. Enrichment

### 5.1 Request additions

The enrichment request adds an optional `media_type`:

```json
{
  "v": "kumonosu.cli/v1",
  "type": "enrichment_request",
  "media_type": "image/png",
  "doc_id": "photos/cat.png",
  "doc_path": "photos/cat.png",
  "bundle_root": "/home/user/notes",
  "title": "",
  "frontmatter": {"type": "Image"},
  "body": ""
}
```

The extension reads the blob from `bundle_root`/`doc_path`; core does not send blob bytes over IPC.

### 5.2 Response additions

```json
{
  "v": "kumonosu.cli/v1",
  "inferred_title": "Cat on a windowsill",
  "inferred_description": "A tabby cat resting in afternoon sun.",
  "inferred_text": "Adopt me",
  "inferred_text_source": "ocr",
  "inferred_content_metadata": {
    "v": 1,
    "text": "Adopt me",
    "text_source": "ocr",
    "attributes": {"width": 1280, "height": 960}
  },
  "inferred_keywords": ["cat", "windowsill"],
  "custom_metadata": {"provider": "ollama"}
}
```

Rules:

- `inferred_title` fills the title only when it is empty.
- `inferred_description` fills the description only when it is empty.
- `inferred_keywords` appends to declared keywords, de-duplicated case-insensitively.
- `inferred_text` and `inferred_text_source` populate `content_metadata.text` only when no text is
  already present.
- `inferred_content_metadata` merges into `content_metadata`; `v` is core-owned and cannot change.
  Existing `attributes` keys are preserved; new keys are added.
- `custom_metadata` is stored in the existing `enrichments.data_json` table, keyed by extension and
  document.
- Extensions cannot set `content_kind`, `media_type`, `content_hash`, `body_raw`, `body_compressed`,
  `body_codec` or `file_path`.
- A failed or malformed response keeps the previous metadata and adds one warning.

### 5.3 Text precedence

- Extension-local OCR/extraction text wins over AI transcription.
- For text-readable documents, `inferred_text` is ignored because `body_raw` is already the
  searchable text.
- If the document already has `content_metadata.text`, later extensions do not overwrite it unless
  the user explicitly rebuilds with a different enricher.
- If no text exists, the extension may use `inferred_text`.
- If a description is empty and text exists, `kumonosu show`/search may display a short text excerpt;
  the stored description remains empty unless the extension provides one.

## 6. Retrieval

### 6.1 CLI

```sh
kumonosu show ~/notes photos/cat.png --out cat.png --db ~/.kumonosu/index.db
kumonosu show ~/notes photos/cat.png --json --db ~/.kumonosu/index.db
kumonosu list ~/notes --type Image --json
```

- `--out` writes `body_raw` directly or decodes `body_compressed`; an existing file is rejected unless
  `--force` is used.
- `--json` returns metadata, `content_kind`, `media_type`, `content_hash`, body form, `body_codec`
  (null for text), original/stored sizes, `doc_type` and `content_metadata`; it never embeds bytes.
- Without `--out` and with `--json`, the command succeeds with metadata only.
- Human output prints metadata and the path hint; it never prints binary data.

### 6.2 MCP

- Single source: `kumonosu://blob/<doc-id>`.
- Multi-source: `kumonosu://source/<alias>/blob/<doc-id>`.
- `resources/read` returns MCP `blob` content with the stored MIME type.
- `kumonosu_show` includes the resource URI and metadata; it does not embed bytes.
- Missing blobs return the existing resource-not-found error.

### 6.3 Search and list

- Search hits gain optional `content_kind` and `media_type` fields.
- List results gain the same fields and may filter by `media_type` or `doc_type`.
- No search result contains blob bytes.
- Ranking behavior is unchanged; only the FTS body source changes for blobs.

## 7. Export

- Raw export writes `body_raw` directly or the decoded `body_compressed` at its original
  bundle-relative path and includes `content_kind`, `media_type`, body form, `body_codec`,
  `content_metadata`, hash and original/stored sizes in the manifest.
- Synthetic `content_kind='symbol'` documents are not written as files. Raw export writes
  `_code/symbols.json` and `_code/relations.json` and emits one warning per excluded synthetic
  document.
- Encrypted export excludes blob documents in the first slice and emits one warning per skipped
  blob; opaque blob encryption is deferred.
- A missing blob is an export error; Kumonosu never silently drops a blob.
- Blob export requires the persisted SQLite index; there is no transient/no-DB export path.

## 8. Privacy and Security

- Blob bytes are untrusted; core never executes, renders or interprets them.
- Extensions are trusted code and inherit the process environment.
- Core does not send blobs to AI; only extensions do, under their own configuration.
- EXIF and other metadata are extension-owned attributes; core stores them as opaque JSON.
- Blob size and bundle quotas bound resource use.
- Symlink escape and non-regular files are rejected.
- `content_metadata` is validated before storage; oversized or malformed metadata is discarded with
  a warning.

## 9. Contract Additions

| Type | Field | Meaning |
| --- | --- | --- |
| `OkfConcept` | `content_kind` | `document`, `blob` or `symbol` |
| `OkfConcept` | `media_type` | Stored MIME type |
| `OkfConcept` | `content_metadata` | Versioned JSON envelope |
| `ShowResult` | `content_kind`, `media_type`, `content_metadata`, `body_form` (`raw`/`compressed`), `body_codec`, `size`, `stored_size`, `content_hash` | Blob metadata |
| `ListResult` | `content_kind`, `media_type`, `doc_type` | Blob listing metadata |
| Search hits | `content_kind`, `media_type` | Optional result fields |
| `EnrichmentRequest` | `media_type` | Optional media type |
| `EnrichmentResponse` | `inferred_title`, `inferred_description`, `inferred_text`, `inferred_text_source`, `inferred_content_metadata` | Additive fields |
| CLI | `--assets`, `--no-assets`, `--asset-types`, `show --out`, `list --type` | Blob commands |
| MCP | `kumonosu://blob/<id>`, `kumonosu://source/<alias>/blob/<id>` | Blob resources |
| Extension manifest | `kumonosu.extension/v1` with `asset_types`, `requires` | Capability declaration |

All schema changes are additive inside v1. Goldens and schema baselines update in the same change.

## 10. Testing

- Content-kind migration and defaults.
- `content_metadata` envelope validation, size limits and unknown attributes.
- Media type detection, mismatch warnings and unknown binaries; known source extensions keep their
  language media type.
- Opt-in discovery, `--asset-types`, extension `asset_types`, project analyzer source extensions,
  ignored directories and symlink escape.
- Blob ingest with image, PDF-like and arbitrary binary fixtures; no image-specific core behavior.
- Source file documents, symbol documents and external dependency documents use the correct
  `content_kind`, `doc_type` and `body_raw` rules.
- FTS body from `body_raw` for text; from `content_metadata.text` for binary blobs; empty text
  remains searchable by metadata.
- Enrichment precedence: declared wins, inferred fills empty, keywords append, OCR text wins.
- `show --out`, `--force`, JSON metadata and MCP blob bytes.
- Body form: text rows have `body_raw` and NULL codec/compressed; binary rows have
  `body_compressed` and a non-null codec; no row has both or neither.
- Mixed codecs: text rows raw, binary rows zstd, an extension-codec blob round-trips; missing codecs
  fail with `CODEC_UNAVAILABLE`.
- Search/list fields, raw export, encrypted-export warning.
- Raw export excludes synthetic documents and writes `_code/symbols.json` and
  `_code/relations.json`.
- Asset filter persistence across `sync`/`rebuild`, filter replacement, `--no-assets` removal.
- Delete/sync cascade and size quotas.
- Full gate, race suite and calibration unchanged.

Behavior scenarios: [blob-assets.md](https://github.com/prulloac/kumonosu/blob/main/docs/bdd/blob-assets.md).

## 11. Acceptance Criteria

1. A non-Markdown file matching an allowed media type becomes a blob document with a title,
   description, keywords, metadata and one primary blob.
2. Core contains no image, video, audio or PDF branches.
3. `body_raw` is indexed directly; binary extracted text is indexed from `content_metadata.text`; the
   raw blob is never indexed as text.
4. `show --out` and MCP return the exact original bytes from `body_raw` or after decoding
   `body_compressed` with the stored per-row codec.
5. `--assets` is required on first ingest; the resolved filter persists for `rebuild`/`sync`, and
   `--no-assets` clears it. Bundles that never enabled assets are unchanged.
6. AI/extension metadata fills empty fields only; declared metadata always wins.
7. Raw export includes blobs; encrypted export warns and excludes them in the first slice.
8. Removed `--no-db` is rejected with the migration error, ingestion failures preserve the previous state, and quotas are enforced.

## Related Documents

- [ADR 0004: Generic Blob Assets and Content Metadata](../architecture/adr/0004-generic-blob-assets-and-content-metadata.md)
- [Kumonosu Image Extension](kumonosu-image.md)
- [Embeddings](embeddings.md)
- [Compression](compression.md)
- [Codec Extensions](codec-extensions.md)
- [ADR 0006: Codec Extensions and zstd-only Core](../architecture/adr/0006-codec-extensions-and-zstd-only-core.md)
- [Extension Subprocess IPC](extension-ipc.md)
- [Storage & Sync](storage-and-sync.md)
- [Bundle Export](bundle-export.md)
- [MCP Server](mcp-server.md)
- [ROADMAP](../ROADMAP.md)
