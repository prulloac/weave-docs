---
type: specification
title: "Watch Mode Specification"
description: "0.7 filesystem watch mode for incremental sync and live MCP reload."
tags:
  - "specification"
  - "watch"
  - "sync"
  - "v1"
generated:
  by: opencode/deepseek-v4.1-flash
  at: "2026-10-27T00:00:00Z"
status: stable
---

# Specification: Watch Mode

## 1. Overview

Watch mode keeps a 0.7 persistent index current while files change. It is built on the incremental
sync engine and is used by both `kumonosu sync --watch` and `kumonosu mcp --watch`.

```sh
kumonosu sync <path> --watch --db <file> [--events] [--json]
kumonosu mcp --bundle <path> --db .kumonosu/index.db --watch
```

## 2. Goals and Non-Goals

### Goals

- React to create, modify, rename and delete events.
- Reuse hash-based incremental sync rather than full reindexing.
- Coalesce bursts of filesystem events.
- Keep serving queries during reindex.
- Expose failures without stopping the process.

### Non-Goals

- Distributed sync.
- Watching remote filesystems.
- Editing files.
- Guaranteeing sub-second propagation.
- Running without a persistent SQLite index.
- Adding a `--fail-fast` flag or a database-backoff retry policy; both remain a separate future
  follow-up outside this slice.

## 3. Process Contract

- `--watch` requires an explicit `--db` path and an already indexed bundle. An unindexed bundle
  returns `BUNDLE_NOT_INDEXED`; run `kumonosu ingest` first.
- Initial sync runs before watching.
- The process stays alive until SIGINT/SIGTERM.
- Reindex operations are serialized.
- Queries read the last committed snapshot; sync uses transactions.
- MCP tools and resources read the persistent bundle per request, so a successful watch sync is
  immediately visible without restarting the server.
- `--json` with `--watch` emits one initial sync result and JSONL status events on stdout only if
  `--events` is set; default diagnostics go to stderr.
- This slice adds no watch flags and changes no exit-code mapping or CLI envelope.

## 4. Event Handling

### 4.1 Backend selection and fallback

- The primary backend is a recursive filesystem event watch using `github.com/fsnotify/fsnotify`.
  It is selected when the platform and filesystem support watching the bundle root and recursive
  watch registration succeeds.
- Polling with SHA-256 snapshots remains the fallback. It is used when the event backend is
  unavailable or unsupported at startup, when recursive watch registration fails, or when the event
  backend fails at runtime.
- Poll interval defaults to 500 ms; tests use a shorter interval. The interval is also the upper
  bound for event coalescing and for retrying a failed snapshot or sync reconciliation.
- Backend selection is automatic. Both backends use the same ignore rules, eligible-file rules,
  snapshot format, sync semantics, output, and exit behavior.
- A fallback writes one warning to stderr using the command's existing watch diagnostic style
  (`kumonosu sync: watch: ...` or `kumonosu mcp: watch: ...`) and continues running in polling mode for
  the remainder of the process. It does not exit nonzero, does not print a JSON error envelope, and
  still exits `0` on SIGINT/SIGTERM.
- A runtime event-backend error is surfaced the same way: report a warning to stderr. If the
  recursive watch can still be maintained, schedule a full snapshot reconciliation; if it cannot,
  degrade to polling as above.
- The event backend only wakes reconciliation; it never applies per-event database mutations. Both
  backends reconcile the same full SHA-256 snapshot, so for the same filesystem tree they produce
  the same stored index.
- The slice adds one pure-Go dependency, `github.com/fsnotify/fsnotify`. It makes no network calls
  and keeps static `CGO_ENABLED=0` builds working.

### 4.2 Watched paths and ignore rules

- Watch the bundle root recursively, including every existing non-ignored subdirectory.
- When a directory is created or renamed into the watched tree and is not ignored, register
  recursive watches for it and its existing descendants, then schedule a reconciliation so files
  already inside it are not missed. Directory removal drops its watches and lets the next sync prune
  the affected documents.
- Ignore `.git`, `node_modules`, `.kumonosu`, other dot-directories and dot-files, editor swap files and
  files ending in `~`, `.tmp` or `.swp`.
- Markdown files and files matching the bundle's stored asset filter participate in snapshots and
  sync; other files never trigger a sync. A bundle without an asset filter watches Markdown only.
- Ignored paths never receive watches and never trigger a sync. Files outside the bundle root are
  ignored.

### 4.3 Event delivery, coalescing and snapshots

- Install watches and take the baseline snapshot before the initial sync. Changes during startup or
  the initial sync are queued and detected by the follow-up snapshot after the initial sync
  completes; they are not folded into the baseline or lost.
- Each reconciliation takes a fresh eligible-file SHA-256 snapshot and syncs only when it differs
  from the last successfully synced snapshot.
- Coalesce bursts: relevant events within the coalescing window collapse into one pending
  reconciliation, and events arriving while a sync is running mark a follow-up reconciliation.
  After a sync completes, take a fresh snapshot and schedule at most one follow-up sync if it still
  differs. Raw filesystem events never map one-to-one to syncs or output lines.
- Events are hints, not deltas. Ignore event type details and reconcile by snapshot difference so a
  missed, duplicated or reordered event cannot leave the index divergent from the filesystem.
- An event-backend overflow or exhausted internal pending-event buffer must not lose changes.
  Coalesce pending work to a single dirty state, take a fresh full snapshot and sync if it differs,
  and write a warning to stderr. If the backend cannot recover or overflow repeats, keep the index
  current by switching to polling fallback.

### 4.4 Create, modify, atomic save, rename and delete

- Create and modify of an eligible file add or update its document on the next reconciliation.
- Editor atomic saves (write a temporary file, then rename it over the target) are treated as a
  modification of the destination path. The ignored temporary file never triggers a sync, and the
  destination keeps its last good document version until the replacement sync commits.
- Rename of an eligible file or directory is reconciled as delete plus create: the old path's
  document is pruned, the new path's document is added, and no rename identity is preserved.
- Delete removes the document and cascades edges on the next reconciliation.
- Transient editor sequences that briefly remove a path are reconciled by snapshot difference; a
  later event restores the path.

## 5. Sync Semantics

Watch mode delegates to the 0.7 sync workflow:

1. Hash changed files with SHA-256.
2. Skip unchanged hashes.
3. Re-parse changed files.
4. Replace outgoing edges.
5. Reconcile dangling incoming edges.
6. Update FTS5 rows.
7. Commit in one transaction.
8. Emit a sync summary.

If a parse fails for a changed file, keep the previous committed document version and report the
error; do not remove the last good content or infer deletion from the parse failure. A later
successful parse replaces the retained version.

## 6. Error Handling

- Event backend unavailable at startup or failing at runtime: report a warning to stderr and
  continue in polling fallback; the process does not exit.
- Event overflow or backpressure: report a warning to stderr, force full snapshot reconciliation and
  degrade to polling fallback if the backend remains unhealthy; the process does not exit.
- Snapshot read failure: report through `OnError` and keep running. Event mode retries after the
  configured interval or on the next relevant event; polling mode retries on the next tick.
- Sync failure, including a locked or busy database: report through `OnError`, retain the last good
  index, and retry on the next relevant event or after the configured interval. No exponential
  database-backoff policy is part of this slice.
- Parse error: sync keeps the previous committed document version, reports the error, and continues
  watching.
- Shutdown: stop accepting events, wait for any in-flight sync to finish atomically (commit with its
  summary emitted, or roll back on error), release watches, and let the caller close the database.
  `Run` returns `nil`; `kumonosu sync --watch` exits `0` on SIGINT/SIGTERM.
- `--fail-fast` and database-backoff retries remain a separate future follow-up and are not
  delivered by this slice.

## 7. Output

Initial sync result is passed to `OnSync` as a `contractv1.SyncReport`:

```json
{"db":"/home/u/.kumonosu/index.db","bundle":"/notes","mode":"strict","documents":3,"added":0,"updated":0,"removed":0,"skipped":3,"warnings":0,"errors":0}
```

With `--json --events`, one initial `kumonosu.cli/v1` success envelope is printed, then JSONL events:

```json
{"event":"sync","at":"2026-10-30T12:00:00Z","added":1,"updated":2,"removed":0,"errors":0}
```

The event type is `contractv1.WatchEvent`, validated by `watch-event.schema.json`; the golden is
`contract/v1/golden/watch/sync-event.json`.

Without `--events`, later syncs are silent in JSON mode. Human mode prints one summary per sync.
Backend fallback warnings, overflow warnings and `OnError` diagnostics go to stderr in both human
and JSON modes and are never written to stdout; they do not produce `kumonosu.cli/v1` error envelopes
or watch events. `--fail-fast` is not added in this slice; it remains a separate future follow-up.
`kumonosu mcp --watch` writes watch diagnostics to stderr.

## 8. Testing

- Initial sync runs before watching in event-driven mode and polling fallback.
- A change during startup or the initial sync is not lost.
- Create, modify and delete propagate through the event backend.
- New subdirectories created after startup are watched recursively and later edits inside them sync.
- Rename is delete plus create; atomic save via temporary file and rename updates the destination
  and never syncs the temporary file.
- Parse-error retention: a malformed edit reports an error, keeps the previous document version
  queryable, and a later valid edit updates it.
- Burst edits are coalesced into a bounded number of syncs and reach a consistent final snapshot.
- Ignored directories, dot-files, swap files, temporary files and non-eligible files never trigger a
  sync or register watches.
- Event overflow and runtime event-backend errors force reconciliation, warn on stderr and keep the
  index current; repeated failure or an unavailable backend falls back to polling with one warning.
- Polling fallback runs the update, delete, burst, ignore and shutdown checks with valid JSON stdout
  and clean exit `0`.
- Clean shutdown during an in-flight sync waits for the sync to finish atomically, releases watches,
  returns `nil`, and exits `0` from the CLI.
- MCP reload visibility and concurrent queries during reindex.
- Unindexed bundle rejection and unchanged `--watch` flag validation.
- Race suite.

## 9. Acceptance Criteria

- The index reflects create, modify, rename, delete, atomic saves and new subdirectories without a
  restart or full reindex.
- Event-driven and polling paths produce the same final index for the same filesystem tree, and
  unchanged snapshots do not trigger syncs.
- Burst edits are coalesced; event overflow or backpressure never loses changes.
- When the event backend is unavailable or fails, the watcher warns on stderr, falls back to
  polling, keeps running and still exits `0` cleanly on SIGINT/SIGTERM.
- No document is lost on transient parse errors; the last good version stays available.
- Queries remain consistent with committed snapshots.
- Shutdown is clean, including when a sync is in flight.
- Ignored directories, temporary files and non-eligible files never trigger sync.
- `--watch` refuses to run without persistent storage, and the `kumonosu sync --watch` /
  `kumonosu mcp --watch` flags, JSON stdout contract and exit codes are unchanged.

## Related Documents

- [Storage & Sync](storage-and-sync.md)
- [MCP Server](mcp-server.md)
- [Permissive Ingestion](permissive-ingestion.md)
- [ROADMAP](../ROADMAP.md)
