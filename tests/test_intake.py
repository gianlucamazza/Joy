from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from joy.intake import validate_intake

FIXTURE = Path(__file__).resolve().parents[1] / "examples" / "synthetic_intake.json"


class IntakeTest(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_valid_is_quarantine_only(self):
        report = validate_intake(self.payload)
        self.assertEqual(report["status"], "quarantined")
        self.assertEqual(report["claim_count"], 1)
        self.assertEqual(report["source_count"], 1)
        self.assertFalse(report["eligible_for_retrieval"])
        self.assertNotIn("Fictional", json.dumps(report))

    def test_approval_or_extra_fields_never_accepted(self):
        for target in ("batch", "claim", "source", "evidence"):
            with self.subTest(target=target):
                copy = deepcopy(self.payload)
                row = {"batch": copy, "claim": copy["claims"][0],
                       "source": copy["sources"][0],
                       "evidence": copy["claims"][0]["evidence"][0]}[target]
                row["status"] = "approved"
                with self.assertRaises(ValueError):
                    validate_intake(copy)

    def test_dangling_and_duplicate_references(self):
        for change in (
            lambda p: p["claims"][0]["evidence"][0].update(source_id="missing"),
            lambda p: p["sources"].append(deepcopy(p["sources"][0])),
            lambda p: p["claims"].append(deepcopy(p["claims"][0])),
            lambda p: p["claims"][0]["evidence"].append(deepcopy(p["claims"][0]["evidence"][0])),
            lambda p: p["claims"][0].update(evidence=[]),
        ):
            with self.subTest(change=change):
                copy = deepcopy(self.payload)
                change(copy)
                with self.assertRaises(ValueError):
                    validate_intake(copy)

    def test_invalid_shapes(self):
        for key, value in (("schema_version", "joy.intake/2"), ("origin", True),
                           ("claims", {}), ("batch_id", "not an ID"), ("sources", [])):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    validate_intake({**self.payload, key: value})

    def test_grok_batch_is_always_quarantined(self):
        copy = deepcopy(self.payload)
        copy["origin"] = "grok_export"
        copy["sources"][0]["rights"] = "claimed_open_license"
        self.assertFalse(validate_intake(copy)["eligible_for_retrieval"])

    def test_cli_valid_and_invalid_without_payload_echo(self):
        valid = subprocess.run([sys.executable, "-m", "joy.intake", str(FIXTURE)],
                               capture_output=True, text=True, timeout=5)
        self.assertEqual(valid.returncode, 0)
        self.assertEqual(json.loads(valid.stdout)["status"], "quarantined")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            path.write_text('{"secret":"SYNTHETIC-SENSITIVE"}', encoding="utf-8")
            bad = subprocess.run([sys.executable, "-m", "joy.intake", str(path)],
                                 capture_output=True, text=True, timeout=5)
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(bad.stdout, "")
        self.assertNotIn("SYNTHETIC-SENSITIVE", bad.stderr)
