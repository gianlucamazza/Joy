import json
from pathlib import Path
import tempfile
import unittest

from joy.intake import quarantine_batch


class QuarantineTest(unittest.TestCase):
    def test_import_is_idempotent_and_rejects_conflict(self):
        payload = json.loads(Path("examples/synthetic_intake.json").read_text())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "quarantine.sqlite"
            first = quarantine_batch(path, payload)
            self.assertFalse(first["eligible_for_retrieval"])
            self.assertEqual(quarantine_batch(path, payload), first)
            conflicting = json.loads(json.dumps(payload))
            conflicting["claims"][0]["statement"] += " Changed."
            with self.assertRaises(ValueError):
                quarantine_batch(path, conflicting)
            self.assertEqual(quarantine_batch(path, payload), first)
