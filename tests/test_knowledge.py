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

    def test_rc1_is_research_only_even_when_allowlisted(self):
        candidates = self.package.research_evidence(owner_audience_only=True)
        self.assertEqual(len(candidates), 73)
        self.assertEqual(self.package.evidence(), [])
        self.assertEqual(self.package.evidence(
            approved_manifest_sha256=hashlib.sha256((ROOT / "manifest.json").read_bytes()).hexdigest(),
            approved_record_ids={r["id"] for r in candidates},
        ), [])

    def test_raw_research_access_does_not_mutate_cached_records(self):
        candidate = self.package.research_evidence(owner_audience_only=True)[0]
        candidate["source_refs"].clear()
        self.assertTrue(self.package.research_evidence(owner_audience_only=True)[0]["source_refs"])

    def test_synthetic_exact_revision_authorization_and_revocation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "pkg"
            shutil.copytree(ROOT, root)
            # Strip clinical fact content. This test authorization is for a fictional row.
            example = {"id": "TEST-FICTIONAL", "statement_type": "documented_fact",
                       "owner_facing_allowed": True, "claim": "Synthetic observation",
                       "primary_source_id": "SRC-SYNTHETIC", "source_refs": ["SRC-SYNTHETIC"],
                       "verification_status": {"veterinary_review_status": "veterinary_reviewed",
                                               "reviewed_by": "Fictional reviewer"}}
            manifest = jsonfile("manifest.json")
            def replace_rows(path, rows):
                raw = "".join(json.dumps(row) + "\n" for row in rows).encode("utf-8")
                (root / path).write_bytes(raw)
                entry = next(row for row in manifest["file_inventory"] if row["path"] == path)
                entry.update(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw), records=len(rows))
            path = "data/evidence_facts.jsonl"
            def write_manifest():
                raw = json.dumps(manifest).encode("utf-8")
                (root / "manifest.json").write_bytes(raw)
                return hashlib.sha256(raw).hexdigest()
            sources_path = "data/sources.jsonl"
            sources = jsonl(sources_path) + [{"id": "SRC-SYNTHETIC", "title": "Synthetic source"}]
            replace_rows(path, [example])
            replace_rows(sources_path, sources)
            digest = write_manifest()
            pkg = load_package(root)
            opts = {"approved_manifest_sha256": digest, "approved_record_ids": {example["id"]}}
            result = pkg.evidence(**opts)
            self.assertEqual(result, [example])
            result[0]["source_refs"].clear()
            self.assertEqual(pkg.evidence(**opts), [example])
            self.assertEqual(pkg.evidence(**(opts | {"approved_record_ids": set()})), [])
            original = (root / path).read_bytes()
            (root / path).write_bytes(original + b"\n")
            with self.assertRaises(KnowledgeIntegrityError):
                pkg.evidence(**opts)
            (root / path).write_bytes(original)
            sources[-1]["title"] = "Source revision changed"
            replace_rows(sources_path, sources)
            write_manifest()
            self.assertEqual(pkg.evidence(**opts), [])
            sources[-1]["title"] = "Synthetic source"
            replace_rows(sources_path, sources)
            replace_rows(path, [example | {"claim": "Claim revision changed"}])
            write_manifest()
            self.assertEqual(pkg.evidence(**opts), [])

    def test_inferences_and_proposals_refused_in_owner_mode(self):
        with self.assertRaises(OwnerModeError):
            self.package.inferences(owner_facing_only=True)
        with self.assertRaises(OwnerModeError):
            self.package.safety_proposals(owner_facing_only=True)

    def test_clinician_view_has_facts_and_inferences_only(self):
        records = self.package.research_evidence()
        self.assertEqual(len(records), 99)
        self.assertEqual({r["statement_type"] for r in records}, {"documented_fact", "inference"})


if __name__ == "__main__":
    unittest.main()
