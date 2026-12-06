# Architecture and layers

Digest of `PLAYBOOK_DESKTOP_GPUI.md` §5.1–§5.4, §6 and §7. The layer
boundaries are the part of the GPUI contract that a code reviewer can check
mechanically; the rest of the pack assumes them.

## The dependency rule (§5.1)

```text
  INBOUND ADAPTERS (UI & triggers)
    GPUI views (Render) · Actions & keymaps · ViewModels
    Deep-link / URL router · tray, menu, notification, protocol handlers
                    │  call commands, observe state
                    ▼
  APPLICATION (use cases & ports)
    Command & query use cases · port traits · policy resolver
    sync/outbox · permission UX helper · session & realtime orchestrators
                    │  depend on abstractions
                    ▼
  DOMAIN (pure Rust core)
    Entities · value objects · business invariants · events
    (zero GPUI, zero HTTP, zero SQL, zero OS/filesystem imports)
                    ▲
                    │  implement port traits
  OUTBOUND ADAPTERS & PLATFORM
    SDK client (reqwest/tower) · SSE/WS/polling · SQLite · OS keyring
    updater · policy readers · telemetry · platform/{macos,linux,windows}
```

Dependencies point inward. The domain knows nothing about the framework; the
framework knows everything about the domain.

## The layer table (§5.2)

| Layer | May depend on | Must not depend on |
|---|---|---|
| `domain` | `std`, `thiserror`, `serde` (only when events need it), internal IDs | `gpui`, `reqwest`, `tokio`, `rusqlite`/`sqlx`, `keyring`, `directories`, OS crates |
| `application` | `domain`, `contracts`, port traits, async primitives (channels, cancellation tokens) | concrete GPUI views, concrete HTTP/SQL/keyring implementations, OS APIs |
| `viewmodels` / `ui` | `application` use cases and DTOs, `contracts`, `gpui`, theme tokens | direct `reqwest`/SQL calls that bypass use cases, authorization logic |
| `infrastructure` | `application` ports, `contracts`, `sdk`, `platform`, `tokio`, `reqwest`, `rusqlite`, `keyring`, crypto crates | GPUI view trees, UI styling |
| `platform` | OS APIs behind `#[cfg(target_os = ...)]`, `directories`, `keyring`, window/shell/notification helpers | `domain`, `application`, UI views |
| `contracts` | `serde`, `schemars`, validation types, error/route/event definitions | adapters, UI views, runtime state |

Two failure modes to watch for:

- **The domain grows a framework dependency.** A `use gpui::` in
  `core_domain` means the business rule can no longer be tested without a
  GPU runtime. The lint rule `layer-boundary` fires on exactly this.
- **The view grows an infrastructure dependency.** A `use rusqlite::` or
  `use reqwest::` next to `use gpui::` means the screen talks to the
  database directly, bypassing the use case that owns the rule. Same rule,
  second half.

## The ViewModel contract (§5.3)

Every screen or panel has a ViewModel: an entity or state struct paired with
the GPUI view. It exposes exactly four things:

1. **An explicit status.**

   ```text
   UiStatus = Loading | Ready | Empty
            | Forbidden { required_permission: Option<String> }
            | NotFound | Offline
            | Error { code, message, correlation_id }
            | PolicyBlocked { reason }
   ```

   All eight arms are mandatory. A ViewModel that cannot express
   `Forbidden` renders a blank screen where the user should see "you need
   permission X"; one that cannot express `PolicyBlocked` renders a normal
   screen where IT has disabled the feature.

2. **Typed state data.** Read-only view data: IDs, labels, formatted values,
   pagination metadata, selection state, form drafts and validation errors,
   the sync/outbox badge.

3. **Explicit commands.** `refresh()`, `retry()`, `select_item(id)`,
   `submit_form()`, `update_stage(target_stage)`, `dismiss_banner()` — as
   methods or as dispatched typed actions.

4. **No business rules in the view.** A view never computes a permission
   decision, a retry backoff, an outbox enqueue or an API URL. It renders
   state and dispatches actions.

## Vertical slices (§5.4)

A slice spans the domain, the application, the services and the view, and
aligns with a backend slice and a URL module. One test tree per slice.

| Slice | URL / domain scope | Test tree |
|---|---|---|
| `identity` | auth, session, profile, tenant selection | `tests/identity/desktop-gpui/` |
| `projects` | `/app/projects`, `/partner/projects` | `tests/projects/desktop-gpui/` |
| `funnels` | `/app/funnels`, leads and stages | `tests/funnels/desktop-gpui/` |
| `campaigns` | `/app/campaigns` | `tests/campaigns/desktop-gpui/` |
| `tenants` | `/admin/tenants`, users and roles | `tests/tenants/desktop-gpui/` |
| `usage_billing` | `/admin/usage`, `/admin/billing` | `tests/usage_billing/desktop-gpui/` |
| `settings_policy` | preferences, diagnostics, policy status | `tests/settings_policy/desktop-gpui/` |
| `updater` | manifest verification, channels, staged apply | `tests/updater/desktop-gpui/` |

The URL grammar is shared across clients: `/{user_type}/{module}/{resource}[/{id}[/{subresource}]]`
with `user_type` in `app`, `admin`, `partner`. `user_type` selects chrome,
routes and guards; it never selects authorization (§8.1, §13.1).

## The workspace layout (§6)

```text
Cargo.toml (workspace)   Cargo.lock   rust-toolchain.toml   clippy.toml   deny.toml
contracts/v1/            error-taxonomy, permissions, routes, realtime, policy, manifest
crates/
  app_contracts/         types and validators derived from /contracts
  sdk/                   generated typed client: client, middleware, error_mapper, pagination
  core_domain/           ids, session, funnel, project, outbox, events
  core_application/      ports/, use_cases/, realtime_machine.rs
  services/              sdk_adapter, auth_oidc, keyring_store, sqlite_store,
                         fs_lock, realtime_{sse,ws,poll}, policy_loader,
                         updater_service, telemetry_service
  platform/              traits.rs + macos/ linux/ windows/
  ui_kit/                tokens, theme, status_view, virtual_list, modal, a11y
  gpui_app/              main, app_bootstrap, actions, router, window_manager,
                         watchdog, viewmodels/, views/
  xtask/                 contract checks, codegen checks, packaging helpers
packaging/{windows,macos,linux}/
scripts/                 ci-check, build-target, sign-artifacts,
                         make-update-manifest, run-e2e
tests/_platform/{architecture,contracts,realtime,storage,policy,updater,security,perf}/
tests/<slice>/desktop-gpui/{unit,integration,contract,e2e}/
docs/{adr,support-matrix.md,admin-guide.md,permissions-register.md,runbooks}/
```

`ui_kit` is where the GPUI-specific surface lives: theme tokens, the shared
status renderer, the virtualized list and the accessibility helpers. When
`gpui` is bumped, `ui_kit` and `gpui_app` absorb the change; the domain and
application crates do not (§1.1).

## The generated SDK pipeline (§7.2)

Every call goes through the same seven steps, in this order:

1. **Host and scheme guard.** Reject any endpoint outside the configured
   base URLs or the enterprise allowlist; require HTTPS, except an explicit
   loopback in development and test configurations.
2. **Correlation and client headers.** `X-Correlation-Id` per request or
   operation, `X-Request-Id`, and
   `X-Client: desktop-gpui/<version> (<os>; <arch>)`.
3. **Tenant context.** Attach `X-Tenant-Id` when a tenant is active and
   validate tenant consistency on the response.
4. **Authentication and single-flight refresh.** Inject the bearer token
   from in-memory session state. On `401`, coordinate **one** refresh
   attempt across all in-flight requests, replay the original request once
   on success, and transition to unauthenticated on failure. N concurrent
   refreshes are a thundering herd against the identity provider.
5. **Idempotency.** Attach `Idempotency-Key` to every mutating request
   (`POST`, `PUT`, `PATCH`, `DELETE` and action endpoints), so a retry or an
   outbox replay never double-applies a side effect.
6. **Bounded retries with jitter.** Retry transient transport errors, `429`
   (honoring `Retry-After`) and `5xx` on idempotent operations, with
   exponential backoff, jitter, and an explicit total timeout and
   cancellation bound.
7. **Error normalization.** Convert non-2xx responses and network failures
   into typed `AppError` values, surfacing `UpgradeRequired` when the server
   demands a newer client.

Long operations (`202 Accepted`) are tracked by operation ID and polled with
a capped backoff or awaited through realtime operation events until a
terminal state, so the user can navigate away and come back (§7.3).
Pagination is cursor-based; results are streamed or windowed rather than
loaded whole (§7.3).

## Rules this digest feeds

| Rule | Sections | What it fires on |
|---|---|---|
| `layer-boundary` | §5.1, §5.2 | A domain crate importing `gpui`/`reqwest`/`rusqlite`, or a view importing `rusqlite`/`sqlx`/`reqwest` |
| `ui-status-complete` | §5.3, Appendix B | A `UiStatus` enum missing one of the eight renderable states |
