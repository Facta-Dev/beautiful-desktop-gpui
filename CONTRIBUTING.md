# Contributing

Thanks for helping make Beautiful Desktop GPUI better. Issues and pull
requests are welcome. A few conventions keep the skills consistent and
trustworthy.

## The one rule: every rule needs a source

The skills are a synthesis of published GPUI, desktop and architecture
guidance, not a list of opinions. Each rule you add or change should trace
back to a section of `PLAYBOOK_DESKTOP_GPUI.md`, to the GPUI crate
documentation, or to another source of similar weight, such as the Rust API
guidelines, the `tokio`/`reqwest`/`keyring` documentation, or an accepted
desktop platform specification. Link it in your pull request. If the sources
disagree, say which one you followed and why.

## Good first contributions

- **A rule the skills get wrong or miss.** Open a "Propose a rule" issue with
  the source, a short example of code the agent writes today, and what it
  should write instead.
- **A review false positive.** If `gpui-review` flags something that's
  actually fine, open a "Review false positive" issue with the code and the
  finding.
- **A broken install path.** Agents move their skill directories. If an
  install step in the README stopped working, a fix with a link to the
  agent's current docs is very welcome.

## Making a change

1. **Edit the skill.** Each skill is `skills/<name>/SKILL.md`. Keep it under
   about 500 lines; longer material belongs in `references/`. Explain why a
   rule matters, not just what it is. Every machine-checkable claim names
   the playbook section it comes from.
2. **Add a rule to the lint pack in the same change.** A rule needs:
   - the playbook section it restates,
   - a `failing` fixture that trips it,
   - a `passing` fixture that stays silent,
   - an entry in the rule table in `lints/README.md`,
   - the rule id cited by the skill that enforces it.
   `bash scripts/check-lints.sh` proves both halves. A rule with no
   failing fixture is not a rule; it is a hope.
3. **Check your examples.** Every `rust` code block in the skills, the docs
   and `examples/` is validated against the lint engine. Run
   `python3 scripts/check-examples.py`. If a block is quoted material that
   must fail the engine on purpose, give it a `skip` reason and a
   `first_line` pin in `scripts/examples.json`.
4. **Keep the wording contracts green.** `tests/test_skill_wording.py` pins
   the canonical phrases (the trigger words, the cross-skill references, the
   digest set). If your change touches that wording, updating the skill also
   means updating the test in the same PR.
5. **Validate the plugin** with `claude plugin validate .` from the repo
   root.
6. **Add a line to the Unreleased section of [CHANGELOG.md](CHANGELOG.md).**

## Style

- Write for an agent reading it mid-task: direct, imperative, one idea per
  bullet.
- Prefer a short code example to a paragraph of description.
- No Claude-specific instructions in the skills. They are standard Agent
  Skills and should work in any agent.

## License

By contributing, you agree that your contribution is licensed under the MIT
license in [LICENSE](LICENSE).
