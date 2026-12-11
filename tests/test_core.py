import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from joy.core import build_handoff


def case(**kwargs):
    return {"species": "dog", **kwargs}


def lab(**kwargs):
    return {"analyte": "synthetic", "value": 1.0, "unit": "mg/dL", "low": 0.5,
            "high": 1.8, "observed_at": "day 1", "source": "synthetic", **kwargs}


class HandoffTest(unittest.TestCase):
    def test_unknown_not_normal(self):
        out = build_handoff(case())
        self.assertIn("staggering", out["unknown_observations"])
        self.assertIn("cannot assess urgency", out["next_step"])

    def test_staggering_not_suppressed_by_normal_labs(self):
        out = build_handoff(case(observations={"staggering": True}, labs=[lab()]))
        self.assertEqual(out["alerts"][0]["rule"], "staggering")
        self.assertIn("immediate", out["next_step"])

    def test_each_emergency(self):
        for key in ("collapse", "breathing_difficulty", "seizure", "severe_lethargy",
                    "severe_pain", "unable_to_stand", "staggering"):
            with self.subTest(key=key):
                self.assertEqual(build_handoff(case(observations={key: True}))["alerts"][0]["rule"], key)

    def test_no_intake_boundary(self):
        self.assertFalse(build_handoff(case(observations={"no_food_hours": 23.9}))["alerts"])
        out = build_handoff(case(observations={"no_food_hours": 24, "no_water_hours": 24}))
        self.assertEqual(len(out["alerts"]), 2)

    def test_reference_ranges(self):
        out = build_handoff(case(labs=[lab(value=2), lab(value=0.1), lab(), lab(low=None), lab(value=1.8)]))
        self.assertEqual([x["flag"] for x in out["laboratory_observations"]],
                         ["above", "below", "within_reported_interval", "range_unknown", "within_reported_interval"])

    def test_labs_keep_source_and_units(self):
        row = build_handoff(case(labs=[lab()]))["laboratory_observations"][0]
        self.assertEqual(row["unit"], "mg/dL")
        self.assertEqual(row["source"], "synthetic")
        self.assertEqual(row["verification"], "user_supplied_unverified"])

    def test_invalid_inputs(self):
        invalid = [{"species": "cat"}, case(observations={"staggering": "false"}),
                   case(observations={"no_food_hours": -1}), case(observations={"no_water_hours": True}),
                   case(observations={"unexpected": True}), case(labs=[lab(value=float("nan"))]),
                   case(labs=[lab(low=2)]), case(labs=[lab(unit="")]), case(labs=[lab(value=True)])]
        for x in invalid:
            with self.subTest(x=x):
                with self.assertRaises(ValueError):
                    build_handoff(x)

    def test_cli_failure_has_safety_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text('{"secret":"do not echo"', encoding="utf-8")
            proc = subprocess.run([sys.executable, "-m", "joy", str(path)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn("do not echo", proc.stderr)
            self.assertIn("Contact a veterinarian", json.loads(proc.stderr)["next_step"])


if __name__ == "__main__":
    unittest.main()
