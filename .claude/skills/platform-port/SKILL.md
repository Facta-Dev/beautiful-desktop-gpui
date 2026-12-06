---
name: "platform-port"
description: "Ports an OS-specific capability into <app>'s crates/platform: a new keyring backend, app paths, single-instance lock or notification, with the portable trait, the per-OS implementation and the boundary check."
division: security
---

# `<app>` platform-port skill

> Reusable workflow for adding an operating-system capability to `<app>`
> without leaking it into the portable layers. An agent invokes this skill;
> the requester supplies the capability, the skill supplies the trait, the
> per-OS implementation and the boundary check.

## When to Activate

Activate this skill when the request needs a decision only the operating
system can make: the credential store, the application data directory, the
single-instance lock, the system tray, the notification centre, the file
dialog, the deep-link handler, or an OS-version behaviour.

Do NOT activate this skill when:

- The behaviour is portable and the standard library or an already-installed
  crate provides it.
- The request is to change what the app does rather than where the OS is
  consulted.
- The capability is already behind a trait in `crates/platform/` — extend
  that trait instead of adding a second one.

## Core Principles

- **One trait, N implementations.** The portable code calls a stable trait
  in `crates/platform/`; each OS provides its own implementation of it. The
  application never learns which OS it runs on.
- **`#[cfg(target_os = ...)]` only in `crates/platform/`.** No OS header,
  no platform branch, no platform-specific type outside that crate — the
  architecture test enforces it.
- **Fail closed.** When a capability is unavailable (no keyring daemon, no
  notification centre), the implementation reports the failure to the
  caller instead of silently degrading to something unsafe.
- **Secrets stay in the OS.** The trait handles a credential; it never
  returns it in plain text to a layer that would log it, and never writes it
  to a config file or to a diagnostic bundle.
- **One new behaviour at a time.** A port is small: trait, one
  implementation, one test, then the next OS.

## Rules

- No fabricated platform API: verify the call against the pinned crate
  version and the target OS documentation before using it; if it cannot be
  verified here, say so in the report.
- No OS header outside `crates/platform/`, and no `cfg(target_os)` branch in
  a use case, in the ui-kit or in the composition root.
- The new trait is documented with its failure modes and its thread
  affinity, and it never blocks the foreground thread.
- A credential is never logged, never stored in a config file, never
  included in an error message, and never written to a crash dump.
- Every implementation has a test: the trait against the fakes, the
  implementation behind the platform abstraction with whatever the OS allows
  in CI.
- The architecture suite is run after the change and reported.

## Research References

| Claim | Source | Year | Link |
|-------|--------|------|------|
| The platform crate is the only place allowed to branch on the operating system | `PLAYBOOK_DESKTOP_GPUI.md` §1.2, §12 | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| The layer law is asserted by an executable test over the source tree | `crates/core_application/tests/architecture.rs` | - | `crates/core_application/tests/architecture.rs` |
| A keyring backend is the portable location API for a credential | `keyring` crate documentation | 2026 | https://docs.rs/keyring |
| Secrets belong in the OS credential store, never in the repository | `PLAYBOOK_DESKTOP_GPUI.md` §9.2 | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| The per-OS adapter layout | `crates/platform/` | - | `crates/platform/` |

## Output Format

```
Capability: <what the OS must provide>
Trait: <path> — <method signatures> — failure modes: <list>
Implementations:
  <os>  <path> — <mechanism> — verified: <how, or "not verifiable here">
Wiring: <what the composition root or the slice now constructs>
Boundary check: <cfg(target_os) / OS headers found outside crates/platform -> none>
Secret handling: <where the credential lives, and where it never goes>
Gates:
  cargo clippy --workspace --all-targets --all-features -- -D warnings -> <result>
  cargo test --workspace -> <result>
Open: <the next OS, if any>
```
