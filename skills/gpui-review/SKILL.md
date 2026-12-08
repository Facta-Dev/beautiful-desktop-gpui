---
name: gpui-review
description: >-
  Review a GPUI desktop application written in Rust — a view, a ViewModel, a
  use case, a platform adapter, an updater, a keyring call, or a diff — and
  produce a prioritized report where every finding cites the file:line, the
  playbook rule it breaks, and the smallest fix. Use this skill whenever
  the user asks to review, audit, critique, or "find problems in" a GPUI app,
  a Rust desktop app, an Electron or Qt app being ported to GPUI, or a PR
  touching a GPUI crate. Trigger on review, audit, code review, PR review,
  "what is wrong with this app", "check this ViewModel", "review this render
  function", or a pasted GPUI source file. Layer and threading contracts
  always rank first.
---

# GPUI review

> Playbook set: start with [`PLAYBOOK_MASTER.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER.md) —
> the catalog, precedence and cross-playbook invariants — then
> [`PLAYBOOK_DESKTOP_GPUI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DESKTOP_GPUI.md). This skill is the runnable companion of that
> contract.

A review is a prioritized list of findings, not a rewrite. Read the whole
change first. Every finding has four parts: **location** (file and line),
**severity**, **the rule it breaks** (named or quoted), and **the smallest
fix**. If you cannot cite a rule or a user-visible consequence, it is not a
finding; it is a preference for the Notes section, if anywhere.

## Deterministic pre-pass (Open Code Review)

Before walking the checklist, let `ocr` decide *what* to review and seed the
rule set:

1. `ocr delegate preview --format json` lists the reviewable files, the
   excluded files and the reason; review every reviewable file.
2. `ocr delegate rule --format json <path...>` returns the base rule group per
   language; treat it as the minimum bar under this skill's categories.
3. For a deeper pass, `ocr review --audience agent --format json --model <tier>`
   runs OCR's native pipeline over the same diff; fold its critical/high
   findings into the verdict.

Delegation is LLM-free. Native review reuses the Claude Code endpoint when
`ANTHROPIC_BASE_URL` and `ANTHROPIC_AUTH_TOKEN` are set, and takes the model
from `--model`. If `ocr` is not on `PATH`, note it and continue with the
checklist. A critical/high finding from either mode is a BLOCK.

## 1. Report shape

```text
## Verdict
<one paragraph: what this change does, whether it is safe to ship, and the
single most important thing to fix>

## Must fix
1. <file>:<line> — <finding>. Rule: <rule or contract>. Fix: <smallest fix>.

## Should fix
...

## Notes
...

## Waived gates
...
```

- **Must fix** blocks merge or release: a blocked UI thread, a re-entrant
  entity mutation, a domain crate that imports the framework, a token in a
  log, an unsigned update, a deep link that reaches the filesystem.
- **Should fix** is worth doing in this change or the next: a missing
  `UiStatus` arm, an unbounded list, a missing cross-OS test.
- **Notes** is optional. Do not pad the report to look thorough.

## 2. Categories, in ranking order

### Layer and threading contracts (always Must fix, ranked first)

A broken layer or threading contract is a Must fix even when the app works.
Check:

- `core_domain` or `core_application` importing `gpui`, `wgpu`, `reqwest`,
  `tokio`, `rusqlite`/`sqlx` or `keyring` (§5.1, §5.2, rule
  `layer-boundary`).
- A view module importing `rusqlite`, `sqlx` or `reqwest` — the screen is
  talking to the database or the API instead of calling a use case
  (§5.2, rule `layer-boundary`).
- Blocking I/O — `std::fs`, a blocking HTTP call, `thread::sleep` — on the
  foreground thread, outside `cx.background_spawn` (§4.2, rule
  `foreground-thread-blocking`).
- I/O or SQL inside `impl Render` (§4.1, rule `blocking-io-in-ui-thread`).
- A strong `Entity<T>` captured by a background task where a
  `WeakEntity<T>` belongs (§4.1, rule `entity-lease-misuse`).
- An entity mutated re-entrantly inside its own update closure, or a borrow
  held across an `.await` (§4.1, rule `entity-lease-misuse`).
- A `Subscription` or a `CancellationToken` that is never stored or never
  cancelled, so a task keeps updating a closed view (§4.2, §21 item 3).
- `#[cfg(target_os = ...)]` or an OS API outside `platform/` (§1.2, §12,
  rule `platform-adapter-leak`).

Name the violated rule and quote it; the fix is to move the code to the
layer or the executor that owns it.

### State and view contracts

- A `UiStatus` enum missing `Forbidden`, `NotFound`, `Offline` or
  `PolicyBlocked`, so the view cannot render a state it will reach (§5.3,
  Appendix B, rule `ui-status-complete`).
- A view that computes a permission decision, a retry backoff, an outbox
  enqueue or an API URL instead of dispatching a command (§5.3).
- A business rule written in a view rather than in the domain (§5.3,
  §21 item 1).
- An unvirtualized list or log view over thousands of rows (§3.2, §21 item 4).
- A raw key-code `if/else` chain instead of a typed action bound in a
  keymap (§4.1).
- A screen with no empty state, so a legitimately empty list renders as a
  broken panel (§5.3).

### Security

- A secret in a config file, a log field, a crash dump, a telemetry event
  or a `bug-report` bundle (§9.2, §13.1, rule `secrets-outside-keychain`).
- A plaintext fallback when the OS keyring is unavailable, instead of a
  `doctor` diagnostic (§9.2).
- A deep link accepted on any scheme, with no segment allowlist and no id
  format check (§8.2, Appendix C, rule `deep-link-validation`).
- A second launch that opens another window instead of forwarding its URI to
  the running instance (§8.2, §11.2, rule `single-instance-enforcement`).
- A user-supplied path used without `canonicalize()` and a `starts_with()`
  containment check (§13.1).
- A subprocess spawned with a shell string instead of an argument array
  (§13.1, §21 item 7).
- A client-side permission check presented as access control (§13.1,
  §21 item 5).
- `unsafe` outside `platform/`, or an `unsafe` block with no `// SAFETY:`
  invariant; a GPU handle allocated with no drop path (§13.2, §15.2, rule
  `unsafe-gpu-resource-leak`).
- A `.unwrap()`, `.expect()` or `panic!` in a production path (§13.2, §21,
  rule `no-panic-production`).
- An update applied without the Ed25519 signature check, the SHA-256 digest
  check and the version comparison, or a downgrade that is not rejected
  (§16.2, Appendix E, rule `unsigned-update-manifest`).

### Platform and packaging

- A hard-coded path, a POSIX-only assumption, a missing Wayland or X11
  branch (§12.2, §21 item 10).
- An in-place overwrite of a running Windows `.exe` instead of a staged swap
  (§12.3).
- An unsigned artifact, a missing notarization, a missing SBOM (§16.1,
  §22.2).
- A `gpui` version that is not pinned, or a bump with no compatibility gate
  (§1.1, §21 item 12).

### Tests

- No ViewModel or use-case test for a state transition that was added.
- No contract test for a changed schema, route or error mapping (§17.1).
- No E2E run on Linux under both X11 and Wayland, or none on Windows
  (§17.1).
- A perf budget that is measured but not asserted (§3.2).
- A test that asserts implementation details instead of behavior.

## 3. Waived gates

If the diff deletes or weakens a lint, a test, a type, a state arm or a
safety check, flag the deletion itself, loudly — even when the new code
looks fine. Look for:

- A removed `#[allow(...)]` **or a new one without a description**; a
  `clippy.toml` entry turned off; `#![deny(unsafe_code)]` relaxed.
- A layer wall removed, a lint rule disabled in the workspace
  configuration, or an exception for one crate.
- A skipped test; a golden file regenerated without reading the diff; a
  `UiStatus` arm deleted; a locked policy key made editable.
- A strictness flag turned off; a `panic = "abort"` introduced to dodge a
  warning.

State the deletion, the reason it claims, and what it would take to keep the
gate. "Temporarily" is not a reason; an expiring waiver with an owner is.

## 4. How to review

1. **Read the change twice.** First for intent, then for the diff.
2. **Run the gates if you can:** `cargo fmt --all -- --check`, `cargo clippy
   --workspace --all-targets --all-features -- -D warnings`, `cargo test
   --workspace --locked`, `python3 lints/engine.py crates/ gpui_app/`, and a
   release run.
3. **Check the layer and threading contracts first.** They are the expensive
   findings; style is cheap.
4. **Cite evidence.** File and line for every Must fix; a rule name or a
   quoted contract for every finding.
5. **Propose the smallest fix.** "Rewrite the view layer" is not a fix;
   "move the file read into `cx.background_spawn` and return the text
   through `cx.update`" is.
6. **Stop when the change is safe.** An empty Should-fix section is a valid
   review.

## 5. Worked example

`examples/review-gpui.md` is a full review of a small GPUI view that blocks
the UI thread, leaks an entity lease, keeps a token outside the keychain and
applies an unverified update: the findings in ranking order, then the fixed
module.

## 6. Cross-skill contract

- `gpui-best-practices` defines the rules this review cites. When a finding
  and the skill disagree, the skill is the source.
- `gpui-port` produces the change; this review checks it before release.
- The `lints/` pack is the machine-checkable subset. A finding the config can
  catch should become a rule, not a repeated comment.
