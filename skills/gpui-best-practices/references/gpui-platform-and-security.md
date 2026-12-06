# Platform adapters and security

Digest of `PLAYBOOK_DESKTOP_GPUI.md` §12, §13.1–§13.2 and §9.2. The OS
mechanics and the threat model are the same subject: what the app does when
the machine, the driver or the attacker misbehaves.

## The adapter boundary (§12)

All OS-specific logic lives in `crates/platform/src/{macos,linux,windows}/`
behind traits in `traits.rs` (`PlatformPaths`, `PlatformShell`,
`PlatformNotifications`, `PlatformTray`, …). A core module that branches on
the OS is a finding: rule `platform-adapter-leak`.

| Concern | macOS | Linux | Windows |
|---|---|---|---|
| Paths | `~/Library/Application Support`, `~/Library/Caches`, `~/Library/Logs` | `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_CACHE_HOME`, `XDG_STATE_HOME`, `XDG_RUNTIME_DIR` | `%APPDATA%`, `%LOCALAPPDATA%`, `%PROGRAMDATA%` |
| Policy | `/Library/Managed Preferences/<bundle-id>.plist`, `/Library/Application Support/<App>/policy.json` | `/etc/<app>/policy.json`, optional `policy.d/*.json` | `%PROGRAMDATA%\<App>\policy.json`, `HKLM\SOFTWARE\Policies\<Vendor>\<App>` |
| Graphics | Metal, Retina scaling, CoreText | Vulkan/wgpu/Blade, `font-kit` | DirectX/wgpu, DirectWrite |
| Input | `Cmd` alongside logical actions, native IME | IME via ibus/fcitx, clipboard and primary selection | Win32 IME, DPAPI/Credential Manager |
| Deep-link registration | `Info.plist` URL scheme | `.desktop` MIME handler | registry protocol handler |
| Notifications | `UNUserNotificationCenter` | D-Bus / desktop notifications | AppUserModelID |
| Update staging | atomic `.app` swap | atomic binary replacement | staged swap on restart, out-of-process updater |

### X11 and Wayland are not the same platform (§12.2, §21 item 10)

Linux parity is tested **twice**: once under X11 and once under Wayland.
They differ in window decorations, fractional scaling, the clipboard versus
the primary selection, IME behaviour, global shortcut registration and
xdg-desktop-portal availability. A feature that works on X11 and breaks on
Wayland is the classic way a Linux desktop app ships broken.

### The Windows executable lock (§12.3, §16.2)

Windows will not let you overwrite a `.exe` that is currently running. A
self-update on Windows therefore:

1. downloads the artifact into a staging directory,
2. verifies its SHA-256 digest and size,
3. replaces the binary on the next launch, or hands off to an out-of-process
   updater step,
4. and cleans up the staged binaries reliably — an orphaned staging
   directory full of signed binaries is a disk leak and a supply-chain
   surface.

Also handle drive letters, UNC paths, long-path conventions and the reserved
DOS device names (`CON`, `PRN`, `AUX`, `NUL`, `COM1..9`, `LPT1..9`).

## The threat model (§13.1)

| Threat | Scenario | Mandatory mitigation |
|---|---|---|
| Malicious deep link | An external link opens the app with a crafted URI | Strict URI allowlist and parser validation; reject untrusted schemes and hosts; require confirmation for actions |
| Path traversal | A crafted export or import path escapes the target folder | `canonicalize()` the path and verify root containment before any file I/O |
| Command / shell injection | External input reaches a shell string | No shell invocation; explicit argument arrays (`Command::args`) and validated inputs |
| Token exposure | Secrets leak into logs, temp files or crash dumps | OS keyring or memory only; redaction filters on logs and diagnostics; never log headers or tokens |
| Supply-chain compromise | A malicious or vulnerable crate, build script or action | Committed `Cargo.lock`; build with `--locked`; `cargo-deny`; pinned action versions; SBOMs |
| Update hijacking or downgrade | An attacker serves a modified binary or an old vulnerable build | Ed25519 manifest signature, SHA-256 digest, target match, monotonic version |
| Server-side authorization bypass | The user edits local role or permission state | Client checks are UX hints only; enforce auth, tenant, RBAC and ownership on the backend |
| Denial of service via unbounded data | A huge SSE event, a huge JSON payload, 100k unvirtualized rows | Payload and line size caps, bounded channels and caches, virtualized rendering |

## Safe Rust and hygiene (§13.2)

- `#![deny(unsafe_code)]` in `core_domain`, `core_application`,
  `app_contracts`, `sdk`, `ui_kit` and `gpui_app`.
- Where `unsafe` is unavoidable — an FFI boundary, a GPU handle, a platform
  call — it lives in `platform/`, is minimal, is wrapped in a safe
  abstraction, carries an explicit `// SAFETY:` invariant naming the
  precondition it relies on, and is reviewed by the security and platform
  owners. Rule `unsafe-gpu-resource-leak`.
- **GPU handles are owned.** A texture, surface or buffer is owned by an
  entity with an explicit drop path, not allocated per frame and abandoned.
  A handle allocated in `render` and dropped by the frame loop is a leak
  under sustained load.
- No `.unwrap()`, `.expect()`, `panic!`, `unreachable!` or `todo!` in
  production paths — `main`, services, adapters, views, async tasks.
  Propagate with `?` and a `thiserror` enum, and surface the failure as
  `UiStatus::Error`. Rule `no-panic-production`.
- Strict timeouts on every network request, external process call and lock
  acquisition. A desktop app that hangs forever has no error state to show.

## Path containment (§13.1)

Any path that came from a user, a file picker, a deep link, a server string
or an environment variable is untrusted:

1. Build the candidate path with `PathBuf`, never by string concatenation.
2. `canonicalize()` it — this resolves `..` and symlinks.
3. Check `starts_with()` against the permitted root, also canonicalized.
4. Only then read or write.

Note the order: canonicalizing the root too, otherwise a root that is itself
a symlink makes every comparison fail or, worse, compare against a path the
attacker controls.

## The keyring contract (§9.2)

| Secret | Where it lives | Rule |
|---|---|---|
| Access token | Memory in the session service; wiped on sign-out, revocation or idle lock | never persisted |
| Refresh token | The OS keyring through `SecretStorePort` | rule `secrets-outside-keychain` |
| Authorization code, PKCE verifier | Memory, cleared as soon as the exchange finishes | never logged |
| Signing key, manifest public key | Compiled into the binary (public) or the platform keystore (private) | never in a config file |
| Bearer header | Injected by the SDK middleware | never logged, never in a `bug-report` bundle |

If the OS keyring is unavailable or locked — a headless Linux session, a
minimal desktop, a locked keyring daemon — the app reports a clear, non-fatal
diagnostic in `doctor` and asks the user to unlock it. It does **not** fall
back to a plaintext file (§9.2, §14.3).

## Rules this digest feeds

| Rule | Sections | What it fires on |
|---|---|---|
| `platform-adapter-leak` | §1.2, §12 | `#[cfg(target_os = ...)]` or an OS API outside `platform/` |
| `unsafe-gpu-resource-leak` | §13.2, §15.2 | `unsafe` outside `platform/` without a `// SAFETY:` invariant, or a GPU handle with no drop path |
| `no-panic-production` | §13.2, §21 | `.unwrap()`, `.expect()`, `panic!` or `unreachable!` in a production path |
| `secrets-outside-keychain` | §9.2, §13.1 | A token written to a config file or logged through a tracing field |
