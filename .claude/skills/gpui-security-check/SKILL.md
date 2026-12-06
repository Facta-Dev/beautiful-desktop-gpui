---
name: "gpui-security-check"
description: "Runs the GPUI security checklist over a change or a release: deep links, dropped files, clipboard payloads, path containment, the OS keyring, shell invocation, the signed update manifest and the layer boundary, and reports the gaps with a file and a line."
division: security
---

# `<app>` GPUI security check skill

> Reusable workflow for checking the GPUI trust boundaries. An agent invokes
> this skill before a release or when a change touches an entry point; the
> skill supplies the checklist and the order, the agent supplies the reading
> of the code.

The output is a list of boundaries with a verdict each, so a clean result is
distinguishable from a boundary nobody looked at.

## When to Activate

Activate this skill when a change touches a trust boundary — a deep link
handler, a file drop, a clipboard paste, a URL the app opens, an update
feed — and before every release.

Do NOT activate this skill when:

- The change is a comment or documentation edit.
- The request is to implement a feature; run this after the feature lands.

## Core Principles

- **Every entry point is listed.** A boundary that is not on the list was
  not checked, and the report says so.
- **Untrusted means hostile.** A deep link, a dropped path, a clipboard
  payload and a server string are validated against an allowlist before
  anything acts on them.
- **Secrets live in the OS keyring.** A token never reaches a config file,
  a log line, a crash dump or a diagnostic bundle.
- **The layer boundary is a security boundary.** The domain crate imports
  no GPUI, no HTTP client, no database and no keyring.
- **A rejection is typed.** Validation failure is an error the app renders,
  never a panic and never a best-effort guess.

## Rules

- A deep link is checked against the shared route validator: the scheme and
  host are compared against an allowlist, every path segment matches the
  expected shape, and every id passes a format check.
- A deep link never triggers a state-changing action on its own.
- A dropped path is canonicalized and checked against the permitted root,
  its size is bounded and its type is validated before it is read.
- A shell invocation uses an argument array, never a command string.
- A credential is read from and written to the OS keyring through the
  `SecretStorePort`; a plaintext fallback is a degraded mode reported in
  `doctor`, not a silent write.
- The update manifest is verified against a pinned `VerifyingKey`, the
  artifact's SHA-256 digest and size are checked, and the version is
  compared monotonically before anything is applied.
- The `platform/` boundary holds: no `cfg(target_os)` outside
  `crates/platform/`, and no `unsafe` outside it without a `SAFETY`
  invariant.
- Every finding names a file and a line and states how the entry point is
  reached.

## Research References

| Claim | Source | Year | Link |
|-------|--------|------|------|
| The deep-link grammar and the validator | `PLAYBOOK_DESKTOP_GPUI.md` §8.2, Appendix C | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| The desktop threat model and the trust boundaries | `PLAYBOOK_DESKTOP_GPUI.md` §13.1 | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| Secrets live in the OS keyring, never in a file or a log | `PLAYBOOK_DESKTOP_GPUI.md` §9.2 | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| The signed update manifest is verified before an artifact is applied | `PLAYBOOK_DESKTOP_GPUI.md` §16.2, Appendix E | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| The `platform/` boundary and the safe-Rust policy | `PLAYBOOK_DESKTOP_GPUI.md` §1.2, §12, §13.2 | - | `PLAYBOOK_DESKTOP_GPUI.md` |

## Output Format

```
Boundaries:
  deep links         <OK | finding — file:line>
  dropped files      <OK | finding — file:line>
  clipboard          <OK | finding — file:line>
  server strings     <OK | finding — file:line>
  path containment   <OK | finding — file:line>
  shell invocation   <OK | finding — file:line>
  keyring secrets    <OK | finding — file:line>
  update manifest    <OK | finding — file:line>
  layer boundary     <OK | finding — file:line>
  platform boundary  <OK | finding — file:line>
Findings:
  [critical] <file>:<line> — <defect> — <how it is reached>
  [major]    <file>:<line> — ...
Not checked: <what was out of reach and why>
security-check: N findings — verdict: PASS | FIX FIRST
```
