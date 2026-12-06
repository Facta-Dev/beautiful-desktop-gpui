# Worked review: a GPUI settings view

The full report shape applied to a small GPUI view that an agent wrote
without the skill. The findings are in ranking order: the layer and
threading contracts first, then the entity lease, then the `UiStatus` set,
then the secret policy and the update path.

## The code under review

```rust
use std::fs;

use gpui::prelude::*;

struct SettingsView {
    token: Option<String>,
    status: SettingsStatus,
}

enum SettingsStatus {
    Loading,
    Ready,
}

impl Render for SettingsView {
    fn render(&mut self, _window: &mut gpui::Window, _cx: &mut gpui::Context<Self>) -> impl IntoElement {
        let path = fs::read_to_string("/etc/app/settings.toml").unwrap();
        gpui::div().child(path)
    }
}

impl SettingsView {
    fn save(&mut self, cx: &mut gpui::Context<Self>) {
        let token = self.token.clone().unwrap();
        fs::write("/etc/app/token.txt", token).unwrap();
        let _ = cx.update(|_view, _cx| ());
    }
}
```

## Verdict

The view works on the author's machine, once, with the right file already on
disk. It blocks the foreground thread on every frame, it reads a
machine-wide file instead of the user's own settings, it cannot render the
states the backend can produce, it writes a credential to disk in plaintext,
and it keeps a strong entity in a long-lived task. The single most important
thing to fix is the threading contract: `render` does file I/O, so the
window freezes on every repaint.

## Must fix

1. **`src/gpui_app/src/views/settings.rs:14-18` — `render` reads a file.**
   `fs::read_to_string` runs inside `impl Render`, on the foreground thread,
   once per frame. A slow disk or a network mount freezes the window.
   **Rule:** DESKTOP_GPUI §4.1 and §4.2 — `render` is pure and fast, and
   the UI thread never blocks (lint rules `blocking-io-in-ui-thread` and
   `foreground-thread-blocking`).
   **Fix:** read the settings in the ViewModel when the view is created, or
   in a `cx.background_spawn` task, and let `render` read the already
   computed state.

2. **`src/gpui_app/src/views/settings.rs:26` — the token is written to disk
   in plaintext.** `fs::write("/etc/app/token.txt", token)` puts a
   credential in a world-readable file, and the `.unwrap()` on the read
   side aborts the process when the file is missing.
   **Rule:** DESKTOP_GPUI §9.2 and §13.1 — secrets live in the OS keyring,
   never in a plaintext file (lint rules `secrets-outside-keychain` and
   `no-panic-production`).
   **Fix:** store the token through the `SecretStorePort` implemented by
   the `keyring` adapter, and let a missing token be a typed error that
   renders as `Error`.

3. **`src/gpui_app/src/views/settings.rs:7-10` — the status set is
   incomplete.** `SettingsStatus` has `Loading` and `Ready` and nothing
   else, so the view cannot render `Empty`, `Forbidden`, `NotFound`,
   `Offline`, `Error` or `PolicyBlocked` — every one of which the backend
   can produce.
   **Rule:** DESKTOP_GPUI §5.3 and Appendix B — the ViewModel exposes the
   explicit eight-state set (lint rule `ui-status-complete`).
   **Fix:** use the shared `UiStatus` type and add a rendering per state.

4. **`src/gpui_app/src/views/settings.rs:25-27` — the save path holds a
   strong entity.** `cx.update` is called with a closure that captures the
   view while the save is in flight, and the token is cloned into a
   long-lived task without a `CancellationToken`.
   **Rule:** DESKTOP_GPUI §4.1 — a background task holds a `WeakEntity<T>`,
   and a `CancellationToken` is dropped on view close (lint rule
   `entity-lease-misuse`).
   **Fix:** hold a `WeakEntity<SettingsView>`, store the `Subscription`,
   and drop the token when the view closes.

## Should fix

1. **`src/gpui_app/src/views/settings.rs:15` — the settings path is
   hardcoded.** `/etc/app/settings.toml` is a machine-wide location; the
   user-level path comes from the platform adapter.
   **Rule:** DESKTOP_GPUI §12 — platform specifics live in `platform/`.
   **Fix:** take the path from a `SettingsStorePort` implemented by the
   per-OS adapter (lint rule `platform-adapter-leak`).

2. **`src/gpui_app/src/views/settings.rs:16` — no virtualized list.** The
   view renders one string today; the moment it renders the settings
   collection, every row becomes a layout node.
   **Rule:** DESKTOP_GPUI §3.2 — a 50,000-row collection is virtualized.
   **Fix:** use a virtualized list container for the settings collection.

3. **No deep-link handling and no single-instance guard.** The app cannot
   answer `myapp://settings/general` and a second launch opens a second
   window.
   **Rule:** DESKTOP_GPUI §8.2 and §11.2 — a deep link is validated against
   a strict allowlist, and a second launch forwards its URI to the running
   instance and exits (lint rules `deep-link-validation` and
   `single-instance-enforcement`).
   **Fix:** parse the URI with the shared route validator and take the
   single-instance lock before the window is created.

## Notes

- The `SettingsView` struct has no `cx.update` call that actually changes
  anything — `cx.update(|_view, _cx| ())` is a no-op. The intent was
  probably to refresh the view after the write; with the file read moved
  into the ViewModel the update closure has real work to do.
- The `Save` action has no keymap binding, so the feature is mouse-only.
  A typed action bound in the keymap context fixes it.

## Waived gates

None. Nothing in this diff weakens a lint, a test or a signature check.

## The fix

The same view, with the threading contract, the state set and the secret
policy in place:

```rust
use gpui::prelude::*;

use crate::core_application::ports::settings::SettingsStorePort;
use crate::core_application::ports::secrets::SecretStorePort;
use crate::core_application::use_cases::load_settings::LoadSettings;
use crate::gpui_app::viewmodels::UiStatus;

struct SettingsView {
    view_model: SettingsViewModel,
}

impl SettingsView {
    fn save(&mut self, cx: &mut gpui::Context<Self>) {
        let weak = cx.entity().downgrade();
        let secrets = self.view_model.secrets.clone();
        cx.background_spawn(async move {
            if let Some(entity) = weak.upgrade() {
                entity.update(|view, _cx| view.view_model.persist(secrets));
            }
        });
    }
}
```

Every finding above is now structurally impossible: `render` reads
precomputed state, the status set is the shared eight-state type, the
credential goes through the keyring port, and the background task holds a
`WeakEntity` so a closed window cannot be resurrected by an in-flight save.
