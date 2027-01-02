---
type: specification
title: "Kumonosu AI Extension Specification"
description: "Reference kumonosu-ai subprocess extension: Ollama, OpenAI-compatible and Gemini providers, enrichment, vision, embeddings, reranking and sensitive redaction."
tags:
  - "specification"
  - "extension"
  - "ai"
  - "privacy"
  - "v1"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-10-30T00:00:00Z"
status: stable
---

# Specification: Kumonosu AI Extension

## 1. Overview

`kumonosu-ai` is an optional reference extension maintained in
[`prulloac/kumonosu-ai`](https://github.com/prulloac/kumonosu-ai). It speaks the `kumonosu.cli/v1` subprocess
protocol from [Extension Subprocess IPC](extension-ipc.md) and provides:

- keyword and summary enrichment during `ingest`, `rebuild` and `sync`;
- optional reranking during `search`;
- vision-based title, description, keywords and text extraction for `kumonosu-image`;
- embedding requests for core semantic search.

Core never depends on the plugin: missing binaries, provider outages, timeouts, malformed output and
non-zero exits fall back to deterministic core behavior.

Non-goals:

- Bundling model weights, a runtime or provider SDKs.
- Streaming responses, tool calling or conversation state.
- Auto-promoting inferred keywords into source files.
- Bypassing core privacy redaction.
- Prompt tuning per bundle beyond the config file.

## 2. Contract

### 2.1 Installation and invocation

```sh
kumonosu ingest <path> --with-enricher ai --db ~/.kumonosu/index.db
kumonosu search <path> "<query>" --rerank ai
```

- Install without compiling with the user-level installer:
  `curl -fsSL https://raw.githubusercontent.com/prulloac/kumonosu-ai/main/scripts/install.sh | sh`
  (Linux/macOS) or
  `irm https://raw.githubusercontent.com/prulloac/kumonosu-ai/main/scripts/install.ps1 | iex`
  (Windows). It verifies the release checksum and defaults to `~/.local/bin` or
  `%LOCALAPPDATA%\Programs\kumonosu\bin`.
- `go install github.com/prulloac/kumonosu-ai@latest` and release archives remain available.
- The binary is named `kumonosu-ai`, installed in `$PATH` or `<bundle>/.kumonosu/bin/`.
- One request per process, JSON on stdin and stdout, `v: kumonosu.cli/v1`.
- The plugin honors the runner timeout; it also applies its own provider timeout.
- Exit `0` with a valid response on success; any other exit is a failed extension call.
- `kumonosu-ai --describe` prints the human report: provider, models, `vision`, `embedding`, protocol
  and the consent note. It never prints key values.
- `kumonosu-ai --describe --json` prints the `kumonosu.extension/v1` machine manifest that
  `kumonosu extensions check` reads:

  ```json
  {
    "v": "kumonosu.extension/v1",
    "name": "ai",
    "version": "<release tag, or dev>",
    "protocols": ["kumonosu.cli/v1"],
    "analysis_modes": ["document"]
  }
  ```

  The manifest carries no configuration values, endpoints or key names. Human output is unchanged
  when `--json` is absent.

### 2.2 Enrichment

Request (from core, already redacted):

```json
{
  "v": "kumonosu.cli/v1",
  "type": "enrichment_request",
  "doc_id": "docs/adr-004.md",
  "title": "Database Storage Selection",
  "frontmatter": {"type": "adr", "keywords": ["database"]},
  "body": "We decided to adopt pure-Go SQLite..."
}
```

Response:

```json
{
  "v": "kumonosu.cli/v1",
  "inferred_keywords": ["sqlite", "cgo-free", "wal"],
  "custom_metadata": {"summary": "Selection of pure-Go SQLite for static builds."}
}
```

- Prompt requests a strict JSON object with `inferred_keywords` and `custom_metadata`.
- Keywords are trimmed, de-duplicated case-insensitively and capped at 32 by core.
- Non-JSON or malformed model output is an error; core keeps the previous enrichment.
- `temperature: 0` and JSON response modes are requested where the provider supports them.

### 2.3 Reranking

Request:

```json
{
  "v": "kumonosu.cli/v1",
  "type": "rerank_request",
  "query": "zero cgo database",
  "candidates": [
    {"id": "a", "keyword_score": 0.8, "lexical_score": 0.7, "fuzzy_score": 0.4}
  ]
}
```

Response:

```json
{
  "v": "kumonosu.cli/v1",
  "ranked_candidates": [{"id": "a", "rerank_score": 0.92}]
}
```

- The plugin sends the query, candidate ids and scores to the model and asks for a score in `[0,1]`.
- Scores are clamped; ids must match the input set exactly. Core validates coverage again.
- Missing ids or duplicates are an error; core keeps the core ordering.

### 2.4 Configuration

```yaml
# <bundle>/.kumonosu/ai.yaml or $KUMONOSU_AI_CONFIG
provider: ollama          # ollama | openai | gemini
model: qwen2.5:7b
vision_model: qwen2.5vl
embedding_model: nomic-embed-text
base_url: http://127.0.0.1:11434
api_key_env: KUMONOSU_AI_API_KEY
allow_sensitive: false
timeout: 30s
```

| Field | Default | Override |
| --- | --- | --- |
| `provider` | `ollama` | `KUMONOSU_AI_PROVIDER` |
| `model` | `qwen2.5:7b` | `KUMONOSU_AI_MODEL` |
| `vision_model` | `model` | `KUMONOSU_AI_VISION_MODEL` |
| `embedding_model` | provider default | `KUMONOSU_AI_EMBEDDING_MODEL` |
| `base_url` | provider default | `KUMONOSU_AI_BASE_URL` |
| `api_key_env` | `KUMONOSU_AI_API_KEY` | — |
| `allow_sensitive` | `false` | `KUMONOSU_AI_ALLOW_SENSITIVE` |
| `timeout` | `30s` | `KUMONOSU_AI_TIMEOUT` |

- Defaults: Ollama `http://127.0.0.1:11434`, OpenAI `https://api.openai.com/v1`,
  Gemini `https://generativelanguage.googleapis.com`.
- Missing config is valid; defaults apply.
- Unknown fields are ignored; invalid provider, duration or URL exits non-zero.
- `allow_sensitive` is advisory: core redacts before IPC, so the plugin cannot recover protected
  text. It controls whether the plugin logs that redaction occurred.
- API keys come from the environment named by `api_key_env`; keys never appear in config, errors or
  logs.
- `vision_model` must be vision-capable; `embedding_model` must be an embedding model. Provider
  errors surface as normal failures.
- `--describe` reports the provider, models, `vision: true/false`, `embedding: true/false` and the
  protocol; it never prints key values. The `--json` manifest in §2.1 is the machine-readable form.

### 2.5 Provider shapes

| Provider | Endpoint | Request | Response |
| --- | --- | --- | --- |
| `ollama` | `POST /api/chat` | `model`, `messages`, `stream:false`, `format:"json"` | `message.content` |
| `openai` | `POST <base_url>/chat/completions` | `model`, `messages`, `temperature:0`, `response_format` | `choices[0].message.content` |
| `gemini` | `POST <base_url>/v1beta/models/<model>:generateContent` | `contents`, `generationConfig` | `candidates[0].content.parts[0].text` |

- OpenAI authorization uses `Authorization: Bearer <key>`.
- Gemini uses `x-goog-api-key`; the key is never placed in the URL.
- HTTP non-2xx, timeouts and invalid JSON are errors with provider name and status only.

### 2.6 Privacy

- Core redaction rules:
  - documents with `encrypt`, `tokenize` or `hash` directives send `[redacted]` instead of the body;
  - mixed documents replace protected inline spans with `[redacted]` and keep surrounding prose;
  - metadata (title, keywords, frontmatter) is public and may be sent.
- Per-document opt-in is `privacy.ai.send: true` in frontmatter; it sends the body unredacted.
- The plugin never receives key material, ciphertext or `.kumonosu/index.db`.
- Vision requests from `kumonosu-image` carry image bytes and EXIF directly; they are not subject to core
  text redaction. The image enricher is an explicit operator choice.
- Plugin logs and errors never include document bodies or keys.
- Cloud providers are expected to be chosen deliberately by the operator; no heuristic detection.

### 2.7 Vision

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

Response:

```json
{
  "v": "kumonosu.cli/v1",
  "title": "Cat on a windowsill",
  "description": "A tabby cat resting in afternoon sun.",
  "text": "Adopt me",
  "keywords": ["cat", "windowsill", "sunlight"]
}
```

- `kumonosu-image` base64-encodes the image; core never carries blob bytes.
- `vision_model` is used; if it is empty, `model` is used.
- `text` and `exif` are optional context; `text` takes precedence over any transcription returned.
- The plugin asks for a strict JSON object; malformed output is an error.
- Image size is capped at 20 MiB after base64 decoding; larger requests exit `1`.
- Provider payloads:
  - Ollama: user message with `images: [base64]`.
  - OpenAI-compatible: content array with `image_url` data URL.
  - Gemini: `inlineData` part with `mimeType` and `data`.

### 2.8 Embeddings

Request:

```json
{
  "v": "kumonosu.cli/v1",
  "type": "embedding_request",
  "text": "Searchable text or query",
  "media_type": "text/plain",
  "model": "nomic-embed-text"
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

- `embedding_model` is used; if it is empty, the provider default applies.
- The response model and dimension are validated by core; they must match the configured embedder.
- Providers:
  - Ollama: `POST /api/embed` with `model`, `input`.
  - OpenAI-compatible: `POST /embeddings` with `model`, `input`.
  - Gemini: `POST /v1beta/models/<model>:embedContent`.
- Vectors are finite float32 values; core normalizes them before storage.
- The plugin only embeds text in this slice; image/audio/video embeddings are separate spaces and
  models.

## 3. Behavior

1. Read and bound stdin to 32 MiB. A `vision_request` may carry a 20 MiB image; base64 and JSON
   overhead fit within the bound.
2. Load config from `KUMONOSU_AI_CONFIG` or `<cwd>/.kumonosu/ai.yaml`.
3. Dispatch on `type` (`enrichment_request`, `vision_request`, `embedding_request`,
   `rerank_request`).
4. Build a deterministic prompt with temperature 0 and a JSON response format.
5. Call the provider with the configured timeout.
6. Extract and validate the JSON object.
7. Emit the `kumonosu.cli/v1` response on stdout; exit `0`.
8. On any failure, write a bounded diagnostic to stderr and exit `1`.

## 4. Data Flow

```text
core concept -> privacy redaction -> kumonosu-ai subprocess -> provider HTTP
             -> JSON response -> core validation -> keywords/rerank

kumonosu-image -> image bytes + OCR + EXIF -> kumonosu-ai subprocess -> provider HTTP
            -> JSON response -> kumonosu-image validation -> core persist

core text/query -> kumonosu-ai embedding_request -> provider HTTP
                -> vector response -> core validation -> document_embeddings + vec0
```

## 5. Validation and Errors

| Condition | Behavior |
| --- | --- |
| Missing config | Defaults |
| Invalid provider/duration/URL | Exit `1`, no stdout |
| Missing API key for cloud provider | Exit `1`, provider name only |
| Provider non-2xx | Exit `1`, status only |
| Provider timeout | Exit `1` |
| Malformed model JSON | Exit `1` |
| Unknown request type | Exit `1` |
| Oversized stdin | Exit `1` |

Core reports these as `EXTENSION_FAILED` or `EXTENSION_TIMEOUT` warnings and continues.

## 6. Testing

- `kumonosu-ai` unit tests with `httptest` for Ollama, OpenAI and Gemini shapes, plus fixture-driven
  conformance tests against `contract/v1/golden/extension-ipc/`.
- Enrichment and rerank protocol round-trips, including clamping and malformed output.
- Vision round-trips for Ollama, OpenAI-compatible and Gemini payloads; malformed/oversized images.
- Embedding round-trips for all three providers; dimension and finite-value validation.
- Config defaults, env overrides and invalid values.
- No API key, body, image or EXIF content in errors.
- Core redaction: encrypted/tokenized/hashed bodies become `[redacted]`; `privacy.ai.send: true`
  passes plaintext; mixed spans preserve surrounding prose.
- End-to-end: fake extension proves enrichment keywords are persisted and rerank reorders.
- Full gate and calibration unchanged.

## 7. Acceptance Criteria

- `kumonosu-ai` runs as a standalone extension with no core dependency.
- Ollama works by default; OpenAI-compatible and Gemini providers work with configured endpoints.
- Inferred keywords, vision metadata and embeddings are validated by core and degrade safely.
- `kumonosu-ai` can serve as the vision backend for `kumonosu-image` and the embedder for semantic search.
- Protected text content never reaches the plugin without `privacy.ai.send: true`; vision images are
  governed by the explicit image enricher.
- Keys, bodies, images and EXIF never appear in logs or errors.
- The full verification gate stays green.

## Related Documents

- [Extension Subprocess IPC](extension-ipc.md)
- [Generic Blob Assets](blob-assets.md)
- [Kumonosu Image Extension](kumonosu-image.md)
- [Embeddings](embeddings.md)
- [Kumonosu AI repository](https://github.com/prulloac/kumonosu-ai)
- [ADR 0003: Extension Protocol Ownership and kumonosu-ai Extraction](../architecture/adr/0003-extension-protocol-ownership-and-kumonosu-ai-extraction.md)
- [Privacy Directives](privacy-directives.md)
- [BM25 Ranking](bm25-ranking.md)
- [ROADMAP](../ROADMAP.md)
