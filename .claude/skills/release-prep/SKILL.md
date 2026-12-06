---
name: "release-prep"
description: "Prepares a <app> GPUI desktop release: bumps the workspace version, updates the changelog and the packaging metadata, runs the full gate ladder and states what remains for the human to tag, sign and publish."
division: core
---

# `<app>` release-prep skill

> Reusable workflow for cutting a release of the `<app>` desktop app. An
> agent invokes this skill; the skill supplies the checklist, the version
> bump and the gate ladder. Tagging, signing and publishing stay with the
> human.

## When to Activate

Activate this skill when the request is to cut or prepare a release: a
version bump, a release branch, a changelog entry, an artifact that CI must
build and sign.

Do NOT activate this skill when:

- The request is a code change without a release (implement it).
- The request is to file an issue (use `spec`) or to plan a large change (use
  `plan`).

## Core Principles

- **The version has one source.** `DESKTOP_VERSION` in
  `Cargo.toml` is the truth; the packaging metadata, the
  `about` dialog and the changelog all read from it, so they cannot disagree.
- **The gates decide, not the calendar.** A release is prepared only when the
  whole ladder is green: `cargo fmt`, `cargo clippy`, `cargo test`, the
  lint pack, and the cross-OS build matrix.
- **The artifact is built by CI, on a signed tag.** The agent prepares the
  commit and the release notes; it does not tag, sign or publish.
- **The notes describe behaviour, not commits.** One line per user-visible
  change, plus the migration notes when the storage schema moved.
- **Nothing secret travels.** No token, key or private URL appears in the
  release notes, the changelog or the artifact.

## Rules

- Never tag, push, sign or publish from an agent session: the human does
  that. The agent stops at a green tree and a prepared commit.
- Never bump the version in one file only: check the packaging metadata and
  the `about` text for a duplicated version string.
- A storage schema change requires the migration note in the changelog and
  the version bump in the `sqlite_store.rs` migration list — the two travel
  together.
- The changelog entry lists what a user can see, not which commits landed.
- The full gate ladder is run and its real output reported; a skipped gate is
  reported as skipped, never as green.
- The release notes are written from the diff and the issue list, never from
  memory.

## Research References

| Claim | Source | Year | Link |
|-------|--------|------|------|
| The version lives in a single workspace manifest | `Cargo.toml` | - | `Cargo.toml` |
| The release checklist and the packaging matrix | `PLAYBOOK_DESKTOP_GPUI.md` §14, §16 | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| The gate ladder that must be green before a release | `PLAYBOOK_TESTS.md` | - | `PLAYBOOK_TESTS.md` |
| A committed `Cargo.lock` with `--locked` makes the release reproducible | Cargo documentation | 2025 | https://doc.rust-lang.org/cargo/commands/cargo-build.html |
| Migrations are forward-only and numbered | `crates/services/src/sqlite_store.rs` | - | `crates/services/src/sqlite_store.rs` |

## Output Format

```
Release prepared for: <app> <old version> → <new version>
Version bump: Cargo.toml → <old> → <new>
Changelog: <path> — <entries>
Schema version: <unchanged | N+1 — migration note included>
Gates:
  cargo fmt --all -- --check → <result>
  cargo clippy --workspace --all-targets --all-features -- -D warnings → <result>
  cargo test --workspace → <result>
  python3 lints/engine.py crates/ → <result>
  cargo build --release --target x86_64-pc-windows-msvc → <result>
Release notes:
  - <user-visible change>
Ready for the human: commit, tag, sign, publish
Not done: <anything the human must complete>
```
