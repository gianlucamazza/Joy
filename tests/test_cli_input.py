import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class CliInputTest(unittest.TestCase):
    def run_case(self, raw):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "case.json"
            path.write_text(raw, encoding="utf-8")
            return subprocess.run(
                [sys.executable, "-m", "joy", str(path)],
                capture_output=True, text=True, timeout=5,
            )

    def assert_rejected(self, raw):
        result = self.run_case(raw)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertEqual(result.stdout, "")
        self.assertIn("no assessment performed", json.loads(result.stderr)["error"])
        self.assertNotIn("SYNTHETIC-SENSITIVE", result.stderr)

    def test_rejects_duplicate_fields(self):
        for raw in (
            '{"species":"dog","species":"dog"}',
            '{"species":"dog","observations":{"collapse":true,"collapse":false}}',
        ):
            with self.subTest(raw=raw):
                self.assert_rejected(raw)

    def test_rejects_nonstandard_numbers_even_in_ignored_fields(self):
        for literal in ("NaN", "Infinity", "-Infinity", "1e999"):
            with self.subTest(literal=literal):
                self.assert_rejected('{"species":"dog","metadata":' + literal + '}')

    def test_bounded_input(self):
        self.assert_rejected(
            json.dumps({"species": "dog", "note": "SYNTHETIC-SENSITIVE" * 65000})
        )
