# Credits

| Source | Methodology | License | Use in this repo |
|---|---|---|---|
| [ei2](https://facta.dev/products/ei2) (`specialist-design` package) | Specialist Design — Design-Role Family Archetype: foundation-first systems thinking across the design-role disciplines, the `Present / Fabricated / Absent` audit classification with quoted evidence, the fabrication red flags (bolt-on accessibility, invented UX metrics, fake research), the 1–3 highest-fit selection with named skips, and the accessibility non-negotiable | MIT | [`.claude/agents/client/design-critique-reviewer.md`](.claude/agents/client/design-critique-reviewer.md) |

Facta-Dev customized that methodology — not a text copy: the foundation-first
ordering, the audit classification, the fit scoring and the ethical guardrails
are kept; ei2 plumbing (commands, router, brand/whimsy/image-prompt disciplines
that do not apply to code) is dropped; every check is re-anchored to this
pack's Rust + GPUI contract (`PLAYBOOK_DESKTOP_GPUI.md` §3, §4.1, §5.3, §6,
§21 — `tokens.rs`/`theme.rs` theming, the shared `ui_kit` widget vocabulary,
the eight-state `UiStatus` machine, AccessKit keyboard-first accessibility,
reduced motion and virtualized lists).
