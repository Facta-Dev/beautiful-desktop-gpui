# Beautiful Desktop GPUI lints

The lint pack turns the `gpui-best-practices` skill into red-on-save output.
It is a stdlib-only Python scanner over Rust sources, so it runs anywhere
Python 3.9+ runs — no cargo, no clippy, no network.

- `engine.py` — the scanner. `python3 lints/engine.py --selftest` runs the
  fixture matrix; `python3 lints/engine.py crates/` scans a tree and exits 1
  on findings.
- `fixtures/<rule>/failing` — one deliberate violation per rule. The rule
  must fire here.
- `fixtures/<rule>/passing` — the clean control. The rule must stay silent
  here.

## The rules

| Rule | Playbook section | What it catches |
|---|---|---|
| `foreground-thread-blocking` | DESKTOP_GPUI §4.2 | `fs::read_to_string`, `fs::write`, `thread::sleep` or a blocking HTTP client running on the foreground thread instead of `cx.background_spawn` |
| `entity-lease-misuse` | DESKTOP_GPUI §4.1, §21 | A strong `Entity<T>` captured by a background task (it must hold a `WeakEntity<T>`), or an entity mutated re-entrantly inside its own update closure |
| `blocking-io-in-ui-thread` | DESKTOP_GPUI §4.1, §21 | A file read, an HTTP call or a SQL query inside `impl Render` — `render()` reads precomputed ViewModel state only |
| `unsafe-gpu-resource-leak` | DESKTOP_GPUI §13.2, §15.2 | An `unsafe` block or `unsafe fn` outside `platform/` with no `SAFETY` invariant, or a GPU texture handle allocated with no explicit drop path |
| `secrets-outside-keychain` | DESKTOP_GPUI §9.2, §13.1 | A token, secret or key written to disk or logged through a `tracing` macro instead of the OS keyring via `SecretStorePort` |
| `unsigned-update-manifest` | DESKTOP_GPUI §16.2, Appendix E | An update applied without the Ed25519 signature check, the SHA-256 digest check or the monotonic version check |
| `deep-link-validation` | DESKTOP_GPUI §8.2, Appendix C | A deep-link handler with no scheme allowlist and no id format check |
| `single-instance-enforcement` | DESKTOP_GPUI §8.2, §11.2 | A launch path that reads its arguments without taking the single-instance lock and forwarding the URI to the running instance |
| `platform-adapter-leak` | DESKTOP_GPUI §1.2, §12 | `cfg(target_os)` or `std::os::*` in a module that is not a platform adapter |
| `no-panic-production` | DESKTOP_GPUI §13.2, §21 | `unwrap()`, `expect()`, `panic!`, `unreachable!` or `todo!` outside test code |
| `layer-boundary` | DESKTOP_GPUI §5.1, §5.2 | A domain crate importing `gpui`, `reqwest`, `tokio`, `rusqlite`, `sqlx` or `keyring`, or a view crate talking to the database or the API directly |
| `ui-status-complete` | DESKTOP_GPUI §5.3, Appendix B | A `UiStatus` enum that is missing one of the eight states the view has to render |

## What it deliberately does not duplicate

Idiomatic Rust is **`beautiful-rust`'s** job. That pack owns `clippy.toml`
and the idiomatic-Rust rule set: naming, `Result` ergonomics, iterator
choices, lifetime elision, module layout. This pack covers only what clippy
cannot see:

| Concern | Owner |
|---|---|
| Naming, idioms, iterator and `Result` style | `beautiful-rust` (`clippy.toml`) |
| Foreground vs. background threading, entity leases | this pack |
| Render purity, the `UiStatus` set | this pack |
| The `platform/` boundary, `unsafe` confinement, GPU handle lifetime | this pack |
| Deep links, single instance, signed updates | this pack |
| Secrets in the OS keyring | this pack |
| Layer boundaries between domain, application and view | this pack |

Duplicating clippy here would make the two packs drift and give users two
gates for the same rule.

Two rules overlap with **`beautiful-cli-rust`**: `no-panic-production` and
the `unsafe` half of `unsafe-gpu-resource-leak` (the cli-rust pack calls it
`unsafe-isolated`). The rule ids are deliberately distinct, so a project that
installs both packs sees two findings for one violation instead of a
collision. Run one pack's engine per repository; they are not a single gate.

## The limits of the heuristics

The engine is a text scanner, not a type checker. It fires on the pattern
the playbook forbids and stays quiet on the pattern it prescribes. It does
**not** prove that:

- the work really runs off the foreground thread — the presence of
  `cx.background_spawn` is checked, not the scheduling;
- the background task is bounded — a `CancellationToken` is not checked, only
  the entity lease;
- `render()` is fast — the absence of I/O is checked, not the frame time;
- a `UiStatus` arm is rendered correctly — the enum's shape is checked, not
  the view's match;
- a deep-link allowlist is complete — the presence of a scheme check and
  `is_safe_id` is checked, not the list itself;
- an update manifest is authentic — the presence of the three checks is
  checked, not the pinned key;
- a keyring entry is wiped on sign-out — the absence of a plaintext write is
  checked, not the wipe;
- a layer boundary is respected — the imports are checked, not the call graph,
  so a `use` hidden behind a re-export is invisible;
- a `SAFETY` comment states a true invariant — the presence of the comment is
  checked, not the invariant it states.

Comments are stripped before a rule reads the source, so prose that quotes
a forbidden pattern (`//! apply the update without verifying the signature`)
is not a finding. String and character literals are left in place, because a
rule may look for the pattern inside one.

A fixture that satisfies the text pattern but breaks the intent passes the
gate. Keep the rules narrow, and add a rule only with a fixture pair.

## Wiring it in CI

```bash
python3 lints/engine.py crates/     # fails with exit 1 on findings
bash scripts/check-lints.sh          # the fixture matrix
```

The matrix is the gate that proves the rules still fire; the scan is the
gate that applies them to a project.
