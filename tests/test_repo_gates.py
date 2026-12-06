#!/usr/bin/env python3
"""Gate tests: the repository's own validators must pass."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def run(*command: str) -> subprocess.CompletedProcess:
    return subprocess.run(command, cwd=REPO_ROOT, capture_output=True, text=True)


class Gates(unittest.TestCase):
    def test_skill_validator_passes(self):
        result = run(sys.executable, "scripts/check-skill.py")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_the_lint_fixture_matrix_is_green(self):
        result = run("bash", "scripts/check-lints.sh")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_examples_are_balanced(self):
        result = run(sys.executable, "scripts/check-examples.py")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
