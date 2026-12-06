# MEMORY.md — beautiful-desktop-gpui

Durable operational memory for this repo: decisions, constraints and
pointers. One fact per line under the right heading; no transcripts, no
secrets.

## Protocol

This repo follows the memory-ops rule (`.claude/rules/memory-ops.md`):
for structural questions consult the indexes before grep/read — CodeGraph
(`.codegraph/`, `codegraph explore "<question>"`) and Graphify
(`graphify-out/graph.json`, `graphify query "<question>"`). The
knowledge-sync hook keeps both fresh after edits.

## Decisions

- This repository is a skills pack, not a product: three published skills
  plus a lint pack. It ships no Rust crate of its own.
- `PLAYBOOK_DESKTOP_GPUI.md` is the source of truth. This repo implements it
  and never redefines it; a gap found here is reported upstream.
- The lint engine is stdlib-only Python on purpose: it must run in any CI
  runner without a Rust toolchain, so the GPUI rules can be checked in a
  repository that has no cargo yet.
- The lint pack covers only what clippy cannot see. Idiomatic Rust is
  `beautiful-rust`'s job (`clippy.toml`); duplicating it here would give
  users two gates for one rule.
- The skill prefix is `gpui-`, so the pack coexists with the other desktop
  packs (`beautiful-qt`, `beautiful-electron`) in one plugin directory.
- The `.claude/` kit plane is adapted per stack from the playbook repo's
  `desktop` kit, not copied byte-for-byte: the Qt and CMake references
  become the GPUI crate layout and the cargo gate ladder.
- `scripts/check-skill.py` is the devops-frontend variant of the series
  validator, the one that also checks badge links.

## Constraints

- A SKILL.md body stays under 500 lines; the detail lives in `references/`.
- Every lint rule keeps a failing fixture and a passing fixture, and cites
  the playbook section it restates.
- The playbooks under `playbooks/` are byte-identical mirrors of the
  upstream files and are never patched here; a change happens upstream and
  the copy is replaced.
- Four gates stay green: `check-skill.py`, `check-lints.sh`,
  `check-examples.py`, and the unittest suite.
- The suite is `unittest.TestCase` based so both `pytest` and
  `python3 -I -m unittest discover -s tests -t .` collect it.

## Pointers

- `skills/gpui-best-practices/SKILL.md` — the contract the other two
  skills cite.
- `skills/gpui-best-practices/references/` — the five digests.
- `lints/engine.py` — the 12 rules; `lints/README.md` — the rule table and
  the heuristic limits.
- `scripts/examples.json` — the ledger of deliberately skipped doc blocks.
