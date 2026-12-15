# Changelog

All notable changes to this project are listed here. Versions follow
[Semantic Versioning](https://semver.org/), and the version lives in
`.claude-plugin/plugin.json`.

## 2026-12-14

### Added

- Added [`design-critique-reviewer`](.claude/agents/client/design-critique-reviewer.md)
  to `.claude/agents/client/`: a Facta-Dev customization of the ei2
  `specialist-design` methodology (MIT) that critiques GPUI surfaces against
  `PLAYBOOK_DESKTOP_GPUI.md` §3, §4.1, §5.3 and §6 — token and theme
  discipline, the shared `ui_kit` widget vocabulary, the eight-state
  `UiStatus` machine, AccessKit keyboard-first accessibility, reduced motion
  and virtualized lists — classified `Present / Fabricated / Absent` and
  reported as severity-ranked, line-anchored findings; provenance recorded in
  [CREDITS.md](CREDITS.md).

### Changed

- Recorded the twenty-one-companion registry sweep: the cross-repo
  relationship rule (`.claude/rules/playbooks.md`) and the README (the 1:n
  relationship and the `## Siblings` roster) now read twenty-one
  implementations of the single playbook set, with
  [`beautiful-devops-cli`](https://github.com/Facta-Dev/beautiful-devops-cli),
  [`beautiful-devops-extension`](https://github.com/Facta-Dev/beautiful-devops-extension)
  and [`beautiful-devops-mobile`](https://github.com/Facta-Dev/beautiful-devops-mobile)
  joining the series.
- Synced the hook scripts in `scripts/hooks/` with the canonical playbook
  copies: `cost-sync.sh` serializes its read-merge-write so parallel sessions
  cannot lose token totals, `knowledge-sync.sh` uses a portable `mkdir` lock,
  and the copies are byte-identical to `ai-coding-playbook`; the cost-sync
  sidecar files beside `.claude/costs.json` are ignored in `.gitignore` so
  they never show as untracked.
- Established the changelog convention: every change to this repository ships a dated entry here in the same change; README.md carries the synthesis and link.

## [Unreleased]

## [0.1.1] - 2026-12-14

Released with this date's content: see the details below.


- Added an Open Code Review (`ocr`) pre-pass to the `review` skill: `ocr delegate preview|rule` selects the reviewable files and seeds the rule set, and a native `ocr review --model <tier>` pass can fold its line-level findings into the verdict.
- Nothing yet.

## [0.1.0]

### Added

- **Three skills for production desktop applications in Rust with GPUI.**
  `gpui-best-practices` steers new code toward the foreground/background
  thread split (`cx.background_spawn` versus `cx.spawn`), entity and
  `WeakEntity` discipline, a pure render path, the explicit eight-state
  `UiStatus` machine, typed actions and keymaps, hex layers with vertical
  slices, the `platform/` boundary, OS-keyring-only secrets, validated deep
  links, single-instance forwarding and a signed Ed25519 update manifest.
  `gpui-review` reviews a view, a ViewModel, a use case, a platform adapter,
  an updater or a diff and ranks the layer and threading contracts first.
  `gpui-port` ports an Electron, Qt, Tauri, GTK or web desktop app to GPUI
  with identical behavior, porting the original tests first.
- **A stdlib-Python lint pack.** `lints/engine.py` scans Rust sources with
  12 rules, each carrying its `PLAYBOOK_DESKTOP_GPUI.md` section:
  `foreground-thread-blocking`, `entity-lease-misuse`,
  `blocking-io-in-ui-thread`, `unsafe-gpu-resource-leak`,
  `secrets-outside-keychain`, `unsigned-update-manifest`,
  `deep-link-validation`, `single-instance-enforcement`,
  `platform-adapter-leak`, `no-panic-production`, `layer-boundary` and
  `ui-status-complete`. These are the GPUI contracts clippy cannot see.
- **Proof that every rule fires.** `lints/fixtures/` holds one deliberate
  violation and one clean control per rule, and `scripts/check-lints.sh`
  runs the matrix.
- **A skill validator, an example checker, and a test suite.**
  `scripts/check-skill.py` checks frontmatter, links and the plugin
  manifests; `scripts/check-examples.py` validates every `rust` block in the
  docs against the engine; `tests/` covers the engine, the checker, the
  plugin metadata, the skill wording and the packaging.
- **A worked review.** `examples/review-gpui.md` shows the report shape and
  the contract-first ranking on a small GPUI settings view.
- **The kit plane.** `.claude/agents`, `.claude/skills`, `.claude/commands`
  and `.claude/rules` carry the `desktop-gpui` kit from the playbook repo,
  with a GPUI threading reviewer, a GPUI UI reviewer, a GPUI packaging
  reviewer, a platform-boundary reviewer, an unsafe reviewer and an
  injection and trust-boundary reviewer.

[Unreleased]: https://github.com/Facta-Dev/beautiful-desktop-gpui/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/Facta-Dev/beautiful-desktop-gpui/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/Facta-Dev/beautiful-desktop-gpui/releases/tag/v0.1.0
