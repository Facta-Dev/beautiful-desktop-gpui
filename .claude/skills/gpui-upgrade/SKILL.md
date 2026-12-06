---
name: "gpui-upgrade"
description: "Runs the GPUI version upgrade gate: pins the exact gpui version, checks the breaking-change surface against the current code, rebuilds all three OS targets, and writes the ADR the bump requires before the lockfile moves."
division: core
---

# `<app>` GPUI upgrade skill

> Reusable workflow for moving a pinned `gpui` version. An agent invokes
> this skill; the requester supplies the target version, the skill supplies
> the breaking-change audit, the rebuild matrix and the ADR.

GPUI is pre-1.0. Its API changes between releases, so a version bump is
never a one-line `Cargo.toml` edit: it is an audit of what moved, a decision
recorded, and a proof on every supported OS.

## When to Activate

Activate this skill when the pinned `gpui` version has to move: an upstream
release is available, a security advisory lands, or a feature needs an API
the current pin does not have.

Do NOT activate this skill when:

- The request is to bump an unrelated crate — that is ordinary maintenance.
- The application has no `gpui` dependency yet — pin a version first.
- The request is to work around a missing API — that is an upgrade, and
  the workaround hides it.

## Core Principles

- **The pin is exact.** The `gpui` version is pinned in `Cargo.toml` and
  committed in `Cargo.lock`; a range, a branch and a `*` are all forbidden.
- **The API surface is audited before the bump.** The three-parameter
  `render`, `Application::new().run(...)`, `gpui::div()`, the trait imports
  and the headless test harness are the known moving parts; each is checked
  against the code that uses it.
- **GPUI stays behind a boundary.** The application calls its own
  `ui_kit` and `gpui_app` abstractions, so a bump touches one crate rather
  than the whole workspace.
- **The rebuild proves all three OSes.** Linux (X11 and Wayland), macOS and
  Windows, on every supported architecture, from the committed lockfile.
- **The decision is recorded.** A version bump gets an ADR with the old
  version, the new version, the breaking changes encountered and the
  revisit trigger.

## Rules

- Never bump the version as a side effect of an unrelated fix; a bump is
  its own change with its own ADR.
- The lockfile is updated with `--locked`-compatible resolution and
  committed; a `Cargo.lock` that drifts in CI is a broken release.
- Every breaking change encountered is fixed in the source, never worked
  around by pinning an older patch release of another crate.
- The three-OS rebuild is run and its real output reported; a platform that
  was not built is reported as not built, never as passing.
- The changelog records the bump with the old and new version.

## Research References

| Claim | Source | Year | Link |
|-------|--------|------|------|
| GPUI is pre-1.0 and its API churns between releases; pin an exact version | `PLAYBOOK_DESKTOP_GPUI.md` §1.1 | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| The upgrade gate is a required step of every version move | `PLAYBOOK_DESKTOP_GPUI.md` §1.1, ADR-0001 | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| OS maturity is asymmetric, so parity is never assumed | `PLAYBOOK_DESKTOP_GPUI.md` §1.1, §3.1 | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| The cross-OS build matrix the bump must pass | `PLAYBOOK_DESKTOP_GPUI.md` §18.1, Appendix F | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| The GPUI crate API the audit checks against | GPUI documentation | 2026 | https://docs.rs/gpui |

## Output Format

```
Bump: gpui <old version> -> <new version>
Breaking changes found:
  - <gpui API> — <what moved> — <files affected> — <the fix>
Audit:
  render signature       <unchanged | changed — sites updated>
  Application::new().run <unchanged | changed — sites updated>
  gpui::div()             <unchanged | changed — sites updated>
  headless test harness   <unchanged | changed — sites updated>
Rebuild:
  linux-x86_64   <result>
  linux-aarch64  <result>
  macos-arm64    <result>
  macos-x86_64   <result>
  windows-msvc   <result>
Lockfile: committed | not committed
ADR: docs/adr/<slug>.md — <written | not needed — why>
```
