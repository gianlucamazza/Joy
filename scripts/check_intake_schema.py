"""Development-only JSON Schema checks for the shipped synthetic intake fixture."""
from copy import deepcopy
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator

from joy.intake import validate_intake
from joy.json_input import load_json


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas" / "joy.intake.v1.json"
FIXTURE = ROOT / "examples" / "synthetic_intake.json"


class IntakeSchemaContract(unittest.TestCase):
    def setUp(self):
        schema = load_json(SCHEMA)
        Draft202012Validator.check_schema(schema)
        self.validator = Draft202012Validator(schema)
        self.fixture = load_json(FIXTURE)

    def test_synthetic_fixture_passes_both_and_can_never_promote(self):
        self.validator.validate(self.fixture)
        self.assertFalse(validate_intake(self.fixture)["eligible_for_retrieval"])

    def test_structural_negatives_are_rejected_by_both(self):
        for mutate in (
            lambda p: p.update(schema_version="joy.intake/2"),
            lambda p: p.update(batch_id="bad\n"),
            lambda p: p.update(sources=[]),
            lambda p: p["sources"][0].update(citation="  "),
            lambda p: p["sources"][0].update(locator="x" * 301),
            lambda p: p["claims"][0].update(species="cat"),
            lambda p: p["claims"][0].update(status="approved"),
            lambda p: p["claims"][0].update(evidence=[]),
            lambda p: p["claims"][0]["evidence"][0].update(locator="\ud800"),
        ):
            candidate = deepcopy(self.fixture)
            mutate(candidate)
            with self.subTest(candidate=candidate):
                self.assertFalse(self.validator.is_valid(candidate))
                with self.assertRaises(ValueError):
                    validate_intake(candidate)

    def test_text_portability_cases_match_runtime(self):
        cases = load_json(Path(__file__).with_name("intake_text_cases.json"))
        for label, citation, accepted in cases:
            with self.subTest(case=label):
                candidate = deepcopy(self.fixture)
                candidate["sources"][0]["citation"] = citation
                self.assertEqual(self.validator.is_valid(candidate), accepted)
                if accepted:
                    self.assertFalse(validate_intake(candidate)["eligible_for_retrieval"])
                else:
                    with self.assertRaises(ValueError):
                        validate_intake(candidate)

    def test_semantic_reference_integrity_still_requires_runtime(self):
        candidate = deepcopy(self.fixture)
        candidate["claims"][0]["evidence"][0]["source_id"] = "missing-source"
        self.validator.validate(candidate)
        with self.assertRaises(ValueError):
            validate_intake(candidate)


if __name__ == "__main__":
    unittest.main()
