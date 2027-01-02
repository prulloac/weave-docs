---
type: specification
title: "Kumonosu Image Extension Specification"
description: "First generic blob consumer: image OCR, EXIF, dimensions, kumonosu-ai vision metadata and a user-level installer dependency on kumonosu-ai."
tags:
  - "specification"
  - "extension"
  - "image"
  - "ocr"
  - "vision"
  - "0.7"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-11-03T00:00:00Z"
status: stable
---

# Specification: Kumonosu Image Extension

## 1. Overview

`kumonosu-image` is the first consumer of Kumonosu’s generic blob assets. It enriches image documents with
OCR text, EXIF, dimensions, title, description and keywords. It treats images as opaque blobs; core
does not know what an image is.

`kumonosu-image` depends on `kumonosu-ai` for vision and is installed as a standalone `kumonosu-<name>`
extension. It never writes the database and never creates tables.

## 2. Scope

In scope:

- image media types: `image/jpeg`, `image/png`, `image/webp`, `image/gif`;
- local OCR when available;
- EXIF extraction and dimensions;
- vision-based title, description, keywords and text fallback;
- metadata precedence and failure fallback;
- installer/runtime dependency on `kumonosu-ai >= 0.8.0` and `kumonosu >= 0.8.0`.

Non-goals:

- image editing, thumbnails, OCR training, object detection or face recognition;
- raw image embeddings in the first slice (the embedding schema supports them later);
- core image parsing or image-specific branches;
- a separate database, cache or sidecar store;
- encrypted blob export.

## 3. Capability Contract

`kumonosu-image --describe --json` returns:

```json
{
  "v": "kumonosu.extension/v1",
  "name": "image",
  "asset_types": ["image/jpeg", "image/png", "image/webp", "image/gif"],
  "requires": [
    {"name": "kumonosu", "min_version": "0.8.0"}
  ],
  "capabilities": ["vision", "ocr", "exif"]
}
```

- Core uses `asset_types` when `--asset-types` is absent.
- `requires` declares only the core requirement so selection is not refused when `kumonosu-ai` is
  missing or old. The `kumonosu-ai >= 0.8.0` dependency is authoritative for the installer and the
  extension's runtime check; failure degrades to local metadata with a warning.
- The human `--describe` output remains available and includes vision/provider dependency
  information without secrets.

## 4. Ingest Flow

1. Core discovers a file whose media type matches `asset_types`.
2. Core stages a blob document and invokes `kumonosu-image` as the enricher.
3. `kumonosu-image` reads the image from `bundle_root`/`doc_path`.
4. It verifies the media type and magic bytes.
5. It tries local OCR, then extracts EXIF and dimensions.
6. It calls `kumonosu-ai` with the image, OCR text and EXIF context.
7. It returns `inferred_title`, `inferred_description`, `inferred_text`,
   `inferred_text_source`, `inferred_content_metadata`, `inferred_keywords` and
   `custom_metadata`.
8. Core persists the blob, metadata and enrichment in the same write transaction.

The extension does not receive or send the blob through core IPC; it reads the source file directly.

## 5. OCR

- If a local OCR backend is available (Tesseract), it runs first.
- If local OCR is unavailable or returns no text, `kumonosu-ai` is asked to transcribe.
- Local OCR text takes precedence over AI transcription.
- `text_source` is `ocr` for local OCR and `vision` for AI transcription.
- OCR language is configurable with `--ocr-lang <lang>` (or `KUMONOSU_IMAGE_OCR_LANG`); default `eng`.
- OCR text is stored in `content_metadata.text` and indexed as the FTS body.
- If no OCR text exists, the document remains searchable by title, description and keywords.
- A description is always AI-generated; if AI returns none and OCR text exists, a short OCR excerpt
  may be used as the display fallback, but the stored description stays empty.

## 6. EXIF and Dimensions

- Extract EXIF for JPEG (APP1), PNG (`eXIf`) and WebP (`EXIF`); GIF has no EXIF and keeps
  dimensions/OCR/vision metadata.
- Store the normalized object in `content_metadata.attributes.exif`.
- Store `width` and `height` in `content_metadata.attributes`.
- Always send EXIF to `kumonosu-ai` alongside the image, as context for title/description/keywords.
- EXIF may contain GPS, camera and timestamp data. The provider is selected by `kumonosu-ai` config; no
  separate image consent flag is added.
- `kumonosu-image --describe` must state that EXIF is sent to the configured AI provider.
- Store the original image bytes; do not re-encode for storage. Images are binary blobs, so the bytes
  live in `body_compressed` with `body_codec = zstd` by default; `--codec` can select `none` or an
  extension codec. `body_raw` is NULL. `show --out` decodes using that row's codec.
- AI payload preparation may strip nothing; EXIF is intentionally included.

## 7. AI Vision

### 7.1 Extension-to-extension request

`kumonosu-image` invokes `kumonosu-ai` with:

```json
{
  "v": "kumonosu.cli/v1",
  "type": "vision_request",
  "media_type": "image/jpeg",
  "image": "<base64>",
  "text": "OCR text, if any",
  "exif": {"Make": "Apple", "Model": "iPhone 15"},
  "prompt": "Return JSON with title, description, keywords and optional text."
}
```

`kumonosu-ai` returns:

```json
{
  "v": "kumonosu.cli/v1",
  "title": "Cat on a windowsill",
  "description": "A tabby cat resting in afternoon sun.",
  "text": "Adopt me",
  "keywords": ["cat", "windowsill", "sunlight"]
}
```

- `kumonosu-image` validates the response shape and size.
- `kumonosu-ai` must use a vision-capable model; `kumonosu-ai --describe` reports `vision: true`.
- Provider payloads are defined in the AI extension spec.
- Image size sent to AI is capped at 20 MiB after base64 decoding; larger images (up to the 32 MiB
  blob limit) skip AI with an `IMAGE_TOO_LARGE` warning and keep local OCR/EXIF/dimensions.
- The runner timeout applies; document `kumonosu ingest --timeout 60s` for slow local vision models.

### 7.2 Precedence

- Declared title/description wins.
- AI title/description fills empty fields only.
- AI keywords append to declared keywords.
- OCR text wins over AI transcription.
- EXIF is always stored; AI may use it but cannot replace it.
- `custom_metadata` stores provider, model, source (`ocr`, `vision`, `mixed`), OCR/vision flags,
  confidence and raw timing (`timing.ocr_ms`, `timing.vision_ms`, `timing.total_ms`); optional
  provider metadata passes through from `kumonosu-ai` and the object is persisted in
  `enrichments.data_json`.

### 7.3 Failure fallback

| Condition | Behavior |
| --- | --- |
| `kumonosu-ai` missing or too old | `MISSING_DEPENDENCY` warning; image still ingested with OCR/EXIF/dimensions |
| Image over 20 MiB (<=32 MiB) | `IMAGE_TOO_LARGE` warning; skip AI and keep local OCR/EXIF/dimensions |
| Provider timeout/non-2xx | Warning; keep OCR/EXIF/dimensions |
| Malformed AI response | Warning; keep valid local metadata |
| OCR backend missing | Use `kumonosu-ai` transcription |
| OCR and AI text empty | Blob remains searchable by metadata |
| Magic/declared MIME mismatch | Warning (`MEDIA_TYPE_MISMATCH`); use detected type |
| Unsupported image format | `UNSUPPORTED_IMAGE` rejection; no enrichment applied |

A failed extension never aborts the document write. When AI or OCR degrades but local metadata is
available, the extension returns a successful response with `warnings`; core counts them and keeps
the local metadata. A non-zero exit keeps the previous document state and counts one warning.

## 8. Formats and Limits

| Item | Rule |
| --- | --- |
| JPEG | `image/jpeg` |
| PNG | `image/png` |
| WebP | `image/webp` |
| GIF | `image/gif` |
| Maximum blob | 32 MiB |
| Maximum AI payload | 20 MiB |
| OCR text | 1 MiB |
| EXIF JSON | 256 KiB |
| Dimensions | Positive integers; omit if unknown |

- MIME detection uses the declared `media_type`, extension and magic bytes; magic bytes decide the
  stored format and a mismatch is a warning.
- OCR and vision text share the 1 MiB `content_metadata.text` bound; longer output is truncated.
- A mismatch is a warning; `kumonosu-image` rejects unsupported media types with
  `UNSUPPORTED_IMAGE`.
- Animated GIF/WebP are stored as-is; only the first frame is used for vision/OCR.
- HEIC/AVIF are not supported in the first slice.

## 9. Dependency and Installation

`kumonosu-image` requires:

- `kumonosu >= 0.8.0` for generic blob assets;
- `kumonosu-ai >= 0.8.0` for vision.

The installer:

- installs `kumonosu-image` to the user-level bin directory;
- checks for `kumonosu-ai` and installs or upgrades it into the same directory when missing or below the
  minimum;
- verifies `kumonosu-ai --version` and the minimum version;
- supports `--no-ai` to skip automatic installation;
- prints actionable errors when `kumonosu` is too old or missing.

At runtime:

- `kumonosu-image` locates `kumonosu-ai` on `PATH` or in the bundle’s `.kumonosu/bin/`;
- missing or old `kumonosu-ai` yields a `MISSING_DEPENDENCY` warning with the install command; local
  OCR/EXIF/dimensions still enrich the document (the manifest `requires` list intentionally omits
  `kumonosu-ai` so core selection does not refuse it);
- `kumonosu-image --describe` reports the exact requirements.

Homebrew/Scoop dependencies are a later delivery concern; `go install` users install both binaries
and receive the runtime check.

## 10. Retrieval and Search

All retrieval is generic core behavior:

- `kumonosu show <id> --out image.ext` writes the original image;
- `kumonosu show --json` returns metadata, media type, hash, size, EXIF, dimensions and OCR text;
- MCP returns `kumonosu://blob/<id>` or `kumonosu://source/<alias>/blob/<id>` as a blob;
- search uses OCR text as FTS body and title/description/keywords from AI;
- no image-specific search or retrieval in core.

## 11. Testing

- OCR precedence: local OCR text wins over vision transcription; `--ocr-lang` and env selection.
- No OCR: vision text is used.
- No OCR and no vision text: metadata-only search works.
- EXIF stored (JPEG/PNG/WebP) and sent to `kumonosu-ai`.
- AI fills only empty title/description; declared metadata wins.
- JPEG, PNG, WebP, GIF fixtures; magic mismatch warning; unsupported format rejection.
- Images over 20 MiB skip AI with `IMAGE_TOO_LARGE` and keep local metadata.
- AI missing, timeout, malformed response and missing model fallbacks with warnings.
- `custom_metadata` carries provider/model/source flags/timing.
- Installer installs `kumonosu-ai` and enforces the minimum version.
- `kumonosu-image --describe --json` and human output capability/dependency shape.
- Full gate, race suite and no network in unit tests.

Core integration behavior is covered by the dedicated suite
`kumonosu/cmd/kumonosu/kumonosu_image_bdd_test.go` and
[kumonosu-image.md](https://github.com/prulloac/kumonosu/blob/main/docs/bdd/kumonosu-image.md). The
`kumonosu-image` repository owns provider, OCR and installer scenarios. Generic blob scenarios stay in
[blob-assets.md](https://github.com/prulloac/kumonosu/blob/main/docs/bdd/blob-assets.md).

## 12. Acceptance Criteria

1. `kumonosu ingest --assets --with-enricher image` ingests supported images into blob documents.
2. OCR text is stored in `content_metadata.text` and is searchable.
3. EXIF and dimensions are stored and EXIF is sent to the configured AI provider.
4. AI fills empty title/description and appends keywords; declared values win.
5. `show --out` and MCP return the exact image bytes.
6. `kumonosu-image` never writes the database or creates tables.
7. The installer installs a vision-capable `kumonosu-ai` and runtime checks the version.
8. Failed AI/OCR leaves a usable image document with warnings.
9. Core has no image-specific branches.

## Related Documents

- [Generic Blob Assets](blob-assets.md)
- [ADR 0004: Generic Blob Assets and Content Metadata](../architecture/adr/0004-generic-blob-assets-and-content-metadata.md)
- [Kumonosu AI Extension](kumonosu-ai-plugin.md)
- [Extension Subprocess IPC](extension-ipc.md)
- [Embeddings](embeddings.md)
- [ROADMAP](../ROADMAP.md)
