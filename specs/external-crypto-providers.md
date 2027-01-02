---
type: specification
title: "External Crypto Providers Specification"
description: "0.7 crypto provider contract for external keys and extensions: Age, HashiCorp Vault, cloud KMS, key isolation and failure behavior."
tags:
  - "specification"
  - "privacy"
  - "crypto"
  - "keys"
  - "v1"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-10-27T00:00:00Z"
status: stable
---

# Specification: External Crypto Providers

## 1. Overview

Privacy directives declare *what* must be encrypted, tokenized or hashed. This spec declares *who*
performs the cryptographic operation. Core ships an in-repo default provider; external providers let
operators keep keys in a dedicated secret store.

```sh
kumonosu show <path> --decrypt --provider age --key-id docs-key
kumonosu audit <path> --verify-keys --provider vault
kumonosu sync <path> --provider kms --json
```

External providers are opt-in. Without one, Kumonosu uses the built-in local provider.

## 2. Goals and Non-Goals

### Goals

- Keep key material outside Kumonosu core, logs and SQLite.
- Support Age files, HashiCorp Vault and cloud KMS.
- Make provider selection explicit and auditable.
- Fail closed for decrypt; fail visibly for encrypt.
- Reuse the subprocess IPC contract from Privacy & Extensions.

### Non-Goals

- Shipping cloud SDKs in the core dependency tree.
- Automatic key discovery or heuristic secret detection.
- Key rotation orchestration.
- Transparent encryption of the whole database.
- Changing existing plaintext behavior.

## 3. Provider Kinds

| Provider | Transport | Key material | Typical use |
| --- | --- | --- | --- |
| `local` (built-in) | in-process | env / `.kumonosu/security.yaml` | default, small teams |
| `age` | subprocess `kumonosu-crypto-age` | Age identity file | offline, file-based keys |
| `vault` | subprocess `kumonosu-crypto-vault` | Vault transit engine | centralized secrets |
| `kms` | subprocess `kumonosu-crypto-kms` | cloud KMS key id | managed keys, audit trails |

- Only `local` is linked into the core binary.
- Every non-local provider resolves as `kumonosu-crypto-<name>` in `$PATH` or `.kumonosu/bin/`, or via
  `providers.<name>.binary` in `.kumonosu/crypto.yaml`.
- `age`, `vault` and `kms` are the reference provider names; any stable name works. The core
  repository ships the subprocess contract and a protocol mock fixture, not those provider binaries.
- Provider names are stable identifiers recorded in directives and audit output.

## 4. Provider Contract

### 4.1 Capabilities

```json
{
  "v": "kumonosu.cli/v1",
  "type": "crypto_capabilities",
  "provider": "vault",
  "operations": ["encrypt", "decrypt", "hash", "tokenize"],
  "algorithms": ["aes-256-gcm", "hmac-sha256"],
  "key_ids": ["ops-prod-key"]
}
```

- Core calls `--capabilities` once per provider process and caches the reply.
- Core validates that a directive's operation and algorithm appear in the provider capabilities
  before invoking encrypt, decrypt, tokenize or hash; missing capabilities fail closed with
  `PRIVACY_PROVIDER_UNSUPPORTED` (exit `3`) before sync writes.
- `key_ids` may be omitted when discovery is not supported.

### 4.2 Encrypt / Decrypt

Request:

```json
{
  "v": "kumonosu.cli/v1",
  "type": "crypto_request",
  "operation": "encrypt",
  "provider": "vault",
  "algorithm": "aes-256-gcm",
  "key_id": "ops-prod-key",
  "plaintext": "Root deployment token: ..."
}
```

Response:

```json
{
  "v": "kumonosu.cli/v1",
  "type": "crypto_response",
  "operation": "encrypt",
  "ciphertext": "vault:v1:...",
  "provider": "vault",
  "key_id": "ops-prod-key",
  "key_version": 4
}
```

- `ciphertext` is opaque base64/text; core stores it verbatim.
- `key_version` is persisted so decrypt can target the right version.
- Decrypt returns `plaintext` with the same envelope shape.
- `hash` returns `digest` and `algorithm`; `tokenize` returns `token` and `algorithm`.

### 4.3 Envelope Rules

- Every response echoes `provider`, `key_id` and (when known) `key_version`.
- Mismatched provider/key/version responses are rejected.
- Core never parses ciphertext internals.
- Provider metadata is stored alongside the directive record for audit.

## 5. Key Isolation

- Keys are never sent to the provider in plaintext over argv; use stdin payloads.
- Core never logs request bodies, plaintext, ciphertext or key material.
- SQLite stores only `key_id`, `key_version` and provider metadata, never key bytes.
- `.kumonosu/security.yaml` is read but never written by crypto providers.
- Environment variables remain the fallback for the `local` provider only.
- Extension stdout is parsed strictly; unknown fields are ignored, malformed JSON is an error.

## 6. Selection and Configuration

```yaml
# .kumonosu/crypto.yaml
default_provider: vault
providers:
  vault:
    binary: kumonosu-crypto-vault
  age:
    binary: kumonosu-crypto-age
```

- Core interprets only `default_provider` and each provider's `binary`. Provider-specific settings
  (such as Vault address/mount or Age identity file) live in the provider's own configuration or
  environment, not in core's `crypto.yaml`.
- CLI `--provider` overrides the configured default.
- Directives may pin `provider` and `key_id`; a CLI override that conflicts with a pin fails
  validation.
- `kumonosu sync` records the provider used for each directive.
- Changing the default provider does not re-encrypt existing content.

## 7. Failure Behavior

| Condition | Behavior |
| --- | --- |
| Provider binary missing | `KEY_UNAVAILABLE`; encrypt fails, decrypt fails closed |
| Unsupported operation | validation error before sync |
| Unsupported algorithm | validation error before sync |
| Timeout (default 5s) | `KEY_UNAVAILABLE`; no partial write |
| Non-zero exit | `KEY_UNAVAILABLE`; no partial write |
| Invalid JSON | `KEY_UNAVAILABLE`; no partial write |
| Wrong key version | `KEY_UNAVAILABLE`; decrypt fails closed |
| Vault/KMS unreachable | `KEY_UNAVAILABLE`; retry once, then fail |

- Encrypt failure aborts the sync transaction; the previous document version is retained.
- Decrypt failure exits `3` for `show --decrypt`, matching the privacy spec.
- `audit --verify-keys` reports `KEY_UNAVAILABLE` as a warning, not an error, unless
  `--fail-on error` is combined with an explicit strict flag.

## 8. Audit Integration

`kumonosu audit --verify-keys` checks each referenced directive against the resolved provider's
capabilities and emits one `KEY_UNAVAILABLE` warning finding per missing key or unsatisfied
directive, with concept and key id in the finding.

- There is no separate structured per-provider status object in the audit contract; the finding
  code, severity, concept, key id and message are the stable output.
- Audit never decrypts content; it performs a provider capability/version check only.
- Missing providers or unsupported capabilities also report `KEY_UNAVAILABLE` rather than
  decrypting or silently skipping the directive.

## 9. Security Requirements

- No plaintext or key material in error messages.
- No provider request/response bodies in debug logs.
- Subprocess environment is minimal; secrets are not inherited unless explicitly configured.
- Providers must not write to the bundle or `.kumonosu/index.db`.
- TLS verification is on by default for Vault/KMS; disabling it requires an explicit flag and
  produces an audit warning.

## 10. Testing

- Mock provider implementing all four operations and capabilities (in core tests).
- Encrypt/decrypt round-trip and capability validation through the mock provider.
- Capability mismatch and unsupported algorithm rejected before invocation.
- Missing provider, timeout, non-zero exit, invalid JSON.
- Wrong key version.
- Key isolation: no key material in DB, logs or argv.
- Audit `KEY_UNAVAILABLE` finding matrix.
- Concurrent sync with one provider process.
- Race suite.

## 11. Acceptance Criteria

- Core works with only the built-in `local` provider.
- External providers never receive keys over argv and never leak them to logs.
- Encrypt failures abort the transaction without partial writes.
- Decrypt failures fail closed with exit code `3`.
- Audit reports provider/key status without decrypting content.
- Provider changes do not silently re-encrypt existing documents.
- Contract payloads validate against `kumonosu.cli/v1`.

## Related Documents

- [Privacy & Extensions](../architecture/privacy-and-extensions.md)
- [Storage & Sync](storage-and-sync.md)
- [Kumonosu Audit](kumonosu-audit.md)
- [ROADMAP](../ROADMAP.md)
