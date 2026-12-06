"""The lint engine: every rule has an id, a section, and a fixture pair."""

from __future__ import annotations

import re
import unittest

from tests._support import (
    ENGINE,
    FIXTURES,
    LINTS_README,
    PLAYBOOKS,
    REPO_ROOT,
    load_module,
)

engine = load_module("gpui_engine", ENGINE)


def playbook_headings():
    """The section and appendix ids the GPUI playbook actually defines."""
    sections, appendices = set(), set()
    for path in sorted(PLAYBOOKS.glob("PLAYBOOK_DESKTOP_GPUI*.md")):
        for line in path.read_text(encoding="utf-8").split("\n"):
            match = re.match(r"^#{2,3}\s+(\d+(?:\.\d+)?)\.?\s", line)
            if match:
                sections.add(match.group(1))
            match = re.match(r"^#{2,3}\s+Appendix ([A-J])\b", line)
            if match:
                appendices.add(match.group(1))
    return sections, appendices


class RuleTableTest(unittest.TestCase):
    def test_every_rule_has_an_id_and_a_section(self):
        for rule in engine.RULES:
            self.assertTrue(rule.id, "a rule has no id")
            self.assertTrue(rule.section, "rule %s has no section" % rule.id)
            self.assertTrue(rule.summary, "rule %s has no summary" % rule.id)

    def test_rule_ids_are_unique(self):
        ids = [rule.id for rule in engine.RULES]
        self.assertEqual(len(ids), len(set(ids)))

    def test_the_documented_rules_are_present(self):
        expected = {
            "foreground-thread-blocking",
            "entity-lease-misuse",
            "blocking-io-in-ui-thread",
            "unsafe-gpu-resource-leak",
            "secrets-outside-keychain",
            "unsigned-update-manifest",
            "deep-link-validation",
            "single-instance-enforcement",
            "platform-adapter-leak",
            "no-panic-production",
            "layer-boundary",
            "ui-status-complete",
        }
        self.assertEqual({rule.id for rule in engine.RULES}, expected)

    def test_each_rule_cites_the_gpuI_playbook(self):
        for rule in engine.RULES:
            self.assertIn("DESKTOP_GPUI", rule.section)

    def test_each_cited_section_exists_in_the_playbook(self):
        """Every §N.N and Appendix X a rule cites is a real heading."""
        sections, appendices = playbook_headings()
        for rule in engine.RULES:
            cited = re.findall(r"§\s*(\d+(?:\.\d+)?)", rule.section)
            cited += [
                "Appendix %s" % letter
                for letter in re.findall(r"Appendix\s+([A-J])", rule.section)
            ]
            self.assertTrue(cited, "rule %s cites no section" % rule.id)
            for reference in cited:
                if reference.startswith("Appendix"):
                    self.assertIn(reference.split()[1], appendices, reference)
                else:
                    self.assertIn(reference, sections, reference)


class ReadmeSyncTest(unittest.TestCase):
    def test_the_readme_lists_every_rule(self):
        text = LINTS_README.read_text(encoding="utf-8")
        for rule in engine.RULES:
            self.assertIn(
                "`%s`" % rule.id, text, "the README omits rule %s" % rule.id
            )

    def test_the_readme_cites_each_rule_section(self):
        text = LINTS_README.read_text(encoding="utf-8")
        for rule in engine.RULES:
            for reference in re.findall(r"§\s*(\d+(?:\.\d+)?)", rule.section):
                self.assertIn(
                    "§%s" % reference, text, "the README omits §%s" % reference
                )


class FixtureMatrixTest(unittest.TestCase):
    def test_every_rule_has_both_fixtures(self):
        for rule in engine.RULES:
            for label in ("failing", "passing"):
                directory = FIXTURES / rule.id / label
                self.assertTrue(directory.is_dir(), "%s/%s is missing" % (rule.id, label))
                self.assertTrue(
                    list(directory.glob("*.rs")),
                    "%s/%s holds no Rust fixture" % (rule.id, label),
                )

    def test_each_rule_fires_on_its_failing_fixture(self):
        for rule in engine.RULES:
            findings = engine.scan_path(FIXTURES / rule.id / "failing", rule.id)
            self.assertTrue(
                any(f.rule == rule.id for f in findings),
                "rule %s did not fire on its failing fixture" % rule.id,
            )

    def test_each_rule_is_silent_on_its_passing_fixture(self):
        for rule in engine.RULES:
            findings = engine.scan_path(FIXTURES / rule.id / "passing", rule.id)
            self.assertFalse(
                [f for f in findings if f.rule == rule.id],
                "rule %s fired on its passing fixture" % rule.id,
            )

    def test_the_selftest_matrix_is_green(self):
        lines, failures = engine.selftest(FIXTURES)
        self.assertEqual([], failures)
        self.assertEqual(len(engine.RULES) * 2 + 2, len(lines))


class ScanTest(unittest.TestCase):
    def test_scanning_a_clean_tree_returns_no_findings(self):
        findings = engine.scan_path(FIXTURES / "layer-boundary" / "passing")
        self.assertEqual([], findings)

    def test_scanning_a_broken_tree_returns_findings(self):
        findings = engine.scan_path(FIXTURES / "layer-boundary" / "failing")
        self.assertTrue(findings)
        self.assertEqual("layer-boundary", findings[0].rule)

    def test_a_finding_carries_a_path_and_a_line(self):
        findings = engine.scan_path(FIXTURES / "foreground-thread-blocking" / "failing")
        self.assertTrue(findings)
        for finding in findings:
            self.assertTrue(finding.path)
            self.assertGreaterEqual(finding.line, 1)

    def test_scan_text_ignores_a_rule_named_in_a_comment(self):
        text = "// this file has no cx.background_spawn\nfn main() {}\n"
        self.assertEqual([], engine.scan_text(text, "sample.rs"))

    def test_a_comment_quoting_a_forbidden_pattern_is_not_a_finding(self):
        """Prose about a violation must not trip the rule it describes."""
        cases = [
            "//! Use std::fs::read_to_string here.\nfn main() {}\n",
            "//! We call cx.background_spawn to do the work.\nfn main() {}\n",
            "//! Format as \"\\x1b[31mred\\x1b[0m\".\nfn main() {}\n",
            "/* call .unwrap() here */\nfn main() {}\n",
            "let x = 1; // fs::read_to_string(\"x\")\nfn main() {}\n",
        ]
        for text in cases:
            self.assertEqual([], engine.scan_text(text, "sample.rs"), text)

    def test_a_block_comment_quoting_a_forbidden_pattern_is_not_a_finding(self):
        text = "/* std::fs::read_to_string(\"x\") */\nfn main() {}\n"
        self.assertEqual([], engine.scan_text(text, "sample.rs"))

    def test_a_finding_reports_the_line_the_violation_is_on(self):
        text = (
            "//! a long comment that shifts every offset downstream\n"
            "fn main() {\n"
            '    let _ = std::fs::read_to_string("x").unwrap();\n'
            "}\n"
        )
        findings = engine.scan_text(text, "sample.rs")
        self.assertTrue(findings)
        self.assertEqual(3, findings[0].line)

    def test_a_real_violation_is_still_a_finding(self):
        findings = engine.scan_text(
            'fn main() { let _ = std::fs::read_to_string("x").unwrap(); }\n',
            "sample.rs",
        )
        self.assertTrue(findings)
        self.assertIn("foreground-thread-blocking", [f.rule for f in findings])

    def test_a_platform_module_is_exempt_from_the_platform_adapter_leak(self):
        """cfg(target_os) belongs in crates/platform/, not in a core module."""
        text = 'fn x() {\n    #[cfg(target_os = "windows")]\n    {}\n}\n'
        core = [
            f
            for f in engine.scan_text(text, "crates/core_domain/src/os.rs")
            if f.rule == "platform-adapter-leak"
        ]
        adapter = [
            f
            for f in engine.scan_text(text, "crates/platform/windows/src/os.rs")
            if f.rule == "platform-adapter-leak"
        ]
        self.assertTrue(core)
        self.assertEqual([], adapter)

    def test_a_raw_string_does_not_swallow_the_rest_of_the_file(self):
        """A quote inside r#"..."# must not end the literal early."""
        text = (
            'let s = r#"say "http://x" now"#;\n'
            'fn main() { let _ = std::fs::read_to_string("x").unwrap(); }\n'
        )
        findings = engine.scan_text(text, "sample.rs")
        self.assertTrue(findings)
        self.assertEqual(2, findings[0].line)

    def test_a_comment_after_a_raw_string_is_still_stripped(self):
        text = 'let s = r#"a"#;\n// std::fs::read_to_string("x")\nfn main() {}\n'
        self.assertEqual([], engine.scan_text(text, "sample.rs"))


class CommandLineTest(unittest.TestCase):
    def test_selftest_exits_zero(self):
        self.assertEqual(0, engine.main(["--selftest"]))

    def test_scanning_a_path_with_findings_exits_one(self):
        self.assertEqual(
            1, engine.main([str(FIXTURES / "layer-boundary" / "failing")])
        )

    def test_scanning_a_clean_path_exits_zero(self):
        self.assertEqual(
            0, engine.main([str(FIXTURES / "layer-boundary" / "passing")])
        )


if __name__ == "__main__":
    unittest.main()
