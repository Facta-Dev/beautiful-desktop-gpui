---
name: "add-view"
description: "Adds a GPUI view to an <app> slice: a ViewModel with the standard UiStatus set, a typed action and keymap wiring, the view that renders them, and the headless test that proves every state."
division: client
---

# `<app>` add-view skill

> Reusable workflow for adding a screen to an existing `<app>` slice. An
> agent invokes this skill; the requester supplies the screen, the skill
> supplies the MVVM wiring, the GPUI discipline and the test.

## When to Activate

Activate this skill when the request is a new screen or a new panel in an
existing slice: a detail panel, a list with an empty state, a settings form,
a filter bar.

Do NOT activate this skill when:

- The screen needs a new domain rule or a new use case — add the use case
  first, then the view.
- The request is a pure visual tweak of an existing screen.
- The request needs a new GPUI API the pinned version does not have — that
  is an upgrade-gate question, not a view question.

## Core Principles

- **The view renders state; it does not compute it.** A view reads the
  ViewModel and dispatches typed actions back. No business rule lives in a
  render function.
- **One status set.** The ViewModel exposes the standard statuses —
  `Loading`, `Ready`, `Empty`, `Forbidden`, `NotFound`, `Offline`, `Error`,
  `PolicyBlocked` — and the view has one rendering per status.
- **Reuse the ui-kit.** Check `crates/ui_kit/` before writing an element; a
  duplicated control is a finding.
- **Render is pure.** `render` reads precomputed state and returns an
  element. No file read, no HTTP call, no database query inside it.
- **Async by default.** The ViewModel asks a use case and receives the
  result through `cx.background_spawn` and `cx.update`; it never blocks the
  foreground thread.

## Rules

- No GPUI type reaches the domain or the application layer: the ViewModel
  may hold a `Context<Self>` and an `Entity<T>`, and nothing below
  `crates/core_application/` may.
- The ViewModel holds one typed state enum with all eight statuses; the
  view never polls, it reacts to the state it is given.
- No blocking call on the foreground thread: no `std::fs`, no synchronous
  HTTP client, no SQLite query inside `render` or inside an `on_action`
  handler.
- A background task that references the ViewModel holds a `WeakEntity<T>`,
  never a strong `Entity<T>`, and a `CancellationToken` is dropped when the
  view closes.
- Every screen implements the empty state, the error state and the loading
  state — a screen that only renders `Ready` is incomplete.
- Accessibility basics are mandatory: every interactive element has an
  accessible name, every action is reachable by keyboard, the focus order
  is sensible.
- A list of more than a screenful of rows is virtualized, so the frame
  cost does not scale with the collection size.
- The test runs headless with `Application::headless()` and asserts on the
  ViewModel state, not on pixels.
- Report the real output of the build and the test run.

## Research References

| Claim | Source | Year | Link |
|-------|--------|------|------|
| The ViewModel owns the typed state and the view renders it | `PLAYBOOK_DESKTOP_GPUI.md` §5.3 | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| The eight renderable states a screen must handle | `PLAYBOOK_DESKTOP_GPUI.md` §5.3, Appendix B | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| `render` stays pure and the foreground thread never blocks | `PLAYBOOK_DESKTOP_GPUI.md` §4.1, §4.2 | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| A background task holds a `WeakEntity`, not a strong `Entity` | `PLAYBOOK_DESKTOP_GPUI.md` §4.1 | - | `PLAYBOOK_DESKTOP_GPUI.md` |
| Headless view tests use `Application::headless()` and `TestAppContext` | GPUI documentation | 2026 | https://docs.rs/gpui |
| The shared elements and theme to reuse | `crates/ui_kit/` | - | `crates/ui_kit/` |

## Output Format

```
View: <name> — slice: <slice>
Files:
  crates/gpui_app/src/viewmodels/<name>.rs   the ViewModel and its UiStatus
  crates/gpui_app/src/views/<name>.rs        the view and its actions
States implemented: Loading · Ready · Empty · Forbidden · NotFound · Offline · Error · PolicyBlocked
Async path: <use case> -> cx.background_spawn -> cx.update
Reused from ui-kit: <elements> — or: none needed
Accessibility: <accessible names, focus order>
Gates:
  cargo clippy --workspace --all-targets --all-features -- -D warnings -> <result>
  cargo test -p gpui_app <name> -> <result>
Open: <what the next screen would need>
```
