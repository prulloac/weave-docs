---
type: Architecture Decision Record
title: "ADR 0023: Enable MCP Knowledge Writes by Default"
description: "Expose the inline knowledge write tool on MCP bundle servers by default, retaining single-bundle SQLite scope and adding an explicit read-only opt-out."
tags:
  - "architecture"
  - "mcp"
  - "write"
  - "security"
  - "cli"
status: accepted
---

# ADR 0023: Enable MCP Knowledge Writes by Default

## Context

Kumonosu MCP currently exposes ten read-only tools by default. The only write tool,
`kumonosu_store`, appears only when the server starts with `--allow-write`, and it
requires an explicit persistent `--db` and one bundle target. The owner has
decided that writing inline knowledge is a core agent workflow, not an opt-in
exception, and that MCP should expose the write tool by default.

Making writes default changes the trust boundary: a connected agent can create
or update inline SQLite documents without an extra startup flag. Writes remain
limited to inline documents in SQLite; they never edit Markdown files, and
workspace/multi-source write routing is still an unresolved target-selection
problem.

## Decision

1. **Write is on by default for a bundle MCP server.** A SQLite-backed
   `kumonosu mcp --bundle <path>` exposes `kumonosu_store` in `tools/list` and accepts
   calls to it without requiring `--allow-write`.
2. **The stored-knowledge contract is unchanged.** `kumonosu_store` still requires
   `content`, `type` and at least one `keyword`; optional fields, ID generation,
   collision rules, base-profile validation, inline SQLite storage and generation
   updates remain as specified in
   [Stored Knowledge](../../specs/stored-knowledge.md).
3. **Keep the single-bundle SQLite scope for this slice.** Workspace and
   multi-source servers remain read-only until a target-aware write contract
   selects a source and handles cross-source identity and permissions. A
   single-bundle server must use persistent SQLite as already required by
   [ADR 0021](0021-sqlite-sole-persistence-layer.md).
4. **Provide an explicit read-only opt-out.** A server flag (proposed
   `--read-only`) removes `kumonosu_store` from `tools/list` and returns the
   unknown-tool error when called. `--allow-write` is retained as a deprecated
   compatibility flag during the transition; its absence no longer disables
   writes.
5. **Do not weaken transport security for convenience.** Default writes make
   MCP authentication and local-only defaults more important. The existing
   token-init caveat must be addressed or clearly bounded before default write is
   advertised as safe on non-loopback transports; loopback/stdio remains the
   default deployment model.
6. **Document the behavior change.** Tool descriptions, MCP docs, security
   guidance, CLI help, contract tests and BDD scenarios must state that writes
   are enabled by default, how to opt out, and that writes affect SQLite only.

## Alternatives Considered

| Alternative | Decision |
| --- | --- |
| Keep `--allow-write` opt-in | Rejected by the owner: writing knowledge is part of the default agent workflow |
| Enable writes for workspace and multi-source servers too | Deferred: target selection, source ambiguity and per-source permissions need a separate contract |
| Remove the opt-out entirely | Rejected: an explicit read-only mode is a cheap safety boundary for restricted agents |
| Expose multiple file-write tools | Rejected: inline SQLite documents remain the safe knowledge write path; source files stay authoritative |
| Require a confirmation prompt per write | Rejected for now: MCP has no interactive confirmation channel; validation and auditability are the boundary |

## Consequences

**Positive**

- Agents can store inline knowledge without a special server flag.
- Read and write workflows share one persistent SQLite database and one
  validation/ID contract.
- A single `--read-only` switch gives operators a clear least-privilege mode.

**Negative / risks**

- Any connected agent can write inline documents by default; local transport
  and token security become more important.
- Existing clients/tests that expect `kumonosu_store` to be absent unless
  `--allow-write` is set must change.
- Workspace and multi-source writes remain a visible gap until their target
  contract is designed.
- Inline writes remain plaintext in SQLite and do not apply privacy directives;
  operators must understand the at-rest implications.

## Revisit criteria

Revisit the workspace/multi-source write policy when a target-aware write
contract is specified. Revisit default write if transport authentication cannot
provide an acceptable boundary for non-loopback deployments.

## Related Documents

- [MCP Default Write Access](../../specs/mcp-default-write.md)
- [Stored Knowledge](../../specs/stored-knowledge.md)
- [MCP Server](../../specs/mcp-server.md)
- [ADR 0021: SQLite as the Sole Persistence Layer](0021-sqlite-sole-persistence-layer.md)
- [ROADMAP](../../ROADMAP.md)
