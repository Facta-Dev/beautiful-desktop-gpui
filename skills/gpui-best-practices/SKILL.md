---
name: gpui-best-practices
description: >-
  Write GPU-accelerated desktop applications in Rust with GPUI, across
  Windows, Linux (X11 and Wayland) and macOS. Use this skill whenever you
  write, review, refactor, debug or explain a GPUI app: App,
  Context, entity and WeakEntity, render purity, typed Action and keymap
  registration, cx.spawn vs cx.background_spawn, the background executor
  split, ViewModel and UiStatus, hexagonal layers, the generated SDK, deep
  link and single instance forwarding, OAuth PKCE and keyring, realtime
  transports, SQLite and outbox sync, platform adapters, path containment,
  a signed Ed25519 update manifest, GPU safe mode, packaging and per-OS
  signing, the test layers, or the CI matrix. Trigger on any mention of
  GPUI, gpui, gpui-app, entity, context, render, background_spawn,
  ViewModel, UiStatus, keymap, deep link, single instance, keyring,
  Ed25519 update manifest, GPU safe mode, or "fix this window" even when the
  user never says "best practices". Distilled from the facta desktop GPUI
  handbook (PLAYBOOK_DESKTOP_GPUI.md).
---

# GPUI desktop best practices

> Playbook set: start with [`PLAYBOOK_MASTER.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER.md) —
> the catalog, precedence and cross-playbook invariants — then
> [`PLAYBOOK_DESKTOP_GPUI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DESKTOP_GPUI.md). This skill is the runnable companion of that
> contract.

Distilled from the facta desktop GPUI handbook (`PLAYBOOK_DESKTOP_GPUI.md`
and its parts 2–4). The digests live in `references/`; where they disagree,
this file says which to follow and why.

Every machine-checkable claim below names the playbook section it comes from.
The `lints/` pack in this repository is the enforcement half; when this file
and the lints disagree, the lints win and this file is the bug.

## 1. Mindset

- **The domain knows nothing about GPUI.** Domain models, use cases and port
  traits never import `gpui`, `wgpu`, `reqwest`, `rusqlite` or OS crates
  (Invariant 1, §1.2, §5.2, rule `layer-boundary`).
- **The UI thread never blocks.** Frames, layout and event handling stay
  responsive; heavy I/O and CPU work run off-thread and report back as typed
  state (Invariant 2, §1.2, §4.2, rules `foreground-thread-blocking`,
  `blocking-io-in-ui-thread`).
- **One source of truth per screen.** Every ViewModel exposes an explicit
  `UiStatus` and typed commands; views render state and dispatch actions
  (Invariant 3, §1.2, §5.3, rule `ui-status-complete`).
- **The backend is the authorization boundary.** Hiding a control is UX; the
  server decides (Invariant 4, §1.2, §5.3, §21).
- **Typed contracts everywhere.** DTOs, error codes, realtime envelopes and
  route definitions are versioned and generated, never hand-guessed
  (Invariant 5, §1.2, §7.1).
- **Realtime is an enhancement.** Every workflow works over SSE, WebSocket,
  polling fallback or offline (Invariant 6, §1.2, §10.2).
- **Untrusted input is hostile.** Deep links, dropped files, clipboard
  payloads and server strings are validated against allowlists (Invariant 7,
  §1.2, §8.2, §13.1, rule `deep-link-validation`).
- **Secrets never live in plaintext.** Tokens live in the OS keyring or in
  memory; there is no plaintext fallback (Invariant 8, §1.2, §9.2, rule
  `secrets-outside-keychain`).
- **Platform specifics live in `platform/`.** `#[cfg(target_os = ...)]` and OS
  APIs stay inside the adapters (Invariant 9, §1.2, §12, rule
  `platform-adapter-leak`).
- **Admins can govern it.** Managed policy, kill switches, mirrors, pinning,
  redacted diagnostics and audit trails are features, not afterthoughts
  (Invariant 10, §1.2, §14).
- **Every release is signed and reversible.** Locked dependencies, per-OS
  signing, SBOMs, a signed update manifest and a tested rollback path
  (Invariant 11, §1.2, §16, rule `unsigned-update-manifest`).
- **Pin `gpui` exactly.** GPUI is pre-1.0 and breaks between releases; pin the
  version, keep it behind an internal abstraction and gate every bump (§1.1,
  §21 item 12).

## 2. Before you hand back code

Run these and fix everything they report:

```bash
cargo fmt --all -- --check
cargo clippy --workspace --all-targets --all-features -- -D warnings
cargo test --workspace --locked
python3 lints/engine.py crates/ gpui_app/
```

- Fix a lint rather than silencing it. `#[allow(...)]` needs a reason on the
  narrowest line; a blanket `#[allow(clippy::all)]` is a finding.
- Idiomatic Rust is `beautiful-rust`'s job: that pack owns `clippy.toml` and
  the idiomatic-Rust rule set. This skill covers only the GPUI rules clippy
  cannot see — threading, entity lifetimes, layers, deep links, secrets,
  signing.
- Test the *built* artifact, not only the source, and on all three operating
  systems (§3.1, §18.1).

## 3. The execution model (§4.1, §4.2)

`App` and `Context<T>` are **not `Send`**. Every entity mutation, render,
subscription and observer runs on the foreground thread. That single fact
produces most of the rules below.

- **`App`, `Context<T>`, `AsyncApp`.** Never hold a borrow across an
  `.await`; never re-entrantly mutate the same entity inside an active
  update closure.
- **`Entity<T>` vs `WeakEntity<T>`.** Background tasks and child views hold
  `WeakEntity<T>` so a closed window drops cleanly instead of leaking or
  panicking (rule `entity-lease-misuse`).
- **`render` is pure and fast.** Read precomputed ViewModel state, apply
  theme tokens, wire actions. No file I/O, no HTTP, no heavy sorting, no
  expensive formatting inside `impl Render` (rule `blocking-io-in-ui-thread`).
- **Typed actions and keymaps.** `#[derive(Action)]` structs with typed
  payloads, bound in keymap contexts, handled with `.on_action(...)` — never
  raw key-code `if/else` chains in leaf widgets.
- **Subscriptions are stored.** Keep the `Subscription` handle on the owner so
  `cx.observe` / `cx.subscribe` clean up on drop.
- **Offload the blocking work.** `cx.background_spawn(...)` for CPU or
  blocking work, `cx.spawn(...)` for GPUI-integrated async. A `tokio` bridge
  uses bounded channels with explicit backpressure. Every task takes a
  `CancellationToken` that is cancelled on view close, route change and
  sign-out (rules `foreground-thread-blocking`, `entity-lease-misuse`).
- **Virtualize large collections.** Only the visible rows plus a small
  overscan are built per frame; 50,000 log lines are not 50,000 layout nodes
  (§3.2, §21 item 4).

## 4. Architecture: hexagonal layers and vertical slices (§5, §6)

| Layer | Responsibility | May import | Must not import |
|---|---|---|---|
| **domain** (`core_domain`) | Entities, value objects, invariants, events | `std`, `thiserror`, `serde` | `gpui`, `reqwest`, `tokio`, `rusqlite`, `keyring`, OS crates |
| **application** (`core_application`) | Use cases, port traits, policy resolver, realtime machine | `domain`, `contracts`, async primitives | concrete GPUI views, concrete HTTP/SQL/keyring |
| **viewmodels / ui** (`gpui_app`, `ui_kit`) | Render, actions, ViewModel state | `application`, `contracts`, `gpui`, theme tokens | direct `reqwest`/SQL calls, authorization logic |
| **infrastructure** (`services`) | SDK, realtime, SQLite, keyring, updater, telemetry | `application` ports, `contracts`, `platform` | GPUI view trees, styling |
| **platform** | OS APIs behind traits | OS APIs, `directories`, `keyring` | `domain`, `application`, UI views |
| **contracts** (`app_contracts`) | Error taxonomy, permissions, routes, events, manifest | `serde`, `schemars` | adapters, views, runtime state |

The contracts below are **unbreakable**:

1. **The domain never imports GPUI or an adapter** (§5.2, rule
   `layer-boundary`).
2. **The UI thread never blocks** (§4.2, rules `foreground-thread-blocking`,
   `blocking-io-in-ui-thread`).
3. **Every ViewModel has the full `UiStatus` set** — `Loading`, `Ready`,
   `Empty`, `Forbidden`, `NotFound`, `Offline`, `Error`, `PolicyBlocked`
   (§5.3, Appendix B, rule `ui-status-complete`).
4. **Views never compute business rules.** No permission logic, no retry
   backoff, no outbox enqueueing, no URL building in a view (§5.3).
5. **The backend enforces authorization.** `403` is rendered as
   `Forbidden { required_permission }`, not as a hidden button (§13.1).

Organize features as **vertical slices** aligned with backend slices and URL
modules (`identity`, `projects`, `funnels`, `campaigns`, `tenants`,
`usage_billing`, `settings_policy`, `updater`) so ownership and testing stay
modular (§5.4).

## 5. Contracts and the generated SDK (§7)

- Every boundary is versioned under `contracts/v1/`: error taxonomy,
  permissions catalog, routes and deep-link grammar, realtime event schema,
  managed-policy schema, update-manifest schema.
- The SDK pipeline is deterministic and ordered: **host and scheme guard** →
  **correlation and client headers** (`X-Correlation-Id`, `X-Request-Id`,
  `X-Client`) → **tenant context** (`X-Tenant-Id`) → **single-flight auth
  refresh** on `401` with one replay → **idempotency key** on mutating
  requests → **bounded retries with jitter** honoring `Retry-After` → **error
  normalization** into typed `AppError` values (§7.2).
- Long operations are `202 Accepted` jobs tracked in state; cursor
  pagination streams results instead of loading unbounded pages (§7.3).

## 6. Deep links, single instance, multi-window (§8)

- **Single instance per user profile.** A second launch forwards its CLI
  arguments or custom-scheme URI to the running instance over IPC and exits
  cleanly (rule `single-instance-enforcement`, §8.2, §11.2).
- **Every deep link is untrusted external input.** Parse with a strict URI
  parser, compare the scheme exactly, match the path against an allowlist of
  segments, validate ID format and length, strip control characters, and
  never trigger a destructive or state-changing action without an
  authenticated session and explicit confirmation (rule
  `deep-link-validation`, §8.2, §13.1, Appendix C).
- **One primary window.** Routed views and modal/drawer panels for most
  workflows; secondary windows only when needed, with bounds clamped to the
  active display so a disconnected monitor never strands a window
  off-screen (§8.2).

## 7. Auth and secrets (§9)

- **OAuth 2.0 Authorization Code + PKCE (RFC 8252)** through the **system
  browser** — never an embedded webview for a third-party identity provider.
  Validate `state` strictly, listen on a short-lived loopback port or a
  registered callback URI, and clear transient auth state afterwards.
- **Device Authorization Grant (RFC 8628)** for remote desktops, VMs and
  locked-down workstations; honor `interval` and `slow_down`.
- **Access tokens stay in memory** and are wiped on sign-out, revocation or
  idle lock. **Refresh tokens and long-lived secrets live only in the OS
  keyring** through `SecretStorePort` (rule `secrets-outside-keychain`).
- **Never** write a token, authorization code, PKCE verifier or bearer header
  into a log, an error message, a crash dump or a `bug-report` bundle (§9.2).
- **If the keyring is unavailable**, report a clear, non-fatal diagnostic in
  `doctor` and guide the user. Never silently fall back to a plaintext file
  (§9.2, §14.3).

## 8. Realtime, persistence and offline (§10, §11)

- One transport-agnostic state machine in `core_application` feeds SSE,
  WebSocket and polling (or none) (§10.1).
- **SSE:** `Last-Event-ID` on reconnect, incremental parsing with
  `CR`/`LF`/`CRLF` normalization, bounded `retry`, maximum event and line
  sizes (§10.2).
- **WebSocket:** authenticated handshake, heartbeat or ping/pong to catch
  half-open connections, maximum frame size, schema validation on every
  inbound message (§10.2).
- **Dedup and gap recovery:** a bounded ring of seen `event_id`s plus
  per-topic sequence numbers; a gap or `resync_required` triggers a snapshot
  refresh instead of silently losing a change (§10.2).
- **Coalescing:** high-frequency updates are batched per entity on a 16–33 ms
  cadence before the UI is notified, so a 1,000 events/sec burst does not
  flood the foreground thread (§3.2, §10.2).
- **SQLite:** WAL mode, `PRAGMA foreign_keys = ON`, busy timeouts,
  forward-only migrations inside transactions, tenant-scoped cache rows,
  corruption quarantine with a fresh resync (§11.1).
- **Atomic writes and file locks:** write to a temp file in the same
  directory, flush, sync, rename; take an exclusive file lock around
  critical sections so the app, the CLI and the updater never observe a
  partial file (§11.2).

## 9. Platform adapters (§12)

All OS logic lives in `crates/platform/src/{macos,linux,windows}/` behind
traits in `traits.rs` (rule `platform-adapter-leak`).

- **macOS:** `~/Library/{Application Support,Caches,Logs}`, MDM managed
  preferences, Metal and Retina scaling, Developer ID signing, hardened
  runtime, notarization and stapling, `Cmd` alongside logical actions.
- **Linux:** XDG base directories, `/etc/<app>/policy.json`, a `.desktop`
  entry and MIME handler for the URI scheme, and explicit testing of **both
  X11 and Wayland** — decorations, fractional scaling, clipboard and primary
  selection, IME, global shortcuts and xdg-desktop-portal availability all
  differ (§12.2, §21 item 10).
- **Windows:** `%APPDATA%`, `%LOCALAPPDATA%`, `%PROGRAMDATA%`, registry
  policy under `HKLM\SOFTWARE\Policies`, drive letters and UNC paths, reserved
  DOS device names, and **staged updates**: a running `.exe` cannot be
  overwritten in place, so the swap happens on restart or out of process
  (§12.3, §16.2).

## 10. Security and Rust hygiene (§13)

- **Threat model:** malicious deep links, path traversal, command injection,
  token exposure, supply-chain compromise, update hijacking or downgrade,
  server-side authorization bypass, and denial of service through unbounded
  data (§13.1).
- **Path containment:** every user-supplied path is `canonicalize()`d and
  checked with `starts_with()` against the permitted root *before* it is read
  or written (§13.1).
- **No shell strings.** Spawn processes with an explicit argument array;
  never interpolate untrusted input into a command line (§13.1, §21 item 7).
- **Safe Rust by default.** `#![deny(unsafe_code)]` in `core_domain`,
  `core_application`, `app_contracts`, `sdk`, `ui_kit` and `gpui_app`. The
  rare `unsafe` lives in `platform/` behind a safe abstraction and carries a
  `// SAFETY:` invariant (rule `unsafe-gpu-resource-leak`, §13.2).
- **No panicking calls in production paths.** `.unwrap()`, `.expect()`,
  `panic!`, `unreachable!` are findings outside test code; propagate with
  `?` and a typed `thiserror` error that surfaces as `UiStatus::Error`
  (rule `no-panic-production`, §13.2, §21 item 11).
- **Strict timeouts** on every network request, external process call and
  lock acquisition (§13.2).
- **The client is not the policy engine.** Every protected action is
  authorized server-side; the client only tailors UX (§13.1, §5.3).

## 11. Governance, observability and GPU safe mode (§14, §15)

- **Policy precedence:** managed enterprise policy (highest, locks governed
  keys) → CLI/environment override → user configuration → built-in defaults.
  A locked setting is shown as "Managed by your organization" and the local
  edit is refused, not silently lost (§14.1, Appendix D).
- **Diagnostics:** `doctor` and `bug-report` report version, OS and display
  mode, the effective non-secret configuration, session status, cache and
  outbox counts, SQLite integrity, realtime state and a redacted log tail.
  Every bundle passes a secret and PII redactor and needs explicit user
  action before it is shared (§14.3).
- **Logging:** `tracing` spans carry `correlation_id` across UI actions, SDK
  requests, realtime events and storage operations; rotating log files are
  capped in count and size; telemetry is opt-in and never carries prompts,
  tokens or sensitive paths (§15.1).
- **GPU safe mode:** a startup sentinel and a crash counter detect a
  graphics crash loop and switch the next launch to software rendering;
  `--disable-gpu`, `--software-rendering` and `--safe-mode` let IT support
  diagnose immediately; a controlled panic hook records a redacted crash
  record and exits cleanly instead of corrupting state files (§15.2).

## 12. Packaging and signed self-updates (§16)

| OS | Artifacts | Signing | Update path |
|---|---|---|---|
| **Windows** | `.msi` (WiX), signed `.zip`, Winget/Scoop manifests | Authenticode + RFC 3161 timestamp | MSI via Intune/GPO/SCCM; signed manifest + staged binary swap |
| **macOS** | `.app`, `.dmg`, `.pkg`, signed `.zip`, Homebrew cask | Developer ID, hardened runtime, notarize, staple | MDM `.pkg` or signed manifest + atomic `.app` update with rollback |
| **Linux** | `.deb`, `.rpm`, AppImage, Flatpak, `.tar.gz` | GPG package/repo signatures, `cosign`/`minisign` release bundles | apt/dnf, Flatpak remotes, or signed manifest + atomic replacement |

The **six-step update protocol** is not optional (rule
`unsigned-update-manifest`, §16.2, Appendix E):

1. Fetch the manifest from the channel URL or the enterprise mirror.
2. Validate it against `update-manifest.schema.json`.
3. Verify the **Ed25519 signature** over the canonical payload with a public
   key pinned into the binary.
4. Compare `version` with the current version and `min_supported_version`;
   **reject downgrades** unless an administrative rollback is invoked.
5. Download to a staging directory and verify the **SHA-256 digest** and
   byte size before applying.
6. Keep the previous binary so `rollback` can restore it if the health check
   after the swap fails.

## 13. Testing (§17–§19)

- **Unit:** domain rules, use cases against deterministic fakes from
  `ports::test_fakes`, and every `UiStatus` transition.
- **Integration:** `wiremock` for the SDK (auth header, `X-Tenant-Id`,
  `X-Correlation-Id`, single-flight `401` refresh and replay,
  `Idempotency-Key`, `Retry-After` on `429`, `5xx` backoff,
  `UpgradeRequired`), real temporary SQLite databases, mock SSE/WS streams,
  file locks and policy loaders (§17.1).
- **Contract:** `contracts/v1/*.json` schemas and fixtures, route builders,
  permission identifiers, error taxonomy mappings and realtime envelopes.
- **E2E:** deterministic headless/controller harnesses *and* OS-native GUI
  runs, on Linux under **both X11 and Wayland**, macOS and Windows (§17.1).
- **Perf and soak:** startup latency, virtualized list frame cost, realtime
  burst throughput and coalescing, and an 8-hour memory soak with no
  monotonic growth (§3.2, §17.1).
- **Security and property tests:** path containment and symlink traversal,
  deep-link scheme and host rejection, log and bundle redaction, manifest
  tamper and downgrade rejection, `proptest` and `cargo-fuzz` targets for the
  SSE, deep-link, route, manifest and policy parsers (§17.1).
- **CI:** PR gate (fmt, clippy, architecture and contract checks, unit and
  integration), cross-OS build matrix with `--locked`, E2E and perf gate,
  release gate with SBOM, checksums and the signed manifest (§18.1).
- **Never** put a real token, private signing key or production customer
  data into a prompt, a fixture or a test log (§19).

## 14. Anti-patterns to reject in review (§21)

1. Business logic, HTTP or SQL inside `render()` (§21 item 1).
2. Double-borrow or re-entrant mutation of the same entity (§21 item 2).
3. Leaked subscriptions or unbounded background tasks (§21 item 3).
4. Unvirtualized huge lists (§21 item 4).
5. Treating a hidden button as authorization (§21 item 5).
6. Secrets in config, CLI arguments or logs (§21 item 6).
7. Raw string interpolation into a shell command (§21 item 7).
8. Unvalidated deep links or path traversal (§21 item 8).
9. Unsigned or non-monotonic updates (§21 item 9).
10. Wayland/X11 or Windows executable-lock blindness (§21 item 10).
11. Swallowing errors with `.unwrap()` in a production path (§21 item 11).
12. An unpinned or drifting `gpui` version (§21 item 12).

## 15. Definition of done (§22)

A feature or slice is done when all of this holds:

- [ ] It lives in its vertical slice with zero layer-boundary violations.
- [ ] All eight `UiStatus` states are handled cleanly (§22.1).
- [ ] The SDK carries `X-Correlation-Id`, `X-Tenant-Id` and, for mutations,
      an `Idempotency-Key` (§22.1).
- [ ] It works with realtime active, degraded to polling, and offline with
      outbox and resync verified (§22.1).
- [ ] Managed policy locks and the kill switch are honored (§22.1).
- [ ] Unit, integration, contract and E2E tests pass in CI (§22.1).
- [ ] Logs carry `correlation_id` and redact sensitive data (§22.1).

A release is ready when `cargo build --locked --release` succeeds on all
targets, `fmt`, `clippy`, `cargo deny` and every test layer pass, the
artifacts are signed and verified, the SBOM, checksums and Ed25519-signed
manifest are generated, and the rollback runbook is current (§22.2).

## 16. The lint pack: rules and their playbook sections

The `lints/` pack is the machine-checkable half of this skill. Each rule
restates one playbook requirement; `python3 lints/engine.py --selftest` proves
every rule fires on its failing fixture and stays silent on its passing one.

| Rule | Playbook sections | What it catches |
|---|---|---|
| `foreground-thread-blocking` | §4.2, §1.2, §4.1, §12, §13.2, §21 | Blocking work on the foreground thread instead of `cx.background_spawn` |
| `blocking-io-in-ui-thread` | §4.1, §21, §4.2, §5.3 | File or database I/O inside `impl Render` |
| `entity-lease-misuse` | §4.1, §21, §4.2 | A strong `Entity` captured by a long-lived task, or a re-entrant update |
| `layer-boundary` | §5.1, §5.2, §1.2, §19, §21 | A domain crate importing `gpui`/`reqwest`/`rusqlite`, or a view issuing SQL |
| `ui-status-complete` | §5.3, Appendix B, §17.1, §20, §22.1 | A `UiStatus` enum missing the `Forbidden`/`NotFound`/`Offline`/`PolicyBlocked` arms |
| `deep-link-validation` | §8.2, Appendix C, §13.1, §21 | A deep link accepted on any scheme, with no segment allowlist and no ID check |
| `single-instance-enforcement` | §8.2, §11.2, §21 | A second launch opening another window instead of forwarding to the primary |
| `secrets-outside-keychain` | §9.2, §13.1, §13.2, §14.3, §21 | A refresh token in a plaintext config file or in a log field |
| `unsigned-update-manifest` | §16.2, Appendix E, §16.1, §21 | An update applied without Ed25519 verification, SHA-256 check and version comparison |
| `platform-adapter-leak` | §1.2, §12, §21 | `#[cfg(target_os = ...)]` or an OS API outside `platform/` |
| `no-panic-production` | §13.2, §21, §22.1 | `.unwrap()`, `.expect()` or `panic!` in a production path |
| `unsafe-gpu-resource-leak` | §13.2, §15.2, §4.1, §21 | A GPU handle allocated per frame and never dropped, or `unsafe` outside `platform/` without a `// SAFETY:` invariant |

The engine is a text scanner, not a type checker. It does not prove that a
subscription is cancelled, that a keyring call is correct, or that a path
check is race-free — the code does. `lints/README.md` states the limits.

## 17. Playbook section index

This pack cites these sections of `PLAYBOOK_DESKTOP_GPUI.md` and its parts
2–4; a rule id in this pack always names one of them.

§1.1, §1.2, §2, §3.1, §3.2, §4.1, §4.2, §5.1, §5.2, §5.3, §5.4, §6, §7.1,
§7.2, §7.3, §8.1, §8.2, §9.1, §9.2, §10.1, §10.2, §11.1, §11.2, §12.1,
§12.2, §12.3, §13.1, §13.2, §14.1, §14.2, §14.3, §15.1, §15.2, §16.1, §16.2,
§17.1, §18.1, §18.2, §19, §20, §21, §22.1, §22.2, §23, Appendix A,
Appendix B, Appendix C, Appendix D, Appendix E, Appendix F, Appendix G.

## 18. Cross-skill contract

- `gpui-port` ports an existing Electron, Qt, Tauri or web app to GPUI with
  the same observable behavior, tests first.
- `gpui-review` reviews a GPUI diff and ranks a broken layer or threading
  contract above every other finding.
- The `lints/` pack is the machine-checkable half. When this skill and the
  lints disagree, the lints win and this file is the bug.

## Sources

- `references/gpui-execution-model.md` — entities and `WeakEntity`, context
  borrows, render purity, actions and keymaps, subscription lifetime,
  `cx.spawn` vs `cx.background_spawn`, cancellation and virtualization, with
  the verified gpui 0.2.2 API surface.
- `references/gpui-architecture-and-layers.md` — the hexagonal layer table and
  its forbidden dependencies, vertical slices mapped to URL modules, the
  workspace crate layout, and the generated SDK middleware pipeline.
- `references/gpui-platform-and-security.md` — the three-OS adapter duties,
  X11 vs Wayland parity, the Windows executable-lock staging rule, the
  threat-model table, safe-Rust policy, path containment and the keyring
  contract.
- `references/gpui-packaging-and-updates.md` — the per-OS packaging and
  signing matrix, the six-step Ed25519 verification protocol, SHA-256
  artifact verification, monotonic versions and downgrade rejection, staged
  swap with rollback, GPU safe mode and managed-policy precedence.
- `references/gpui-testing-and-contracts.md` — the six test layers, headless
  core testing without a GPU window, `wiremock` SSE and WebSocket mocks, the
  cross-OS matrix including X11 and Wayland, fuzz targets, CI gates and the
  release-readiness checklist.
