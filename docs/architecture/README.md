# beautiful-desktop-gpui - Architecture Diagrams

Rendered with [Archify](https://github.com/tt-a1i/archify). Each entry is a standalone,
explorable HTML page (inline SVG, dark/light themes, live motion) paired with its source
JSON and an SVG export. The set documents the GPUI desktop contract this repository
teaches and enforces: the hex layer split and the `layer-boundary` wall, the
foreground/background thread rule and `WeakEntity` leases, the closed `UiStatus` set,
keychain-only secrets, deep-link validation and signed updates, together with the
delivery mechanism: three Agent Skills, a stdlib-only lint pack and the check gates that
prove every rule fires.

| Diagram | Type | What it shows | JSON | HTML | SVG |
|---|---|---|---|---|---|
| c4-containers | architecture | Container view: the delivery side (the three Agent Skills, the stdlib lint pack and the check gates) against the taught GPUI app of six hex layers, which reaches the Backend API and the OS keyring through ports | [json](c4-containers.json) | [html](c4-containers.html) | [svg](c4-containers.svg) |
| services-slices | architecture | The hex layer topology: `gpui_app` as composition root over `ui_kit`, `core_application`, `core_domain`, `services` and `platform`, dependencies pointing inward, with the `layer-boundary` wall and the fixture harness as its proof | [json](services-slices.architecture.json) | [html](services-slices.architecture.html) | [svg](services-slices.architecture.svg) |
| auth-algorithm | workflow | The credential and trust algorithm as taught: OAuth PKCE into the OS keyring through the `SecretStorePort`, the server as the authority, `401` is not `403` and the single-flight refresh; the card states that no executable auth exists in this repository | [json](auth-algorithm.workflow.json) | [html](auth-algorithm.workflow.html) | [svg](auth-algorithm.workflow.svg) |
| outbox-algorithm | workflow | The async delivery path as taught: the `cx.background_spawn` outbox sync with a `WeakEntity` lease over the view, cancellation and idempotent replay that never double-applies; the card flags the taught contract | [json](outbox-algorithm.workflow.json) | [html](outbox-algorithm.workflow.html) | [svg](outbox-algorithm.workflow.svg) |
| auth-sequence | sequence | Auth in time: the OIDC/PKCE exchange from the view to the services layer, the secret into the OS keyring and the single-flight refresh beyond the trust boundary, ending in exactly one `UiStatus` outcome | [json](auth-sequence.sequence.json) | [html](auth-sequence.sequence.html) | [svg](auth-sequence.sequence.svg) |
| outbox-sequence | sequence | The outbox sync in time: the lease taken, one transaction and one idempotent delivery, work off the foreground thread, and failure as a state rather than a crash | [json](outbox-sequence.sequence.json) | [html](outbox-sequence.sequence.html) | [svg](outbox-sequence.sequence.svg) |
| database-dataflow | dataflow | Where the data goes: local persistence split across the SQLite database, the OS keyring and policy state behind the `services` and `platform` ports, with the domain as the owner of the rules and the trust boundary past which data must not move | [json](database-dataflow.dataflow.json) | [html](database-dataflow.dataflow.html) | [svg](database-dataflow.dataflow.svg) |
| runtime-lifecycle | lifecycle | The `UiStatus` state machine: the closed set of renderable states a view cannot escape, recoverable failures as transitions, and `NotFound` folded into the Error family to fit the readability budget (as the card notes) | [json](runtime-lifecycle.lifecycle.json) | [html](runtime-lifecycle.lifecycle.html) | [svg](runtime-lifecycle.lifecycle.svg) |

The diagrams are conceptual and source-backed: every component, boundary and edge traces
to this repository's [`README.md`](../../README.md), to
[`skills/gpui-best-practices/references/gpui-execution-model.md`](../../skills/gpui-best-practices/references/gpui-execution-model.md)
and to [`lints/README.md`](../../lints/README.md). The repository is a skills pack, not a
running application, so two roles are adapted rather than invented: **auth** maps to the
credential and trust boundary the playbook teaches (OAuth PKCE into the OS keyring via
the `SecretStorePort`, single-flight refresh) and **outbox** maps to the
`cx.background_spawn` outbox sync with a `WeakEntity` lease, cancellation and idempotent
replay; both are flagged as taught contracts in the diagram cards. The **database** role
is local persistence (SQLite, keyring, policy state) with no runtime of its own.

Authored with Archify, sibling set of the facta Beautiful series.
