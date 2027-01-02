---
type: specification
title: "1.0 Stability Gate and Issue Policy"
description: "Defines the 30-day defect-free and release-free window, the supported community issue types and the triage procedure that decides when Kumonosu may release 1.0.0."
tags:
  - "specification"
  - "release"
  - "stability"
  - "issues"
status: stable
generated:
  by: opencode/deepseek-v4.1-flash
---

# Specification: 1.0 Stability Gate and Issue Policy

## 1. Overview

Kumonosu is pre-1.0. 1.0.0 is a stability claim, not a feature release. This specification defines the
gate that opens it, the issue types the project accepts from the community, and the triage process
that turns a report into a confirmed defect or a closed report.

The gate is intentionally narrow: **one month on `main` without a declared defect and without a new
minor or patch release**.

## 2. Stability Gate

1.0.0 may be released only when both conditions hold:

1. At least **30 consecutive calendar days** have passed since the later of: the start of the current
   stability window, the most recent declared defect, or the most recent minor or patch release of a
   first-party product.
2. At the evaluation date there is **no open issue labeled `confirmed-defect`** in
   `prulloac/kumonosu` that was declared against `main` or the latest published release.

Rules:

- A **declared defect** is an issue to which a maintainer applies the `confirmed-defect` label. The
  label is the declaration; the report text alone is not.
- **Every new minor or patch release resets the window**, whether or not it contains a declared
  defect. The new window starts on the release's publication date. This applies to `kumonosu` and to
  first-party products such as `kumonosu-git`, `kumonosu-ai`, `kumonosu-code`, `kumonosu-codec-lz4`,
  `kumonosu-image` and `kumonosu-skills`.
- A `regression` is a declared defect and resets the window.
- A confirmed **security defect** resets the window even when it is tracked privately through a
  GitHub security advisory.
- Reports closed as `duplicate`, `invalid`, `wontfix`, `needs-repro` or `question` do not reset the
  window.
- A defect in a third-party extension, or in an extension repository's own code that Kumonosu does not
  ship, does not reset the window. Defects in first-party products (`kumonosu`, `kumonosu-ai`,
  `kumonosu-codec-lz4`, `kumonosu-image`, `kumonosu-skills`) do.
- Fixing a confirmed defect resets the window start to the date the fix lands on `main`; the
  evaluation date must then be at least 30 days later.
- Documentation-only changes and release metadata that do not publish a new minor or patch version do
  not reset the window by themselves.
- The window start and every reset are recorded in
  [release-checklist.md](../release-checklist.md) and on the pinned stability-gate issue in
  `prulloac/kumonosu`.

The current window starts on **2026-12-31**, the date `v0.15.0` was tagged. The earliest possible
1.0.0 date is therefore **2027-01-30**, provided no defect is declared and no new minor or patch
release follows.

## 3. Supported Issue Types

Only `prulloac/kumonosu` accepts issues. Every other Kumonosu repository has issues disabled and points
reporters here.

Accepted:

| Type | Definition | Template |
| --- | --- | --- |
| Defect | Reproducible mismatch with a specification, documented behavior or release claim | `bug_report.yml` |
| Regression | Behavior that worked in a published release and fails on `main` or a later release | `bug_report.yml` |
| Documentation defect | Wrong, missing or contradictory documentation in `kumonosu` or `kumonosu-docs` | `docs_defect.yml` |
| Packaging or install defect | Installer, archive, checksum or version-floor failure | `bug_report.yml` |
| Security defect | Vulnerability or privacy leak | Private advisory only |

Not accepted as issues:

- Usage and configuration questions; consult the README and `docs/`.
- Feature requests and roadmap proposals; these are owner decisions tracked in `kumonosu-docs`.
- Third-party extension bugs; report them to the extension maintainer.
- Reports without a reproducible command, bundle shape or environment.
- Duplicate reports.

## 4. Required Report Content

A defect report must include:

- Product and version (`kumonosu version --json`, or the extension `--version` output).
- Commit (`main`) or release tag under test.
- OS, architecture and install method (archive, installer or `go install`).
- Exact command and flags.
- Expected behavior and a link to the owning spec or documentation.
- Actual behavior, exit code and the relevant stderr.
- A minimal bundle or fixture shape; do not attach secrets or private content.

Reports missing this information receive `needs-repro` and may be closed after 14 days without a
response.

## 5. Triage Procedure

1. **Intake (0–3 business days).** A maintainer reads every new issue and applies one product label
   (`product/kumonosu`, `product/kumonosu-ai`, `product/kumonosu-code`, `product/kumonosu-codec-lz4`,
   `product/kumonosu-git`, `product/kumonosu-image`, `product/kumonosu-skills` or `product/kumonosu-docs`)
   plus `needs-repro` when content is missing.
2. **Reproduce (within 7 days).** The maintainer reproduces against `main` or the reported release.
   Success applies `confirmed-defect` and a severity label; failure with missing information keeps
   `needs-repro`.
3. **Classify.** Apply `regression`, `docs-defect`, `packaging`, or `security` as applicable.
4. **Close unsupported reports.** Apply `invalid`, `wontfix`, `question` or `duplicate` with a short
   explanation and a pointer to the accepted route.
5. **Fix.** A confirmed defect gets a failing test first, then a fix, then the full verification
   gate. The fixing PR references the issue.
6. **Declare the reset.** When the fix lands on `main`, record the date in the release checklist and
   the pinned stability-gate issue. The 30-day window restarts.
7. **Verify closure.** Close the issue only after the fix is on `main` and the report has a
   confirming test or release note.

Severity:

| Severity | Examples | Target |
| --- | --- | --- |
| `P1` | Data loss, privacy leak, security defect, install failure, regression | Fix before the next release; resets the window |
| `P2` | Wrong search/audit/export behavior with a workaround | Fix in the next release |
| `P3` | Documentation, diagnostics, cosmetic packaging | Batch with the next docs or release pass |

## 6. Repository Settings

- `prulloac/kumonosu` keeps issues enabled, with issue templates and a blank-issue ban.
- `prulloac/kumonosu-ai`, `prulloac/kumonosu-code`, `prulloac/kumonosu-codec-lz4`, `prulloac/kumonosu-git`,
  `prulloac/kumonosu-image`, `prulloac/kumonosu-skills` and `prulloac/kumonosu-docs` disable issues and
  keep a local `.github/ISSUE_TEMPLATE/config.yml` that links to the Kumonosu issue chooser.
- Security reports use GitHub private vulnerability reporting, never a public issue.

## 7. Acceptance Criteria

1. The 30-day rule, reset conditions and evaluation date are documented and unambiguous.
2. Supported and unsupported issue types are listed with required content.
3. Triage states, labels, timelines and severity targets are documented.
4. Only `prulloac/kumonosu` accepts issues; every other repository disables them and links here.
5. Issue templates collect the required report content.
6. The current window start is recorded in the release checklist and on a pinned issue.

## 8. Related Documents

- [Roadmap](../ROADMAP.md)
- [Release checklist](../release-checklist.md)
- [Release readiness](release-readiness.md)
- [Stability gate behavior scenarios](https://github.com/prulloac/kumonosu/blob/main/docs/bdd/stability-gate.md)
- [ADR 0009](../architecture/adr/0009-product-versioning-0.7-pre-1.0.md)
- [Contributing](https://github.com/prulloac/kumonosu/blob/main/CONTRIBUTING.md)
