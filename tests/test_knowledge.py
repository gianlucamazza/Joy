import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from joy.knowledge import (
    DEFAULT_PACKAGE_DIR, KnowledgeIntegrityError, OwnerModeError, load_package,
)

ROOT = DEFAULT_PACKAGE_DIR


def jsonl(relative):
    lines = (ROOT / relative).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def jsonfile(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


class ManifestTest(unittest.TestCase):
    def test_every_manifest_file_matches_sha256_and_size(self):
        manifest = jsonfile("manifest.json")
        self.assertTrue(manifest["file_inventory"])
        for entry in manifest["file_inventory"]:
            with self.subTest(path=entry["path"]):
                raw = (ROOT / entry["path"]).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), entry["sha256"])
                self.assertEqual(len(raw), entry["bytes"])

    def test_every_package_file_is_inventoried(self):
        listed = {e["path"] for e in jsonfile("manifest.json")["file_inventory"]}
        on_disk = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()}
        self.assertEqual(on_disk - {"manifest.json"}, listed)

    def test_package_verify_passes(self):
        report = load_package().verify()
        self.assertEqual(report["facts"], 91)
        self.assertEqual(report["inferences"], 8)
        self.assertEqual(report["safety_proposals_inactive"], 14)

    def test_tampered_copy_fails_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "pkg"
            shutil.copytree(ROOT, copy)
            target = copy / "data" / "evidence_facts.jsonl"
            target.write_text(target.read_text(encoding="utf-8") + "\n", encoding="utf-8")
            with self.assertRaises(KnowledgeIntegrityError):
                load_package(copy).verify()


class IdentityAndReferenceTest(unittest.TestCase):
    def setUp(self):
        self.sources = jsonl("data/sources.jsonl")
        self.facts = jsonl("data/evidence_facts.jsonl")
        self.inferences = jsonl("inferences/evidence_inferences.jsonl")
        self.proposals = jsonl("safety-proposals/safety_evidence.jsonl")
        self.cases = jsonl("data/case_index.jsonl")
        self.catalogue = (
            jsonfile("data/clinical_features.json")["forms"]
            + jsonfile("data/differential_diagnosis.json")["differentials"]
            + jsonfile("data/diagnostic_tests.json")["tests"]
        )
        self.known = {s["id"] for s in self.sources}

    def test_ids_unique_across_all_files(self):
        ids = [r["id"] for group in (self.sources, self.facts, self.inferences,
                                     self.proposals, self.cases, self.catalogue)
               for r in group if "id" in r]
        self.assertEqual(len(ids), len(set(ids)))

    def test_primary_source_and_source_refs_resolve(self):
        for record in self.facts + self.inferences:
            with self.subTest(id=record["id"]):
                self.assertIn(record["primary_source_id"], self.known)
                self.assertIn(record["primary_source_id"], record["source_refs"])
        for record in self.facts + self.inferences + self.proposals:
            with self.subTest(id=record["id"]):
                self.assertTrue(record["source_refs"])
                self.assertLessEqual(set(record["source_refs"]), self.known)
        for record in self.cases:
            with self.subTest(id=record["id"]):
                self.assertIn(record["source_id"], self.known)

    def test_catalogue_source_refs_resolve(self):
        for item in self.catalogue:
            with self.subTest(id=item["id"]):
                self.assertLessEqual(set(item.get("source_refs", [])), self.known)


class LayerSeparationTest(unittest.TestCase):
    def test_data_layer_holds_only_documented_facts(self):
        types = {r["statement_type"] for r in jsonl("data/evidence_facts.jsonl")}
        self.assertEqual(types, {"documented_fact"})

    def test_inference_layer_holds_only_non_owner_inferences(self):
        records = jsonl("inferences/evidence_inferences.jsonl")
        self.assertTrue(records)
        for record in records:
            with self.subTest(id=record["id"]):
                self.assertEqual(record["statement_type"], "inference")
                self.assertIs(record["owner_facing_allowed"], False)
                self.assertEqual(record["evidence_level"], "INF")

    def test_safety_proposals_all_pending_veterinary_review(self):
        records = jsonl("safety-proposals/safety_evidence.jsonl")
        self.assertEqual(len(records), 14)
        for record in records:
            with self.subTest(id=record["id"]):
                self.assertEqual(record["status"], "pending_veterinary_review")
                self.assertIs(record["veterinary_review_required"], True)

    def test_case_index_never_used_for_validation(self):
        for record in jsonl("data/case_index.jsonl"):
            with self.subTest(id=record["id"]):
                self.assertIs(record["used_for_validation"], False)
                self.assertIs(record["contains_personal_identifiers"], False)


class OwnerFacingGateTest(unittest.TestCase):
    def setUp(self):
        self.package = load_package()

    def test_owner_mode_excludes_inferences_clinician_only_and_proposals(self):
        owner = self.package.evidence(owner_facing_only=True)
        self.assertTrue(owner)
        owner_ids = {r["id"] for r in owner}
        inference_ids = {r["id"] for r in self.package.inferences()}
        proposal_ids = {r["id"] for r in self.package.safety_proposals()}
        clinician_ids = {r["id"] for r in self.package.facts() if not r["owner_facing_allowed"]}
        self.assertTrue(clinician_ids)
        self.assertFalse(owner_ids & (inference_ids | proposal_ids | clinician_ids))
        for record in owner:
            self.assertEqual(record["statement_type"], "documented_fact")
            self.assertIs(record["owner_facing_allowed"], True)

    def test_owner_mode_is_default_for_combined_evidence(self):
        self.assertEqual(self.package.evidence(), self.package.evidence(owner_facing_only=True))

    def test_inferences_and_proposals_refused_in_owner_mode(self):
        with self.assertRaises(OwnerModeError):
            self.package.inferences(owner_facing_only=True)
        with self.assertRaises(OwnerModeError):
            self.package.safety_proposals(owner_facing_only=True)

    def test_clinician_view_has_facts_and_inferences_only(self):
        records = self.package.evidence(owner_facing_only=False)
        self.assertEqual(len(records), 99)
        self.assertEqual({r["statement_type"] for r in records}, {"documented_fact", "inference"})


if __name__ == "__main__":
    unittest.main()
