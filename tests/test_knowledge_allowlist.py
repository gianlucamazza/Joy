import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from joy.knowledge import (
    CASES, DIFFERENTIALS, FACTS, FEATURES, INFERENCES, MANIFEST,
    SAFETY_PROPOSALS, SOURCES, TESTS, load_package,
)


class KnowledgeAllowlistTest(unittest.TestCase):
    def test_valid_digest_and_wrong_record_id_return_no_approved_evidence(self):
        record = {
            "id": "TEST-FICTIONAL",
            "statement_type": "documented_fact",
            "owner_facing_allowed": True,
            "claim": "Synthetic observation",
            "primary_source_id": "SRC-SYNTHETIC",
            "source_refs": ["SRC-SYNTHETIC"],
            "verification_status": {
                "veterinary_review_status": "veterinary_reviewed",
                "reviewed_by": "Fictional reviewer",
            },
        }
        files = {
            SOURCES: [{"id": "SRC-SYNTHETIC"}],
            FACTS: [record],
            FEATURES: {},
            DIFFERENTIALS: {},
            TESTS: {},
            CASES: [],
            INFERENCES: [],
            SAFETY_PROPOSALS: [],
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inventory = []
            for name, data in files.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                body = ("".join(json.dumps(row) + "\n" for row in data)
                        if name.endswith(".jsonl") else json.dumps(data))
                raw = body.encode("utf-8")
                target.write_bytes(raw)
                inventory.append({"path": name, "bytes": len(raw),
                                  "sha256": hashlib.sha256(raw).hexdigest()})
            manifest = json.dumps({"file_inventory": inventory}).encode("utf-8")
            (root / MANIFEST).write_bytes(manifest)
            digest = hashlib.sha256(manifest).hexdigest()
            package = load_package(root)

            self.assertEqual(package.research_evidence(owner_audience_only=True), [record])
            self.assertEqual(package.evidence(), [])
            self.assertEqual(package.evidence(
                approved_manifest_sha256=digest, approved_record_ids={record["id"]}), [record])
            self.assertEqual(package.evidence(
                approved_manifest_sha256=digest, approved_record_ids={"TEST-OTHER"}), [])
