# Release Checklist

This checklist records the release state. Tag and publish steps are owner actions.

# v0.15.1 (current pre-1.0 release)

## Complete

- [x] Tagged and pushed `v0.15.1` on `kumonosu` (`1732920`); includes Dependabot security update `golang.org/x/text` `0.14.0 -> 0.39.0` (`01558e6`), refreshed 3-sample 10k perf baseline, retired `KUMONOSU-B-SPACE-ZSTD-RATIO`, and stripped perf binary build.
- [ ] Release workflow triggered by tag push; verify draft release and artifacts once complete.

## 1.0 stability window

- [x] Window reset on **2026-12-31**, the date `v0.15.1` was tagged; every new minor or patch release resets the window.
- [x] Earliest possible `v1.0.0`: **2027-01-30**.
- [x] Confirmed defects declared since the window started: **none**.
- [ ] No `confirmed-defect` issue remains open on the evaluation date.
- [ ] 30 consecutive days completed without a defect or a new minor or patch release reset.

---

# v0.15.0 (previous pre-1.0 release)

## Complete

- [x] Tagged and pushed `v0.15.0` on `kumonosu` (`fdc4e55`); `kumonosu-git` remains at v0.12.0.
- [x] Built and smoke-tested local `darwin/arm64` binary `kumonosu/dist/kumonosu` reporting `v0.15.0`.
- [x] Implemented Tier 18 Knowledge UI integration (SQLite schema v16, scoping, sensitivity masking with `reveal`, heading-aware chunks, metadata-only `kumonosu_update` including `status`, `kumonosu_redact`, `kumonosu_delete`/`kumonosu_restore`, `kumonosu_audit_log`, `kumonosu_changes`, optional MCP `notifications/resources/updated`), wrapped `kumonosu_list`/`kumonosu_sources` MCP `structuredContent` as JSON objects (`items` / `sources`), and added canonical link docs + optional `links` parameter on `kumonosu_store`.

## 1.0 stability window

- [x] Window reset on **2026-12-31**, the date `v0.15.0` was tagged; every new minor or patch release resets the window.
- [x] Earliest possible `v1.0.0`: **2027-01-30**.
- [x] Confirmed defects declared since the window started: **none**.
- [ ] No `confirmed-defect` issue remains open on the evaluation date.
- [ ] 30 consecutive days completed without a defect or a new minor or patch release reset.

---

# v0.14.0 (previous pre-1.0 release)

## Complete

- [x] Tagged and pushed `v0.14.0` on `kumonosu` (`30fb71d`); `kumonosu-git` remains at v0.12.0.
- [x] Release workflow [50951739954](https://github.com/prulloac/kumonosu/actions/runs/50951739954) verified the repository, built six static archives plus checksums and build info, smoke-tested the artifacts and created a draft release.
- [x] Downloaded and verified all six archives against `kumonosu_0.14.0_checksums.txt`; the darwin/arm64 binary reports `kumonosu v0.14.0 (contract 1)` and the build info names commit `30fb71d` with Go `1.27.5`.
- [x] Published `kumonosu` v0.14.0 with generated release notes.
- [x] The 0.14 feature set adds mandatory SQLite-only persistence with the bounded read cache, stored knowledge writes and default single-bundle MCP writes with `--read-only`, default keyword+BM25+fuzzy hybrid search, the consolidated MCP tool surface (`kumonosu_graph`, `kumonosu://contract`, catalog resources), fsnotify watch delivery, `extensions new`, Wave 5 performance closures and the Go 1.27.5 security floor.
- [x] `kumonosu`, specs, roadmap, backlog and release notes describe the 0.14 set.

## Notes

- 0.14 is a **pre-1.0** release for `kumonosu`. `kumonosu.contract/v1` and `kumonosu.cli/v1` remain authoritative and may still evolve in place until 1.0.0.
- Breaking changes in 0.14: `--no-db`/`no_db`/`KUMONOSU_NO_DB` and the contract `NoDB` field are removed with explicit migration errors; every knowledge read/write and MCP server requires SQLite; default hybrid search now blends keyword 0.20 + normalized BM25 0.40 + fuzzy 0.40; MCP advertises the consolidated tool surface with legacy tools callable as aliases; single-bundle MCP servers expose `kumonosu_store` by default (`--read-only` opts out). Migration guidance is in `kumonosu/README.md`, `kumonosu/docs/` and the offline manual.
- `kumonosu-git` v0.12.0 requires `kumonosu >= 0.11.0` and remains the current git provider; `kumonosu-code` remains at v0.11.0, `kumonosu-ai` at v0.9.0, and `kumonosu-codec-lz4` and `kumonosu-image` at v0.8.0.
- Publishing remains manual; a tag push creates a draft release.
- Remaining 0.14 work: none. The next line is the 1.0 stability gate.

## 1.0 stability window

- [x] Window reset on **2026-12-21**, the date `v0.14.0` was published; every new minor or patch release resets the window.
- [x] Earliest possible `v1.0.0`: **2027-01-20**.
- [x] Confirmed defects declared since the window started: **none**.
- [ ] No `confirmed-defect` issue remains open on the evaluation date.
- [ ] 30 consecutive days completed without a defect or a new minor or patch release reset.

The rule and triage procedure are in
[1.0 Stability Gate and Issue Policy](specs/stability-gate.md).

# v0.13.0 (previous pre-1.0 release)

## Complete

- [x] Tagged and pushed `v0.13.0` on `kumonosu` (`2cae29a`); `kumonosu-git` remains at v0.12.0.
- [x] Release workflows built six static archives plus checksums and created a draft release.
- [x] Downloaded and verified the Linux `amd64` archive against the checksum file; the binary reports
  `kumonosu v0.13.0 (contract 1)` and the build info names commit `2cae29a`.
- [x] Published `kumonosu` v0.13.0 with generated release notes.
- [x] The 0.13 feature set adds the bundle-local trust gate, the runtime role-descriptor refactor,
  batched envelopes, bounded parallel invocations, per-type schemas, SARIF audit output, enrichment
  caching, the tokenizer role, `kumonosu mv` and the extension authoring guide.
- [x] `kumonosu`, specs, roadmap, backlog and release notes describe the 0.13 set.

## Notes

- 0.13 is a **pre-1.0** release for `kumonosu`. `kumonosu.contract/v1` and `kumonosu.cli/v1` remain
  authoritative and may still evolve in place until 1.0.0. All 0.13 contract changes are additive.
- `kumonosu-git` v0.12.0 requires `kumonosu >= 0.11.0`; it is tested with `kumonosu v0.13.0`. `kumonosu-code`
  remains at v0.11.0, `kumonosu-ai` at v0.9.0, and `kumonosu-codec-lz4` and `kumonosu-image` at v0.8.0.
- Publishing remains manual; a tag push only creates a draft release.
- Remaining 0.13 work: none. The next line is the 1.0 stability gate; watch event delivery, the
  extension scaffold command and stored knowledge writes are implemented on `main` for the next
  pre-1.0 line, and the remaining performance optimization program is post-1.0 work.

# v0.12.0 (previous pre-1.0 release)

## Complete

- [x] Tagged and pushed `v0.12.0`: `kumonosu` (`987eba6`) and `kumonosu-git` (`70e3777`).
- [x] Release workflows built six static archives plus checksums for both products and created draft
  releases.
- [x] Downloaded and verified the Linux `amd64` archive against each checksum file; the binaries report
  `kumonosu v0.12.0 (contract 1)` and `kumonosu-git v0.12.0 (kumonosu.extension/v1)`.
- [x] Published `kumonosu` v0.12.0 and `kumonosu-git` v0.12.0 with highlights naming the tested core version.
- [x] The 0.12 feature set adds search field filters, graph export formats, source snapshot diff
  (core contract, `kumonosu source diff` and the `kumonosu-git` provider), and the extension role table
  with conformance coverage for all seven roles.
- [x] `kumonosu`, specs, roadmap, backlog and release notes describe the 0.12 set.

## Notes

- 0.12 is a **pre-1.0** release for `kumonosu`. `kumonosu.contract/v1` and `kumonosu.cli/v1` remain
  authoritative and may still evolve in place until 1.0.0. All 0.12 contract changes are additive.
- `kumonosu-git` v0.12.0 adds the `diff` capability and requires `kumonosu >= 0.11.0`; it is tested with
  `kumonosu v0.12.0`. `kumonosu-code` remains at v0.11.0, `kumonosu-ai` at v0.9.0, and `kumonosu-codec-lz4` and
  `kumonosu-image` at v0.8.0.
- Publishing remains manual; a tag push only creates a draft release.
- The performance optimization program and watch event delivery are post-1.0 work.

# v0.11.0 (older pre-1.0 release)

## Complete

- [x] Tagged and pushed `v0.11.0`: `kumonosu` (`77e7b37`, retagged at HEAD), `kumonosu-git` (`2a9e2f7`),
  `kumonosu-code` (`863333b`) and `kumonosu-ai` `v0.9.0` (`0250319`). Main branches and `kumonosu-docs` were
  pushed with the tags.
- [x] Release workflows built six static archives plus checksums for each product and created draft
  releases.
- [x] Downloaded and verified the Linux `amd64` archive against each checksum file; the binaries report
  `kumonosu v0.11.0 (contract 1)`, `kumonosu-ai v0.9.0 (kumonosu.cli/v1)`, `kumonosu-git v0.11.0
  (kumonosu.extension/v1)` and `kumonosu-code v0.11.0 (kumonosu.extension/v1)`.
- [x] Published `kumonosu` v0.11.0, `kumonosu-ai` v0.9.0, `kumonosu-git` v0.11.0 and `kumonosu-code` v0.11.0 with
  highlights naming the tested core version.
- [x] The 0.11 feature set adds extension requirement enforcement for every role, the descriptor
  minimum for source and project roles, `kumonosu extensions check` with the codec round trip, the
  machine manifest for `kumonosu-ai`, and the generic extension output boundary follow-ups.
- [x] `kumonosu`, specs, roadmap, backlog and release notes describe the 0.11 set.

## Notes

- 0.11 is a **pre-1.0** release for `kumonosu`. `kumonosu.contract/v1` and `kumonosu.cli/v1` remain
  authoritative and may still evolve in place until 1.0.0.
- `kumonosu-codec-lz4` and `kumonosu-image` remain at v0.8.0; their `kumonosu >= 0.8.0` floors are satisfied by
  `kumonosu v0.11.0`, and `kumonosu-image` requires `kumonosu-ai >= 0.8.0`, satisfied by v0.9.0.
- Publishing remains manual; a tag push only creates a draft release.
- The next line is 0.12: role registry, trust gate, batching, parallel invocations, source snapshot
  diff, tokenizer, `kumonosu mv`, per-type schemas and the approved Tier 15 specs.
- The performance optimization program and watch event delivery are post-1.0 work.

# v0.10.1 (previous pre-1.0 release)

## Complete

- [x] Tagged and pushed `v0.10.1`: `kumonosu` (`8a555f4`).
- [x] Release workflow built six static archives plus checksums and created the draft release
  ([run 43544435209](https://github.com/prulloac/kumonosu/actions/runs/43544435209)).
- [x] Downloaded and verified all six assets against `kumonosu_0.10.1_checksums.txt`; the Linux `amd64`
  binary reports `kumonosu v0.10.1 (contract 1)` and advertises `inputSchema` on `tools/list`.
- [x] Published `v0.10.1`, installed it with `scripts/install.sh --version v0.10.1`, and reconnected
  the OpenCode MCP server with 10 tools.
- [x] `fix(mcp)` corrects tool descriptors to the MCP wire name `inputSchema`; includes the
  `kumonosu extensions list --short` addition from v0.10.0.

## Notes

- 0.10 is a **pre-1.0** release for `kumonosu`. `kumonosu.contract/v1` and `kumonosu.cli/v1` remain
  authoritative and may still evolve in place until 1.0.0.
- `kumonosu-git` remains at v0.9.0; other first-party members remain at v0.8.0. All are compatible with
  `kumonosu v0.10.1`.
- Publishing remains manual; a tag push only creates a draft release.
- The performance optimization program and watch event delivery are post-1.0 work.

# v0.10.0 (previous pre-1.0 release)

## Complete

- [x] Tagged and pushed `v0.10.0`: `kumonosu` (`5a959e0`).
- [x] Release workflow built six static archives plus checksums and created the draft release
  ([run 43542961187](https://github.com/prulloac/kumonosu/actions/runs/43542961187)).
- [x] Downloaded and verified all six assets against `kumonosu_0.10.0_checksums.txt`; the Linux `amd64`
  binary reports `kumonosu v0.10.0 (contract 1)` and exposes `extensions list --short`.
- [x] Published `v0.10.0` and installed it with `scripts/install.sh --version v0.10.0`.
- [x] The 0.10 feature set adds `kumonosu extensions list --short` for names-only output.
- [x] `kumonosu`, specs, roadmap and backlog describe the 0.10 extension-list addition.

## Notes

- 0.10 is a **pre-1.0** release for `kumonosu`. `kumonosu.contract/v1` and `kumonosu.cli/v1` remain
  authoritative and may still evolve in place until 1.0.0.
- `kumonosu-git` remains at v0.9.0; other first-party members remain at v0.8.0. All are compatible with
  `kumonosu v0.10.0`.
- Publishing remains manual; a tag push only creates a draft release.
- The performance optimization program and watch event delivery are post-1.0 work.

# v0.9.0 (previous pre-1.0 release)

## Complete

- [x] Tagged and pushed `v0.9.0`: `kumonosu` (`6e7b0f9`) and `kumonosu-git` (`d2d62e3`).
- [x] Release workflows built six static archives plus checksums for both products and created draft
  releases.
- [x] Downloaded and verified the Linux `amd64` assets and checksums: `kumonosu v0.9.0 (contract 1)` and
  `kumonosu-git v0.9.0 (kumonosu.extension/v1)`.
- [x] Published in order: `kumonosu`, then `kumonosu-git`.
- [x] The 0.9 feature set adds git sources: `kumonosu.source/v1`, stable commit-pinned snapshots, remote
  fetch with offline reuse, repository nodes, workspace/MCP provenance, limits and cache GC,
  submodule/LFS opt-ins, manifest projects/dependencies and opt-in commit history.
- [x] `kumonosu`, `kumonosu-git`, specs, roadmap and backlog describe the 0.9 git source set.
- [x] Other first-party members remain at v0.8.0; their `kumonosu >= 0.8.0` floors are satisfied by
  `kumonosu v0.9.0`.

## 1.0 stability window (historical at that release)

- [x] Window at that time was still based on **2026-11-10**, the date `v0.7.0` was published.
- [x] Earliest possible `v1.0.0` under the rule then in force: **2026-12-10**. The current
  release-reset rule and window are recorded in the v0.13.0 section above.
- [x] Confirmed defects declared since the window started: **none**.
- [ ] No `confirmed-defect` issue remains open on the evaluation date.
- [ ] 30 consecutive days completed without a defect reset.

The rule and triage procedure are in
[1.0 Stability Gate and Issue Policy](specs/stability-gate.md).

## Notes

- 0.9 is a **pre-1.0** release for `kumonosu` and `kumonosu-git`. `kumonosu.contract/v1` and `kumonosu.cli/v1`
  remain authoritative and may still evolve in place until 1.0.0.
- `kumonosu-git` is the first source-provider extension and works with `kumonosu v0.9.0`.
- Publishing remains manual; a tag push only creates a draft release.
- The performance optimization program and watch event delivery are post-1.0 work.

# v0.8.0 (previous pre-1.0 release)

## Complete

- [x] Product versioning moved to `0.8.0` for `kumonosu`, `kumonosu-ai`, `kumonosu-code`,
  `kumonosu-codec-lz4`, `kumonosu-image` and `kumonosu-skills`.
- [x] Version floors aligned: `kumonosu-image` requires `kumonosu >= 0.8.0` and `kumonosu-ai >= 0.8.0`;
  `kumonosu-ai` vision/embeddings require `kumonosu >= 0.8.0`; the agent skill targets `kumonosu >= 0.8.0`.
- [x] Tagged `v0.8.0` and pushed: `kumonosu-ai` (`5ef4b89`), `kumonosu-codec-lz4` (`af34cc4`),
  `kumonosu` (`077dc5d`), `kumonosu-code` (`fe28aec`), `kumonosu-image` (`bdd429e`),
  `kumonosu-skills` (`4708eb9`).
- [x] Release workflows built six static archives plus checksums for each Go product and created
  draft releases; every workflow passed, including the core artifact smoke matrix.
- [x] Published `v0.8.0` in order: `kumonosu-ai`, `kumonosu-codec-lz4`, `kumonosu`, `kumonosu-code`,
  `kumonosu-image`, then `kumonosu-skills`.
- [x] Downloaded and ran the Linux `amd64` binaries: `kumonosu`, `kumonosu-ai`, `kumonosu-code`,
  `kumonosu-codec-lz4` and `kumonosu-image` report `v0.8.0`.
- [x] The 0.8 feature set adds code knowledge: project analysis, eleven languages, code relations,
  optional symbols, external documents, `_code` raw export, ignore rules and resource limits.
- [x] Roadmap, backlog, specs, architecture, READMEs and compatibility metadata describe 0.8 and no
  longer present 0.7 as the current release.

## Notes

- 0.8 is a **pre-1.0** release. `kumonosu.contract/v1` and `kumonosu.cli/v1` remain authoritative and may
  still evolve in place until 1.0.0; after 1.0.0, breaking changes require a new contract major.
- `kumonosu-code` requires a `kumonosu` binary with project analysis (`>= 0.8.0`).
- `kumonosu-image` requires `kumonosu >= 0.8.0` and `kumonosu-ai >= 0.8.0`.
- Publishing remains manual; a tag push only creates a draft release.
- The performance optimization program and watch event delivery are post-1.0 work.

# v0.7.0 (previous pre-1.0 release)

## Complete

- [x] Product versioning moved to `0.7.0` for `kumonosu`, `kumonosu-ai`, `kumonosu-codec-lz4`,
  `kumonosu-image` and `kumonosu-skills`.
- [x] Version floors aligned: `kumonosu-image` requires `kumonosu >= 0.7.0` and `kumonosu-ai >= 0.7.0`;
  `kumonosu-ai` vision/embeddings require `kumonosu >= 0.7.0`; the agent skill targets `kumonosu >= 0.7.0`.
- [x] Removed the published `v1.0.0` releases and tags from all four Go product repositories.
- [x] Tagged `v0.7.0` and pushed: `kumonosu-ai` (`5d41d58`), `kumonosu-codec-lz4` (`185cc0b`),
  `kumonosu` (`a54f883`), `kumonosu-image` (`a5bf00f`), `kumonosu-skills` (`b18dcdb`).
- [x] Release workflows built six static archives plus checksums for each Go product and created
  draft releases; all four workflows passed.
- [x] Published `v0.7.0` in order: `kumonosu-ai`, `kumonosu-codec-lz4`, `kumonosu`, `kumonosu-image`.
- [x] Published the `kumonosu-skills` `v0.7.0` tag and release.
- [x] Downloaded and ran the Linux `amd64` binaries: `kumonosu` reports `v0.7.0`,
  `kumonosu-ai`, `kumonosu-codec-lz4` and `kumonosu-image` report `v0.7.0`.
- [x] The 0.7 feature set includes pluggable scoring, extension data, workspaces, blob assets,
  codec extensions, embeddings and semantic search.
- [x] Roadmap, backlog, specs, architecture, READMEs and installation docs describe 0.7 and no
  longer claim a 1.0 GA.

## 1.0 stability window (historical at that release)

- [x] Window at that time started on **2026-11-10**, the date `v0.7.0` was published.
- [x] Earliest possible `v1.0.0` under the rule then in force: **2026-12-10**. The current
  release-reset rule and window are recorded in the v0.13.0 section above.
- [x] Confirmed defects declared since the window started: **none**.
- [ ] No `confirmed-defect` issue remains open on the evaluation date.
- [ ] 30 consecutive days completed without a defect reset.

## Notes

- 0.7 is a **pre-1.0** release. `kumonosu.contract/v1` and `kumonosu.cli/v1` remain authoritative and may
  still evolve in place until 1.0.0; after 1.0.0, breaking changes require a new contract major.
- The removed `v1.0.0` releases are not part of the upgrade path; users must install `v0.7.0`
  explicitly.
- `kumonosu-image` requires `kumonosu >= 0.7.0` and `kumonosu-ai >= 0.7.0`.
- Publishing remains manual; a tag push only creates a draft release.
- The performance optimization program and watch event delivery are post-1.0 work.
