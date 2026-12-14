<p align="center">
  <img src="assets/icon.png" alt="Beautiful Desktop GPUI: a GPU-rendered window frame over a Taffy layout grid, with an entity node wired into the scene" width="160">
</p>

# Beautiful Desktop GPUI

Three standard [Agent Skills](https://agentskills.io) and a lint pack that
teach coding agents to write, review, port, and enforce production
**desktop applications in Rust using GPUI**:

- **`gpui-best-practices`** loads whenever an agent writes or changes a GPUI
  app, and steers it toward the foreground/background thread split, entity
  and `WeakEntity` discipline, a pure render path, the explicit `UiStatus`
  state machine, hex layers with vertical slices, keychain-only secrets,
  validated deep links and a signed Ed25519 update manifest.
- **`gpui-review`** reviews existing code — a view, a ViewModel, a use case,
  a platform adapter, an updater, or a diff — and writes a prioritized
  report where every finding cites the rule it breaks and shows the fix.
- **`gpui-port`** ports an Electron, Qt, Tauri, GTK or web desktop app to
  GPUI with identical behavior, porting the original tests first.
- **`lints/`** is a stdlib-Python lint pack whose 12 rules enforce the GPUI
  contracts clippy cannot see: the foreground-thread rule, entity leases,
  render purity, the `UiStatus` set, the `platform/` boundary, keychain-only
  secrets, deep-link validation, single-instance enforcement and signed
  updates.

They work with Claude Code, OpenAI Codex, GitHub Copilot, Cursor, Gemini CLI,
and any other agent that reads the Agent Skills format.

### Changelog

Every change to this repository is recorded in [CHANGELOG.md](CHANGELOG.md) — Keep a Changelog format, dated entries, newest first (see CLAUDE.md for the convention). Latest, in one line: the registry sweep to the twenty-one-companion series (devops-cli, devops-extension and devops-mobile joined the roster), the canonical hook-script sync with the cost-sync sidecars ignored, and a `design-critique-reviewer` agent joined the client layer — a Facta-Dev customization of the ei2 `specialist-design` methodology that critiques GPUI surfaces against the handbook's token, `ui_kit`, `UiStatus` and accessibility contract.

## The playbooks

These skills are the runnable, machine-checked enforcement of the
[facta playbooks](https://github.com/Facta-Dev/ai-coding-playbook). Start with
[`PLAYBOOK_MASTER.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER.md) — the catalog, precedence and
cross-playbook invariants — then read
[`PLAYBOOK_DESKTOP_GPUI.md`](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_DESKTOP_GPUI.md) for this stack, and use this repository as
the worked example. The set is the master plus the platform playbooks indexed
in the playbook set's README §3, split into `_PART<n>` files where needed.
The shared contracts (`PLAYBOOK_URLS.md`, `PLAYBOOK_TESTS.md`,
`PLAYBOOK_SECURITY.md`, `PLAYBOOK_AUDIT.md`, `PLAYBOOK_CLAUDE_CODE.md`) apply
across the series.

This repository is one of the twenty-one implementations of the single playbook
set (the **1:n** series: `ai-coding-playbook` is the 1, the Beautiful
repositories are the n). It implements `PLAYBOOK_DESKTOP_GPUI.md`; the
playbook governs this repository, and implementation gaps are reported
upstream. The rule is in
[`PLAYBOOK_MASTER_PART3.md` §12](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_MASTER_PART3.md).

## Why

A GPUI desktop app looks like a fast native window. The failures are
contracts, not syntax:

- A `std::fs` read inside `render` freezes the window on every frame.
- A background task holds a strong `Entity`, so a closed window is
  resurrected by an in-flight request.
- A ViewModel with no `Forbidden` arm renders the wrong thing the first time
  the backend denies an action.
- A refresh token is written to a config file and lands in a bug report.
- A deep link is accepted on any scheme, so a web page can drive the app.
- An update is applied without a signature check, so a tampered artifact
  installs.
- A `cfg(target_os)` in the core crate breaks the Linux build.
- An `unwrap()` in a production path takes the whole process down.

Beautiful Desktop GPUI is the contract that catches those before review.

## Agent kit (Claude Code)

This repo carries the `desktop-gpui` kit plane from
[`ai-coding-playbook`](https://github.com/Facta-Dev/ai-coding-playbook):
`.claude/agents`, `.claude/skills`, `.claude/commands`, and the
`model-routing:ollama` block in `CLAUDE.md`. A new
`design-critique-reviewer` agent joined the client layer — a Facta-Dev
customization of the ei2 `specialist-design` methodology that critiques GPUI
surfaces against the handbook's token, `ui_kit`, `UiStatus` and accessibility
contract.

Some agents in this pack are Facta-Dev customizations of ei2 methodology
agents (https://facta.dev/products/ei2), used under their MIT license.

## Toolchain

The repository is built and maintained with the same code-intelligence and
token stack as the Beautiful series, installed and wired by
[`ai-coding-playbook`](https://github.com/Facta-Dev/ai-coding-playbook):

| Tool | Role in this repository |
| --- | --- |
| [Archify](https://github.com/tt-a1i/archify) | Generates the repository diagrams in `docs/architecture/` as explorable HTML, typed JSON and SVG exports. |
| [Graphify](https://github.com/Graphify-Labs/graphify) | Builds the queryable knowledge graph at `graphify-out/graph.json`; `/graphify` and `graphify query` answer cross-file questions. |
| [CodeGraph](https://github.com/colbymchenry/codegraph) | Indexes symbols into `.codegraph/`; `codegraph explore`, `impact` and `affected` answer structural questions before grep. |
| [RTK](https://github.com/rtk-ai/rtk) | Token-optimized shell proxy: a `PreToolUse` hook rewrites commands and `rtk gain` reports the savings. |
| [Open Code Review](https://github.com/Facta-Dev/open-code-review) | Runs the deterministic review pre-pass: `ocr delegate` selects the reviewable files and rules, and `ocr review` adds line-level findings with a per-run model tier. |
| [claudectx](https://github.com/Horilla/claudectx) | Audits what the context loads and what it costs; `npx claudectx analyze` is read-only. |
| [Codebase Memory MCP](https://github.com/DeusData/codebase-memory-mcp) | Optional second code graph over MCP, with the startup timeouts its large binary needs. |
| [Understand Anything](https://github.com/Egonex-AI/Understand-Anything) | Codebase-comprehension plugin: layers, guided tours and the knowledge-graph dashboard. |
| [claude-code-cli-cost-tracker](https://github.com/Facta-Dev/claude-code-cli-cost-tracker) | Stop-hook accounting: per-model token totals, with USD, land in `.claude/costs.json`. |

`scripts/hooks/knowledge-sync.sh` runs `codegraph sync` and `graphify update`
after an edit and when a response ends; `scripts/hooks/cost-sync.sh` bills the
session. The `memory-ops` rule in `.claude/rules/memory-ops.md` makes the order
explicit: CodeGraph and Graphify before grep, the repository `MEMORY.md` before
re-deriving history. The indexes and the cost file are local to the checkout and
gitignored; nothing here is imported by the product build.

Install reference and the verified versions: [`PLAYBOOK_INSTALL.md` §4.2](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/PLAYBOOK_INSTALL.md#42-code-intelligence-and-token-tools) and the [playbook README §4.4](https://github.com/Facta-Dev/ai-coding-playbook/blob/main/README.md#44-the-ai-toolchain).

## Install

### Claude Code

```bash
/plugin marketplace add Facta-Dev/beautiful-desktop-gpui
/plugin install beautiful-desktop-gpui@beautiful-desktop-gpui
```

### OpenAI Codex and ChatGPT

The repository ships a portable `plugin.json` with the `com.openai` interface
block. Point Codex at the repository, or package it with:

```bash
python3 scripts/package-openai-plugin.py --out beautiful-desktop-gpui.zip
```

### Any agent

Copy `skills/gpui-best-practices`, `skills/gpui-review`, and
`skills/gpui-port` into your agent's skills directory. Each skill is a
`SKILL.md` plus a `references/` digest; no runtime, no network.

## A worked example

Without the skill, an agent writes a view that works on its machine and
freezes everywhere else:

```rust
impl Render for SettingsView {
    fn render(&mut self, _window: &mut gpui::Window, _cx: &mut gpui::Context<Self>) -> impl IntoElement {
        let path = fs::read_to_string("/etc/app/settings.toml").unwrap();
        gpui::div().child(path)
    }
}
```

Problems: the file is read on the foreground thread once per frame; the
`.unwrap()` aborts the process when the file is missing; the path is a
machine-wide location rather than the user's own; and the view has no way to
render anything but "here is the file".

With the skill, the view reads precomputed state and the work happens off
the foreground thread:

```rust
impl SettingsView {
    fn load(&mut self, cx: &mut gpui::Context<Self>) {
        let weak = cx.entity().downgrade();
        let store = self.view_model.store.clone();
        cx.background_spawn(async move {
            let settings = store.load();
            if let Some(entity) = weak.upgrade() {
                entity.update(|view, _cx| view.view_model.apply(settings));
            }
        });
    }
}
```

The threading, entity, state and secret contracts are in
[`skills/gpui-best-practices/references/gpui-execution-model.md`](skills/gpui-best-practices/references/gpui-execution-model.md).

## The architecture contract

```text
gpui_app (composition root, windows, actions, keymaps)
  +-- ui_kit          shared elements, theme, list virtualization
  +-- core_application  use cases, port traits, policy resolver, realtime
  +-- services        SDK, realtime, SQLite, auth, updater, telemetry
  +-- platform        the only OS branch (macos / linux / windows)
  +-- core_domain     pure types and rules
```

| Layer | Owns | Must not import |
|---|---|---|
| **core_domain** | Entities, rules, pure types | `gpui`, `wgpu`, `reqwest`, `rusqlite`, `keyring`, OS crates |
| **core_application** | Use cases, port traits, policy resolver | concrete adapters, rendering, raw OS/HTTP clients |
| **services** | SDK client, realtime transports, storage, auth, updater | UI elements |
| **platform** | The only OS branch | business rules |
| **ui_kit / gpui_app** | Elements, theme, ViewModels, views, actions | core internals, the database, the API |

The unbreakable rules:

1. The UI thread never blocks; heavy work runs off it and reports back
   through typed state.
2. A background task holds a `WeakEntity`, never a strong `Entity`.
3. `render` is pure: it reads precomputed state and returns elements.
4. One status set per screen: the eight states a view must be able to
   render.
5. Platform specifics live in `platform/`.
6. Secrets live in the OS keyring, never in a file or a log.
7. Every release is signed, verifiable and reversible.

## The lint pack

[`lints/engine.py`](lints/engine.py) is a stdlib-only scanner over Rust
sources. It pins:

- **The foreground-thread rule:** no file read, HTTP call, SQL query or
  sleep on the foreground thread; the work goes to `cx.background_spawn`.
- **Entity leases:** a background task holds a `WeakEntity`, and an entity
  is not mutated re-entrantly inside its own update closure.
- **Render purity:** `render` reads precomputed ViewModel state only.
- **The `UiStatus` set:** a status enum that cannot express all eight
  renderable states is a finding.
- **The layer boundary:** the domain crate imports no `gpui`, `reqwest`,
  `rusqlite` or `keyring`.
- **The platform boundary:** `cfg(target_os)` and `std::os::*` stay in
  `crates/platform/`.
- **GPU resource lifetime:** `unsafe` stays in `platform/` with a `SAFETY`
  invariant, and a GPU handle has an explicit drop path.
- **Secrets:** no token written to a file or logged.
- **Deep links:** a strict scheme allowlist and an id format check.
- **Single instance:** the lock is taken and the URI is forwarded.
- **Signed updates:** Ed25519 signature, SHA-256 digest and a monotonic
  version before an artifact is applied.
- **No panicking production paths:** no `unwrap()`, `expect()`, `panic!` or
  `unreachable!` outside test code.

[`lints/fixtures/`](lints/README.md) is the violation harness: one deliberate
violation per rule and one clean control per rule.
[`scripts/check-lints.sh`](scripts/check-lints.sh) fails if a rule stays
quiet on its failing fixture or fires on its passing one.

## What it does not do

- The skills contain instructions and reference text only. They make no
  network calls and collect no data ([PRIVACY.md](PRIVACY.md)).
- When a Rust toolchain is available, the skills run `cargo`, `clippy` and
  `rustfmt` on your project; without one, they work from the code alone.
- The lint pack is a copy-in unit, not a dependency. Idiomatic Rust is
  `beautiful-rust`'s job: that pack owns `clippy.toml`.
- The skills do not replace a cross-OS CI matrix or a GPU-driver test farm;
  they tell the agent what those must prove.

## Repository layout

```text
skills/
  gpui-best-practices/   SKILL.md + references/ (execution model,
                         architecture and layers, platform and security,
                         packaging and updates, testing and contracts)
  gpui-review/           SKILL.md (report format, ranking, waived gates)
  gpui-port/             SKILL.md (Electron/Qt/Tauri/web -> GPUI)
lints/
  engine.py                  the stdlib-only scanner, 12 rules
  fixtures/<rule>/{failing,passing}   one deliberate violation per rule
  README.md                  the rule table and the heuristic limits
scripts/
  check-skill.py             frontmatter, links, plugin manifests
  check-lints.sh             every rule fires
  check-examples.py          Rust blocks validated against the engine
  examples.json              the ledger of deliberately skipped blocks
  package-openai-plugin.py
tests/                       engine, checker, manifest and packaging tests
examples/
  review-gpui.md             a full worked review
playbooks/                   byte-identical mirrors of the upstream playbooks
```

## The gates

```bash
python3 scripts/check-skill.py      # frontmatter, links, plugin manifests
bash scripts/check-lints.sh          # every rule fires on its failing fixture
python3 scripts/check-examples.py   # every rust block passes the engine
python3 -I -m unittest discover -s tests -t .
```

## Sources

- The facta GPUI desktop handbook (`PLAYBOOK_DESKTOP_GPUI.md`): the
  execution model, the hex layers and the ViewModel contract, the deep-link
  grammar and single instance, auth and the OS keyring, realtime
  transports, local persistence, the platform adapters, the threat model,
  packaging and signed updates, and the test matrix.
- The GPUI crate itself: `App`, `Context<T>`, `Entity<T>` and
  `WeakEntity<T>`, `render`, typed actions and keymaps, `cx.spawn` versus
  `cx.background_spawn`, subscriptions and observers.
- The Rust ecosystem: `cargo`, `clippy`, `tokio`, `reqwest`, `rusqlite`,
  `keyring`, `serde`, `wiremock`, `proptest`, `criterion`.

## Contributing

Rule proposals are welcome; open an issue with the
[rule template](.github/ISSUE_TEMPLATE/propose-a-rule.yml) and a source. A
rule without a source and a failing example is a preference, not a rule. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## Siblings

Beautiful Desktop GPUI is part of the Beautiful series for the facta playbooks, the
21 implementations of [ai-coding-playbook](https://github.com/Facta-Dev/ai-coding-playbook):
[beautiful-android](https://github.com/Facta-Dev/beautiful-android),
[beautiful-cli](https://github.com/Facta-Dev/beautiful-cli),
[beautiful-cli-rust](https://github.com/Facta-Dev/beautiful-cli-rust),
[beautiful-devops](https://github.com/Facta-Dev/beautiful-devops),
[beautiful-devops-cli](https://github.com/Facta-Dev/beautiful-devops-cli),
[beautiful-devops-extension](https://github.com/Facta-Dev/beautiful-devops-extension),
[beautiful-devops-frontend](https://github.com/Facta-Dev/beautiful-devops-frontend),
[beautiful-devops-mobile](https://github.com/Facta-Dev/beautiful-devops-mobile),
[beautiful-electron](https://github.com/Facta-Dev/beautiful-electron),
[beautiful-extension](https://github.com/Facta-Dev/beautiful-extension),
[beautiful-go](https://github.com/Facta-Dev/beautiful-go),
[beautiful-ios](https://github.com/Facta-Dev/beautiful-ios),
[beautiful-j2ee](https://github.com/Facta-Dev/beautiful-j2ee),
[beautiful-mcp](https://github.com/Facta-Dev/beautiful-mcp),
[beautiful-nodejs](https://github.com/Facta-Dev/beautiful-nodejs),
[beautiful-python](https://github.com/Facta-Dev/beautiful-python),
[beautiful-qt](https://github.com/Facta-Dev/beautiful-qt),
[beautiful-react](https://github.com/Facta-Dev/beautiful-react),
[beautiful-react-native](https://github.com/Facta-Dev/beautiful-react-native),
[beautiful-rust](https://github.com/Facta-Dev/beautiful-rust).

The playbook is the normative 1 in the 1:n series; this repository is one of the
21 implementations, and every sibling ships the same three-skill shape.

## Architecture diagrams

The repository ships eight Archify diagrams under `docs/architecture/`, generated with
[Archify](https://github.com/tt-a1i/archify) from the typed JSON source - never
hand-drawn. Each diagram is a standalone HTML page you can open, zoom and read in a
browser, exported next to it as a self-contained `.svg` for issues, docs and PRs. The
full index, with every HTML, SVG and JSON, is in
[`docs/architecture/README.md`](docs/architecture/README.md). Regenerate the set after a
structural change; cite file:line evidence; nothing under `docs/` is imported by the
build.

<p align="center"><img src="docs/architecture/c4-containers.svg" alt="C4 container diagram of beautiful-desktop-gpui: the delivery side (three agent skills, the stdlib lint pack and the check gates) shapes the taught GPUI app of six hex layers - core_domain, core_application, services, platform, ui_kit and gpui_app - which reaches the Backend API and the OS keyring through port traits." width="92%"></p>

| Diagram | SVG | What it shows |
|---|---|---|
| [c4-containers](docs/architecture/c4-containers.html) | [svg](docs/architecture/c4-containers.svg) | Container view: the delivery mechanism (the three skills, the stdlib lint pack and the check gates) against the taught GPUI app layers, which reach the Backend API and the OS keyring through ports |
| [services-slices](docs/architecture/services-slices.architecture.html) | [svg](docs/architecture/services-slices.architecture.svg) | The hex layer contract: `gpui_app` as composition root over `ui_kit`, `core_application`, `core_domain`, `services` and `platform`, with the `layer-boundary` wall and its fixture harness |
| [auth-algorithm](docs/architecture/auth-algorithm.workflow.html) | [svg](docs/architecture/auth-algorithm.workflow.svg) | The credential and trust algorithm as taught: OAuth PKCE into the OS keyring through the `SecretStorePort` plus the single-flight 401 refresh; flagged in the card as a taught contract, not executable code |
| [outbox-algorithm](docs/architecture/outbox-algorithm.workflow.html) | [svg](docs/architecture/outbox-algorithm.workflow.svg) | The async delivery path as taught: the `cx.background_spawn` outbox sync with a `WeakEntity` lease, cancellation and idempotent replay; flagged in the card as a taught contract, not executable code |
| [auth-sequence](docs/architecture/auth-sequence.sequence.html) | [svg](docs/architecture/auth-sequence.sequence.svg) | Auth in time: the OIDC/PKCE exchange from the view to the services layer, the secret into the OS keyring and the refresh call beyond the trust boundary, ending in one `UiStatus` outcome |
| [outbox-sequence](docs/architecture/outbox-sequence.sequence.html) | [svg](docs/architecture/outbox-sequence.sequence.svg) | The outbox sync in time: the lease taken over `WeakEntity`, the batch synced off the foreground thread, and failure as a state rather than a crash |
| [database-dataflow](docs/architecture/database-dataflow.dataflow.html) | [svg](docs/architecture/database-dataflow.dataflow.svg) | Where the data goes: local persistence split across the SQLite database, the OS keyring and policy state behind the `services` and `platform` ports |
| [runtime-lifecycle](docs/architecture/runtime-lifecycle.lifecycle.html) | [svg](docs/architecture/runtime-lifecycle.lifecycle.svg) | The `UiStatus` state machine: the closed set of renderable states a view cannot escape, with `NotFound` folded into the Error family (noted in the card) |

## License

MIT — see [LICENSE](LICENSE).
