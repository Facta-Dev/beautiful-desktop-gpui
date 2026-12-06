# Testing and contracts

Digest of `PLAYBOOK_DESKTOP_GPUI.md` §17–§19 and §22. The GPUI test story
has one idea at its centre: the business core runs **headless**, so most
tests never open a window; the window is the part you test last, on a real
OS, with a real display server.

## Headless core, thin shell (§17.1, §20 item 1)

Use cases, state machines and ViewModel transitions are exercised without a
GPU window. `Application::headless()` runs the application loop with no
window, and `#[gpui::test]` with a `TestAppContext` drives entities,
actions and view state directly.

That split is what makes the suite fast and deterministic:

- A ViewModel test asserts a state transition — `Loading` to `Ready`, or
  `Ready` to `Forbidden { required_permission }` — with no rendering, no
  compositor and no timing dependency.
- The E2E layer, which does open windows, stays small enough to run on every
  OS on every PR.

## The six test layers (§17.1)

| Layer | What it covers | Where it lives |
|---|---|---|
| **Unit** | Domain entities, state transitions, validation rules, outbox logic; use cases against deterministic fakes (fake clock, fake token store, fake repositories, fake realtime, fake policy); every `UiStatus` mapping | `crates/core_domain`, `crates/core_application`, `tests/<slice>/desktop-gpui/unit/` |
| **Integration** | The SDK against `wiremock` (auth header, `X-Tenant-Id`, `X-Correlation-Id`, single-flight `401` refresh and replay, `Idempotency-Key`, `Retry-After` on `429`, `5xx` backoff, `UpgradeRequired`); real temporary SQLite databases (migrations, corruption recovery, cache eviction, outbox replay and conflicts); mock SSE and WebSocket streams; file locks; policy loaders | `crates/sdk`, `crates/services`, `tests/<slice>/desktop-gpui/integration/` |
| **Contract** | `contracts/v1/*.json` schemas and fixtures; route builders; permission identifiers; error-taxonomy mappings; realtime envelopes | `tests/_platform/contracts/` |
| **E2E** | Full workflows: PKCE and device-code login, workspace and funnel flows, deep-link handling, offline-to-online outbox sync, realtime updates, policy lock and kill switch, GPU safe-mode fallback | `tests/<slice>/desktop-gpui/e2e/` |
| **Perf and soak** | Startup latency, virtualized list frame and layout cost, realtime burst throughput and coalescing, long-running memory and handle soak | `tests/_platform/perf/` |
| **Security and property** | Path containment and symlink traversal, deep-link scheme and host rejection, log and bundle redaction, manifest tamper and downgrade rejection, `proptest` and `cargo-fuzz` targets for the SSE, deep-link, route, manifest and policy parsers | `tests/_platform/security/` |

## The E2E matrix (§17.1)

Two harnesses, both required:

- **Deterministic headless / controller E2E.** Drives the app through its
  actions and asserts on state, not on pixels.
- **OS-native GUI E2E.** Runs the real window on Linux **under X11 and under
  Wayland** (`xvfb-run` or a headless compositor where available), on macOS
  and on Windows.

Skipping the Linux X11/Wayland pair, or the Windows run, means shipping a
desktop app whose most-used platforms are untested (§12.2, §21 item 10).

## Cross-OS and CI gates (§18.1)

| Workflow | What it does |
|---|---|
| `pr-ci.yml` | `cargo fmt --check`, `cargo clippy --workspace --all-targets -- -D warnings`, architecture and contract checks, unit and integration tests |
| `cross-os-build.yml` | Release builds on Linux (`x86_64`, `aarch64`), macOS (`aarch64`, `x86_64`) and Windows (`x86_64`, `aarch64`), always with `--locked` |
| `e2e-and-perf.yml` | Slice E2E suites, the realtime, storage, policy and updater suites, security tests, and the performance checks |
| `release.yml` | Signs the artifacts per OS, notarizes and staples macOS, generates SBOMs and checksums, builds and signs the Ed25519 update manifest, and supports a staged rollout (`canary` → `beta` → `stable`) with rollback runbooks |

The lockfile is committed and every build uses `--locked`. An unlocked build
in CI can resolve a different dependency set than the one you tested.

`cargo deny check` runs against `deny.toml` (advisories, licenses, bans,
sources), and the release gate additionally requires an SBOM (§18.2).

## Performance budgets (§3.2)

| Profile | Cold start to first frame | Idle RSS (one window) | Frame pacing |
|---|---|---|---|
| Floor (2 vCPU, 1366×768) | ≤ 1.5 s | ≤ 120–180 MB | 60 fps target, input-to-paint ≤ 16–25 ms |
| Typical (4–8 vCPU, 1080p) | ≤ 800 ms | ≤ 150–240 MB | 60–120 fps, input-to-paint ≤ 10–16 ms |
| High-DPI / workstation | ≤ 800 ms | ≤ 200–320 MB | 120 fps, input-to-paint ≤ 8–16 ms |

Plus: an 8-hour soak with no monotonic memory growth; a 1,000 events/sec
realtime burst coalesced so the UI thread keeps up; and 50,000+ rows rendered
through a virtualized viewport rather than 50,000 layout nodes.

A regression past a budget fails the build. A budget nobody measures is a
wish.

## Working with agents on a GPUI codebase (§19)

- Require domain logic in `core_domain`, orchestration and ports in
  `core_application`, external I/O in `services` or `platform`, and GPUI
  views and actions in `gpui_app` / `ui_kit`.
- Tell the agent not to hold entity borrows across `.await`, not to block
  the UI thread with synchronous I/O, and to clean up subscriptions and
  cancellation tokens.
- Require unit, integration, contract and E2E tests with every feature or
  bug fix, and keep `contracts/v1/` and `docs/` in sync.
- Keep credentials, signing material and production customer data out of
  prompts, fixtures and test logs.

## The release-readiness checklist (§22.2)

- [ ] `Cargo.lock` committed; `cargo build --locked --release` succeeds on
      Linux, macOS and Windows.
- [ ] `cargo fmt --check`, `cargo clippy --workspace --all-targets -- -D
      warnings`, `cargo deny check`, and every test layer pass.
- [ ] Platform artifacts are signed (Authenticode / Developer ID with
      notarization and stapling / Linux package and release signatures) and
      the signatures are verified.
- [ ] SBOM, checksums and the Ed25519-signed update manifest are generated
      and verified.
- [ ] The rollback procedure, the runbooks and
      `docs/support-matrix.md` are current.

## Rules this digest feeds

| Rule | Sections | What it fires on |
|---|---|---|
| `blocking-io-in-ui-thread` | §4.1, §21 | I/O or SQL inside `impl Render` — the symptom a headless ViewModel test prevents |
| `ui-status-complete` | §5.3, Appendix B | A `UiStatus` enum missing a state the view must render |
