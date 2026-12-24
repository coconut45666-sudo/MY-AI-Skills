"""Check that local setup never changes a registration on preview or ambiguous input."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from contextlib import redirect_stdout
from io import StringIO

from setup_codex import setup


class Setup(unittest.TestCase):
    def launch(self, choices, status=0):
        self.calls = []
        it = iter(choices)

        def run(args):
            self.calls.append(args)
            return SimpleNamespace(returncode=status)

        with redirect_stdout(StringIO()):
            return setup("zh-CN", lambda _: next(it), run)

    def test_preview_only(self):
        self.launch([""])
        self.assertFalse(self.calls)
        for answer in ("", "yes", "confirm", "Y", "1"):
            self.launch(["1", answer])
            self.assertEqual(len(self.calls), 1)
            self.assertNotIn("--apply", self.calls[0])

    def test_failed_preview(self):
        self.assertEqual(self.launch(["1"], status=1), 1)
        self.assertEqual(len(self.calls), 1)

    def test_explicit_choice(self):
        for choice, action in [("1", "install"), ("2", "restore-1.1"), ("3", "remove")]:
            self.assertEqual(self.launch([choice, "YES"]), 0)
            self.assertEqual(len(self.calls), 2)
            self.assertEqual(self.calls[0][-1], action)
            self.assertEqual(self.calls[0] + ["--apply"], self.calls[1])
