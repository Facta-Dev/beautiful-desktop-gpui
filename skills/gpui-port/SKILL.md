---
name: gpui-port
description: >-
  Port an existing desktop application to GPUI with the same behavior: an
  Electron app, a Qt or PySide/PyQt app, a Tauri app, a GTK app, or a web
  screen. Use this skill whenever the user asks to migrate, convert, rewrite
  or port an app, a window or a screen to GPUI, to move an Electron app to a
  native Rust desktop app, or to modernize a GPUI app onto a pinned gpui
  version. Trigger on port, migrate, convert, rewrite to GPUI, "move this
  Electron app to GPUI", "port this Qt window", "turn this React screen into
  a native desktop app", or a pasted GPUI, TypeScript or Rust source file.
  Port the original tests first, keep the observable behavior identical, map
  every UI state to the UiStatus set, keep the deep-link grammar, and write
  a PORTING.md.
---

# GPUI port

> Playbook set: start with [`PLAYBOOK_MASTER.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER.md) —
> the catalog, precedence and cross-playbook invariants — then
> [`PLAYBOOK_DESKTOP_GPUI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DESKTOP_GPUI.md). This skill is the runnable companion of that
> contract.

A port preserves behavior while changing the implementation. The output is not
an Electron app with Rust in it; it is a native desktop app a GPUI developer
would have written, with the same observable behavior and tests proving it.

The port's hardest part is not the rendering. It is that the source app
almost always has *more* states than its UI shows — an empty list that looks
like a loading spinner, a permission error that renders as a blank panel, a
stale cache that silently shows old data. Those states have to be named and
carried over, or the port loses behavior nobody wrote down.

## 1. The order of work

1. **Read the source and its tests.** The tests are the specification. If
   there are none, write characterization tests against the current
   behavior first: what is rendered in each state, what each control does,
   what is written to disk, which deep links are accepted.
2. **Port the tests first.** The same cases, the same assertions, expressed
   as ViewModel and use-case tests. A port without a failing test is a
   rewrite with hope.
3. **Inventory every screen and every state.** For each screen, list the
   states the source can be in — loading, ready, empty, error, forbidden,
   offline, stale, background-refreshing — and the transitions between
   them. This list becomes the `UiStatus` set and the state machine.
4. **Map the layers.** Put the business rules in `core_domain`, the
   orchestration and the ports in `core_application`, the network, database
   and keyring calls in `services`, the OS calls in `platform`, and the
   views in `gpui_app` / `ui_kit`. The source app's structure usually does
   not survive this; the behavior does.
5. **Port one screen at a time**, with the ViewModel and its tests in
   place before the view is written.
6. **Run the gates.** `cargo fmt --all -- --check`, `cargo clippy
   --workspace --all-targets --all-features -- -D warnings`, `cargo test
   --workspace --locked`, the `lints/` pack, and a release run on the
   reference floor hardware.
7. **Write `PORTING.md`.** Every deliberate difference, every source
   framework feature not reproduced, every dependency dropped, every
   behavior fixed rather than preserved, and why.

## 2. Source framework → GPUI

| Source | GPUI |
|---|---|
| A React/Vue/Svelte component | A GPUI view (an entity implementing `Render`) plus a ViewModel entity holding the state |
| `useState` / `useReducer` | Fields on a ViewModel entity; updates go through `cx.update` |
| `useEffect` on mount | A `cx.spawn` or `cx.background_spawn` task with a `CancellationToken` cancelled on unmount |
| An `async` fetch in an effect | An SDK call from `services`, dispatched back to the ViewModel through the foreground thread |
| Redux / Zustand / a store | A use case plus a port; the store becomes application state, not a UI object |
| CSS flexbox / grid | GPUI's Taffy-backed flexbox layout; `gpui::div()` with the fluent style methods |
| CSS variables for theming | Theme tokens in `ui_kit` (`tokens.rs`, `theme.rs`) with light, dark and high-contrast variants |
| A route in the SPA router | A typed route in `app_contracts::routes` and a router in `gpui_app::router` |
| A `window.open` / custom protocol handler | The deep-link parser in `app_contracts::routes` (§8.2, Appendix C) |
| `localStorage` / IndexedDB | SQLite through `CacheStorePort` / `OutboxStorePort`, or the OS keyring for secrets (§11.1) |
| A Node sidecar / IPC | A port trait in `core_application`, implemented in `services` |
| An Electron `ipcMain` channel | A typed GPUI action or a domain event |
| A web worker | `cx.background_spawn` for CPU work, or a `tokio` task for I/O (§4.2) |
| A React error boundary | A `UiStatus::Error` arm plus a controlled panic hook (§15.2) |
| An Electron auto-updater | The six-step signed update service (§16.2, Appendix E) |
| A `keytar` credential store | `SecretStorePort` backed by the OS keyring (§9.2) |
| A Qt widget / QML item | A GPUI view, with signals becoming typed actions and slots becoming ViewModel commands |
| A `QAbstractItemModel` | A ViewModel with a virtualized list element for large data (§3.2) |

## 3. Qt / PySide / GTK → GPUI

- **Keep the ViewModel contract, not the widget class shape.** A Qt widget
  with signals and slots becomes a ViewModel plus typed actions; a `QML`
  property becomes ViewModel state.
- **Move the SDK out of the UI thread.** No network calls in a paint or
  resize handler; that was a bug in the source too (§4.2, rules
  `foreground-thread-blocking` and `blocking-io-in-ui-thread`).
- **Port the tests** to use-case and ViewModel tests; keep the same
  behaviors and the same fixture data.
- **Do not embed a Python or a WebEngine runtime** to keep the old code.
  That defeats the startup and memory budget the port exists to hit
  (§3.2).

## 4. Electron / web → GPUI

- **Replace the DOM with elements.** One ViewModel per screen; the element
  tree is built per frame from precomputed state.
- **Replace `fetch`** with the generated SDK: host allowlist, correlation
  id, tenant header, single-flight refresh, idempotency key on mutations,
  bounded retries (§7.2).
- **Replace `localStorage`** with the SQLite cache and the outbox; tokens go
  to the OS keyring, never to a JSON file (§9.2, rule
  `secrets-outside-keychain`).
- **Replace the JS event bus** with typed GPUI actions and a centralized
  keymap (§4.1, §20 item 2).
- **Replace CSS layout** with Taffy layout; test at 1366×768 and at 200%
  scaling, with long translations and with keyboard-only navigation.
- **Drop the Chromium runtime** unless a feature genuinely needs WebEngine;
  if it does, isolate it in an optional component and budget for it.

## 5. Porting a GPUI app to a newer gpui

GPUI is pre-1.0 and breaks between releases (§1.1). An upgrade is a port
too, with the same discipline:

1. Read the upstream changelog for the target version and list the breaking
   changes.
2. Bump the pin in one commit and run the build; capture every error in a
   list before fixing any of them.
3. Fix the `ui_kit` and `gpui_app` crates first — they are the only ones
   that should import `gpui`.
4. Re-run the whole suite, including the headless GPUI tests, the E2E
   matrix and the perf gate: a rendering change can pass the unit tests and
   still regress the frame budget (§3.2).
5. Record the migration in `docs/adr/` with the version, the breaking
   changes hit, and the deviations that were accepted.

## 6. Behavior parity checklist

Each item names the lint rule it is checked against, so a parity gap and a
lint finding are the same list.

- [ ] Every screen, route, menu item and shortcut exists with the same
      behavior.
- [ ] Every state the source could be in is in the `UiStatus` set —
      `Loading`, `Ready`, `Empty`, `Forbidden`, `NotFound`, `Offline`,
      `Error`, `PolicyBlocked` (rule `ui-status-complete`, §5.3,
      Appendix B).
- [ ] Every network call has the same method, path, payload and headers.
- [ ] The UI thread never blocks: long work runs through
      `cx.background_spawn` and comes back through `cx.update` (rules
      `foreground-thread-blocking`, §4.2, and `blocking-io-in-ui-thread`,
      §4.1).
- [ ] Background tasks hold a `WeakEntity`, and every task's
      `CancellationToken` is cancelled when the view closes (rule
      `entity-lease-misuse`, §4.1, §21).
- [ ] The domain imports no framework crate and no view imports an
      infrastructure crate (rule `layer-boundary`, §5.1, §5.2).
- [ ] OS-specific mechanics live in `platform/` (rule
      `platform-adapter-leak`, §1.2, §12).
- [ ] The deep-link grammar is unchanged and every incoming URI is
      validated against the scheme allowlist and the id format (rule
      `deep-link-validation`, §8.2, Appendix C).
- [ ] A second launch forwards its arguments to the running instance and
      exits (rule `single-instance-enforcement`, §8.2, §11.2).
- [ ] Tokens live in the OS keyring; none is in a config file, a log, a
      crash dump or a bug-report bundle (rule `secrets-outside-keychain`,
      §9.2, §13.1).
- [ ] Updates are applied only after the signature, digest and version
      checks, with a rollback path (rule `unsigned-update-manifest`, §16.2,
      Appendix E).
- [ ] `unsafe` is confined to `platform/` with a `// SAFETY:` invariant,
      and every GPU handle has an explicit drop path (rule
      `unsafe-gpu-resource-leak`, §13.2, §15.2).
- [ ] No `.unwrap()`, `.expect()` or `panic!` in a production path (rule
      `no-panic-production`, §13.2, §21).
- [ ] Large lists are virtualized, so a 50,000-row table still scrolls at
      60 fps (§3.2).
- [ ] The original tests pass, ported; new tests cover the GPUI-only paths.
- [ ] `PORTING.md` lists every deliberate difference.

## 7. What not to do

- **Do not keep the source framework's shape.** A React component tree
  rendered inside one GPUI element, a Python service locator, or a Qt
  signal chain copied verbatim is a port that has to be done again.
- **Do not port the blocking calls.** The source app blocked the UI thread
  because it had to; GPUI does not. That is the bug the port exists to fix.
- **Do not skip the tests.** A port validated only by clicking through it
  ships the source's bugs plus new ones.
- **Do not silently change behavior.** Reproduce the source quirk, pin it
  with a test, and list the fix as a follow-up — or fix it deliberately and
  say so in `PORTING.md`.
- **Do not drop accessibility.** If the source had a mouse-only control, the
  port is a keyboard-reachable action with a name (AccessKit roles and
  labels live in `ui_kit::a11y`).
- **Do not port the framework's process model.** An Electron app with a
  main process and a renderer process becomes one GPUI app with a headless
  core and a thin shell, not two processes.

## 8. Cross-skill contract

- `gpui-best-practices` is the target style; every ported screen follows it.
- `gpui-review` reviews the port before release and ranks a broken layer or
  threading contract above every other finding.
- The `lints/` pack is the machine-checkable half of the parity checklist
  above; a port that needs a lint exception is a port that has not finished.
