# The GPUI execution model

Digest of `PLAYBOOK_DESKTOP_GPUI.md` §4.1–§4.2 and Appendix B. This is the
runtime contract: who owns state, which thread may touch it, and how work
leaves the foreground. Everything else in the pack is downstream of this file.

## The one fact that shapes the code (§4.1)

`App`, `Context<T>` and `AsyncApp` are **not `Send`**. Every entity
mutation, every `render`, every subscription and every observer runs on the
GPUI foreground thread. Two consequences follow immediately:

- You cannot move an `Entity` to a worker thread. You send a *message* to it.
- You cannot `await` while holding a borrow of it. You drop the borrow, await,
  then come back with a typed value.

## Entities, contexts and leases (§4.1)

| Concept | Holds | Lifetime rule |
|---|---|---|
| `Entity<T>` | A strong reference to a `T` managed by GPUI | Keep it only as long as the owner lives; a long-lived task must not hold one |
| `WeakEntity<T>` | A non-owning reference that can be upgraded while the entity lives | The default for background tasks, child views and callbacks |
| `Context<T>` | A mutable handle to the entity being updated | Never held across an `.await`; never used to re-enter the same entity |
| `Subscription` | The handle returned by `cx.observe` / `cx.subscribe` | Stored on the owner so the subscription is dropped with it |
| `CancellationToken` | A cancel signal for a background task | Cancelled on view close, route change and sign-out |

The failure mode this prevents: a background task holds a strong `Entity<T>`,
the user closes the window, the entity is kept alive by the task, and every
later update writes into a view nobody can see — a leak, or a panic when the
entity is dropped out from under the task.

## Render purity (§4.1)

`render(&mut self, window: &mut Window, cx: &mut Context<Self>)` builds the
element tree for one frame. It is called often — 60 fps or more during a
scroll — so it must be cheap and side-effect free:

- Read state that was computed before the frame.
- Apply theme tokens; do not parse a color string per row.
- Wire actions and listeners; do not fetch.
- Never: read a file, query SQLite, call HTTP, sort a large collection or
  format an expensive string.

The lint pack calls this `blocking-io-in-ui-thread`; the playbook calls it
anti-pattern 1 (§21 item 1).

## Actions and keymaps (§4.1)

```text
#[derive(Clone, PartialEq, gpui::Action)]
struct SelectLead { lead_id: String }
```

- Define actions as typed structs. A payload-carrying action replaces a
  stringly-typed command bus.
- Register key sequences in a keymap context (global, window, workspace,
  editor/input, modal) so the same shortcut is discoverable everywhere.
- Handle them with `.on_action(...)` on the view that owns the behaviour, not
  with raw key-code `if/else` chains in leaf widgets.
- Menu items, keyboard shortcuts and command-palette entries all dispatch the
  same action (§20 item 2).

## The foreground/background split (§4.2)

```text
  FOREGROUND (App / Window / Context<V> / Render / Actions)
    owns entities, views, focus handles, keybindings, theme, UI state
      ▲                              │
      │ cx.update / AsyncApp         │ channel / event bridge
  BACKGROUND (cx.background_spawn + a tokio runtime)
    SDK calls, token refresh, SSE/WebSocket loops, polling,
    SQLite queries and migrations, outbox sync, file I/O,
    Ed25519 and SHA-256, search, indexing, export, JSON parsing
```

| Call | Use it for | Do not use it for |
|---|---|---|
| `cx.background_spawn(...)` | CPU-bound or blocking work: parsing, crypto, hashing, SQLite, file I/O | Work that must touch an entity |
| `cx.spawn(...)` | GPUI-integrated async tasks that update entities when they finish | Blocking calls |
| `tokio` bridge | SDK, SSE, WebSocket, timers, background services | Anything that blocks the event loop |

Rules that follow:

- **Bounded channels with explicit backpressure.** `mpsc` / `watch` /
  `broadcast` channels have a capacity; a slow consumer applies backpressure
  rather than growing an unbounded queue (§4.2, §13.1).
- **Cancel on close.** Every task takes a `CancellationToken` that is
  cancelled when the view closes, the route changes or the user signs out, so
  an in-flight request cannot mutate state after the user left (§4.2,
  §21 item 3).
- **Store subscriptions.** `cx.observe` and `cx.subscribe` return a
  `Subscription`; store it on the owning struct so it is dropped with it.

## Virtualization (§3.2, §4.1)

Elements are built per frame and laid out per frame. A log view with 50,000
rows that builds 50,000 rows per frame will not hold 60 fps.

- Use a virtualized or windowed list element; only the visible window plus a
  small overscan buffer is built.
- Keep the row element cheap: no formatting, no allocation-heavy layout, no
  per-row observers.
- Measure it: a frame/layout benchmark over a 50,000-row dataset is part of
  the perf gate (§17.1, §18.1).

## The gpui 0.2.2 API surface

GPUI is pre-1.0 and its API moved between releases (§1.1). These are the
shapes that hold for the pinned `gpui` 0.2.2 line. A snippet copied from a
Zed-internal example or from a blog post usually does **not** compile against
it.

| What | 0.2.2 shape | Notes |
|---|---|---|
| Entry point | `Application::new().run(\|cx: &mut App\| { ... })` | The closure receives `&mut App`; that is where windows, actions and the root view are registered |
| Render | `fn render(&mut self, window: &mut gpui::Window, cx: &mut Context<Self>) -> impl IntoElement` | Three parameters, including the window. A two-parameter `render` is a different API generation |
| Elements | `gpui::div()` | The basic block element; style it with the fluent methods rather than by building a custom element |
| Traits | `use gpui::prelude::*;` | Imports the traits (`IntoElement`, `Render`, `Interactive`) only — not the whole API surface |
| Headless | `Application::headless()` | Runs the app loop without a GPU window; this is what the headless core and E2E harness use (§17.1, §20 item 1) |
| Tests | `#[gpui::test]` with `TestAppContext` | The GPUI test harness for entities, actions and view state |

Because the API churns, keep GPUI behind your own `ui_kit` widgets and
re-export what the app uses. A `gpui` bump then touches one crate, not the
whole workspace, and the compatibility gate has something to compare (§1.1,
§18.1).

The shapes together, on the pinned line:

```rust
use gpui::prelude::*;
use gpui::{App, Application, Context, IntoElement, Render, TestAppContext, Window};

pub fn main() {
    Application::new().run(|cx: &mut App| {
        cx.open_window(WindowOptions::default(), |window, cx| {
            cx.new(|cx: &mut Context<ProjectsView>| ProjectsView::new(cx))
        });
    });
}

impl Render for ProjectsView {
    fn render(&mut self, _window: &mut Window, _cx: &mut Context<Self>) -> impl IntoElement {
        div().children(self.rows())
    }
}

#[gpui::test]
fn renders_the_list() {
    let mut cx = TestAppContext::default();
    let view = cx.new(|_cx: &mut Context<ProjectsView>| ProjectsView::new());
    assert!(view.read(&cx).rows().is_empty());
}
```

Note the details that differ from the older, Zed-internal examples: the
three-parameter `render`, `gpui::div()` instead of a custom element type,
`gpui::prelude::*` for the traits only, and `Application::headless()` for
the windowless run the headless-core tests use (§20 item 1, §17.1).

## Rules this digest feeds

| Rule | Sections | What it fires on |
|---|---|---|
| `foreground-thread-blocking` | §4.1, §4.2 | Blocking work on the foreground thread instead of `cx.background_spawn` |
| `blocking-io-in-ui-thread` | §4.1, §5.3 | File or database I/O inside `impl Render` |
| `entity-lease-misuse` | §4.1, §4.2, §21 | A strong `Entity` captured by a long-lived task, or a re-entrant update of the same entity |
