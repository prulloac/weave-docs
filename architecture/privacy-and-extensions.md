---
type: architecture
title: "Privacy & Extension Architecture"
description: "Architecture summary for explicit encryption, tokenization and hashing directives plus Git-style subprocess extensions over kumonosu.cli/v1."
tags:
  - "architecture"
  - "privacy"
  - "crypto"
  - "extensions"
  - "v1"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-10-27T00:00:00Z"
status: stable
---

# Privacy & Extension Architecture

> Privacy directives are specified in detail in
> [Privacy Directives](../specs/privacy-directives.md), which owns the parser, key resolution,
> storage, search and CLI contract. Extension subprocess discovery, the `kumonosu.cli/v1` transport and
> the enrichment/rerank consumers are specified in
> [Extension Subprocess IPC](../specs/extension-ipc.md). This document keeps the architecture summary.

## 1. Privacy Directives

Kumonosu enforces sensitive data boundaries **deliberately declared by the user**. Heuristic regex detectors are prohibited to avoid accidental data leakage and false positives.

### 1.1 Directives Syntax

#### Frontmatter (File-Level)

Encrypts or tokenizes the entire document body:

```yaml
---
title: "Core Database Incident Protocol"
type: runbook
keywords: [infra, database, credentials]
privacy:
  policy: encrypt
  provider: aes-256-gcm
  key_id: ops-prod-key
---
```

#### Inline Directives (Block-Level)

Encloses sensitive spans within standard CommonMark HTML comments:

```markdown
The staging bastion host is accessible via `bastion.internal`.

<!-- kumonosu:encrypt provider="aes-256-gcm" key_id="staging-secrets" -->
Root deployment token: sec_live_994821a8f9
<!-- /kumonosu:encrypt -->

Audit logs reference customer accounts:
<!-- kumonosu:tokenize provider="hmac-sha256" key_id="tenant-salt" -->
Account ID: internal-client-alpha
<!-- /kumonosu:tokenize -->
```

### 1.2 Directive Actions & Search Behavior

| Directive | Storage in SQLite (`show`) | FTS5 Indexing (`search`) | Search Retrieval Mode |
| --- | --- | --- | --- |
| `kumonosu:encrypt` | AES-256-GCM ciphertext BLOB | Excluded completely | Omitted from search. Restored on `kumonosu show --decrypt` with key. |
| `kumonosu:tokenize` | Pseudonym alias | Indexes pseudonym token | Searchable via matching token query. |
| `kumonosu:hash` | HMAC-SHA256 hex digest | Indexes digest | **Exact match only** (`HMAC(query) == digest`). Trigram/fuzzy bypassed. |

### 1.3 Key Resolution Order

1. **Environment Variables:** `KUMONOSU_KEY_<KEY_ID_UPPERCASE>` (e.g., `KUMONOSU_KEY_OPS_PROD_KEY`).
2. **Local Security Config:** `.kumonosu/security.yaml` (never committed to version control).
3. **Missing Keys:**
   - During `kumonosu audit --verify-keys`: Emits lint warning `KEY_UNAVAILABLE`.
   - During `kumonosu show --decrypt`: Fails with Exit Code `3`.

---

## 2. Extension Architecture (Subprocess IPC)

Kumonosu uses a Git-style subprocess model for extensibility. Any executable named `kumonosu-<plugin>` located in `$PATH` or `.kumonosu/bin/` is recognized as an extension.

```text
Host: kumonosu search --rerank my-ai
                 │
                 │ JSON over stdin (kumonosu.cli/v1)
                 ▼
Subprocess: kumonosu-my-ai (Ollama / Python / Rust / Go)
                 │
                 │ JSON over stdout (kumonosu.cli/v1)
                 ▼
Host: Blends scores and prints final Top-K
```

### 2.1 Discovery, Selection and Trust

The operator explicitly selects a role and name. Core resolves the executable, reads its manifest and
only then invokes the role-specific protocol.

```text
                 requested role + name
       --with-enricher · --rerank · --scorer
       --git provider · codec · crypto · MCP read
                        │
                        ▼
              ┌────────────────────┐
              │ resolve name       │
              └─────────┬──────────┘
                        │
          ┌─────────────┴──────────────┐
          ▼                            ▼
┌───────────────────────────┐  ┌───────────────────────────┐
│ <bundle>/.kumonosu/bin/...   │  │ $PATH/kumonosu-<name>        │
│ checked first             │  │ checked second            │
└─────────────┬─────────────┘  └─────────────┬─────────────┘
              └───────────────┬──────────────┘
                              ▼
              kumonosu-<name> --describe --json
                              │
                              ▼
              ┌────────────────────────────┐
              │ core validates manifest    │
              │ kumonosu.extension/v1 + name  │
              │ declared roles/capabilities│
              └─────────────┬──────────────┘
                            ▼
              role-specific bounded subprocess IPC
              kumonosu.cli/v1 or kumonosu.source/v1
                            │
                            ▼
              validate response · timeout · size limits
```

| Boundary | Rule |
| --- | --- |
| Bundle-local vs `PATH` | `.kumonosu/bin` wins. Bundle contents are repository-controlled, so an untrusted bundle is untrusted code. |
| Manifest identity | `--describe --json` must return `kumonosu.extension/v1` with the resolved name. |
| Role selection | Core invokes only a declared role; a missing or unsupported role is an error. |
| Process | The extension is a local executable with operator privileges; core never uses shell interpolation. |
| IO | JSON over stdin/stdout is bounded by time, response size and stderr caps. Malformed output fails the operation. |
| Network | Core performs no implicit network call for an extension. Any hosted API use is the extension's explicit opt-in. |
| Secrets | Keys and credentials stay operator-managed and are not written into envelopes, logs or the registry. |
| Failure | Errors are bounded and reported; no partial graph write is committed. |

Bundle-local override is useful for development and project-specific tooling, but it is deliberately a
trust boundary: installing or opening an untrusted bundle can select bundle-local code when an
extension role is requested.

### 2.2 Standard Extension Protocol (`kumonosu.cli/v1`)

The request and response envelopes for enrichment, reranking, scoring, embeddings and project analysis
are owned by [Extension Subprocess IPC](../specs/extension-ipc.md) (§2.2 transport, §2.3 enrichment,
§2.4 project analysis). This document does not repeat them, so each envelope has one owner.

### 2.3 Extension Guarantees & Fallbacks

- Extensions must time out after 5 seconds by default unless `--timeout` is set.
- If an extension fails or exits non-zero, Kumonosu falls back to the deterministic core search score and logs a diagnostic warning to `stderr`.
- Extensions do not have write access to `.kumonosu/index.db`; all persistence is mediated strictly by Kumonosu core transactions.

### 2.4 External Crypto Providers

Privacy directives are executed by a crypto provider. The built-in `local` provider resolves keys
from environment variables and `.kumonosu/security.yaml` (see §1.3). Age, HashiCorp Vault and cloud KMS
are supported as external providers over the same subprocess IPC.

The authoritative provider contract (capabilities, encrypt/decrypt/hash/tokenize payloads, key
isolation, audit integration and failure behavior) lives in
[External Crypto Providers](../specs/external-crypto-providers.md).

The optional AI extension is specified separately: [Kumonosu AI Extension](../specs/kumonosu-ai-plugin.md).

## Related Documents

- [Privacy Directives](../specs/privacy-directives.md)
- [Extension Subprocess IPC](../specs/extension-ipc.md)
- [Storage & Sync](../specs/storage-and-sync.md)
- [External Crypto Providers](../specs/external-crypto-providers.md)
- [Kumonosu AI Extension](../specs/kumonosu-ai-plugin.md)
- [Keyword + Fuzzy Search](../specs/keyword-fuzzy-search.md)
- [Kumonosu Audit](../specs/kumonosu-audit.md)
- [MCP Server](../specs/mcp-server.md)
- [ROADMAP](../ROADMAP.md)
