"""Standard-library loader and integrity checks for JOY knowledge packages.

Research-only. Nothing in this module is used by ``joy.core.build_handoff``.
The package keeps three layers apart:

* ``data/``: curated documented facts, sources, catalogues and case index;
* ``inferences/``: curator inferences, never available in owner mode;
* ``safety-proposals/``: proposed safety rules pending veterinary review,
  inactive and never available in owner mode.
"""
import hashlib
import json
import re
from math import isfinite
from pathlib import Path

PACKAGE_RELATIVE_PATH = Path("knowledge", "canine-hypoadrenocorticism", "1.0.0-rc1")
DEFAULT_PACKAGE_DIR = Path(__file__).resolve().parents[2] / PACKAGE_RELATIVE_PATH

SOURCES = "data/sources.jsonl"
FACTS = "data/evidence_facts.jsonl"
FEATURES = "data/clinical_features.json"
DIFFERENTIALS = "data/differential_diagnosis.json"
TESTS = "data/diagnostic_tests.json"
CASES = "data/case_index.jsonl"
INFERENCES = "inferences/evidence_inferences.jsonl"
SAFETY_PROPOSALS = "safety-proposals/safety_evidence.jsonl"
MANIFEST = "manifest.json"

PENDING_REVIEW = "pending_veterinary_review"
_SOURCE_ID = re.compile(r"^SRC-[A-Z0-9-]+$")


class KnowledgeIntegrityError(ValueError):
    """Raised when a package fails integrity verification."""


class OwnerModeError(PermissionError):
    """Raised when a layer that is never owner-facing is requested in owner mode."""


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError(f"Non-standard JSON number: {value}")


def _finite_float(value):
    parsed = float(value)
    if not isfinite(parsed):
        raise ValueError("Number outside finite float range")
    return parsed


def _loads(text):
    return json.loads(text, object_pairs_hook=_unique_pairs,
                      parse_constant=_reject_constant, parse_float=_finite_float)


def _collect_source_ids(value, found):
    """Collect every string that looks like a source ID in a nested structure."""
    if isinstance(value, dict):
        for item in value.values():
            _collect_source_ids(item, found)
    elif isinstance(value, list):
        for item in value:
            _collect_source_ids(item, found)
    elif isinstance(value, str) and _SOURCE_ID.match(value):
        found.add(value)
    return found


class KnowledgePackage:
    """Read-only view of one versioned knowledge package directory."""

    def __init__(self, root=DEFAULT_PACKAGE_DIR):
        self.root = Path(root)
        self._cache = {}

    # -- raw loading -------------------------------------------------------
    def _read(self, relative):
        if relative not in self._cache:
            text = (self.root / relative).read_text(encoding="utf-8")
            if relative.endswith(".jsonl"):
                self._cache[relative] = [
                    _loads(line) for line in text.splitlines() if line.strip()
                ]
            else:
                self._cache[relative] = _loads(text)
        return self._cache[relative]

    @property
    def manifest(self):
        return self._read(MANIFEST)

    # -- layer (a): curated data ------------------------------------------
    def sources(self):
        return list(self._read(SOURCES))

    def source_index(self):
        return {source["id"]: source for source in self._read(SOURCES)}

    def facts(self, owner_facing_only=False):
        """Documented facts; owner mode drops clinician-only records."""
        records = list(self._read(FACTS))
        if owner_facing_only:
            records = [r for r in records if r.get("owner_facing_allowed") is True]
        return records

    def clinical_features(self):
        return self._read(FEATURES)

    def differential_diagnoses(self):
        return self._read(DIFFERENTIALS)

    def diagnostic_tests(self):
        return self._read(TESTS)

    def case_index(self):
        """Published case summaries; reference material, never validation data."""
        return list(self._read(CASES))

    # -- layer (b): inferences --------------------------------------------
    def inferences(self, owner_facing_only=False):
        if owner_facing_only:
            raise OwnerModeError("Inference records are never available in owner mode")
        return list(self._read(INFERENCES))

    # -- layer (c): inactive safety proposals -----------------------------
    def safety_proposals(self, owner_facing_only=False):
        if owner_facing_only:
            raise OwnerModeError(
                "Safety proposals are inactive pending veterinary review "
                "and are never available in owner mode")
        return list(self._read(SAFETY_PROPOSALS))

    # -- combined evidence view -------------------------------------------
    def evidence(self, owner_facing_only=True):
        """Evidence records for retrieval.

        With ``owner_facing_only=True`` (the default) the result holds only
        documented facts with ``owner_facing_allowed is True``: every
        inference, every clinician-only record and every safety proposal is
        excluded. With ``False`` it returns facts plus inferences; safety
        proposals stay in their own accessor because they are not evidence.
        """
        if owner_facing_only:
            return self.facts(owner_facing_only=True)
        return self.facts() + self.inferences()

    # -- integrity --------------------------------------------------------
    def verify(self):
        """Run integrity checks; return a summary or raise KnowledgeIntegrityError."""
        problems = []
        manifest = self.manifest
        listed = {}
        for entry in manifest.get("file_inventory", []):
            path = entry["path"]
            listed[path] = entry
            target = self.root / path
            if not target.is_file():
                problems.append(f"missing file: {path}")
                continue
            raw = target.read_bytes()
            if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
                problems.append(f"sha256 mismatch: {path}")
            if len(raw) != entry["bytes"]:
                problems.append(f"byte size mismatch: {path}")
            if "records" in entry:
                count = sum(1 for line in raw.decode("utf-8").splitlines() if line.strip())
                if count != entry["records"]:
                    problems.append(f"record count mismatch: {path}")
        for target in self.root.rglob("*"):
            relative = target.relative_to(self.root).as_posix()
            if target.is_file() and relative != MANIFEST and relative not in listed:
                problems.append(f"file not in manifest: {relative}")
        if problems:
            raise KnowledgeIntegrityError("; ".join(problems))

        sources = self._read(SOURCES)
        facts = self._read(FACTS)
        inferences = self._read(INFERENCES)
        proposals = self._read(SAFETY_PROPOSALS)
        cases = self._read(CASES)
        catalogue_items = (
            list(self.clinical_features().get("forms", []))
            + list(self.differential_diagnoses().get("differentials", []))
            + list(self.diagnostic_tests().get("tests", []))
        )

        seen = set()
        for group in (sources, facts, inferences, proposals, cases, catalogue_items):
            for record in group:
                record_id = record.get("id")
                if record_id is None:
                    continue
                if record_id in seen:
                    problems.append(f"duplicate id: {record_id}")
                seen.add(record_id)

        known = {source["id"] for source in sources}
        references = 0
        for record in facts + inferences:
            primary = record.get("primary_source_id")
            refs = record.get("source_refs", [])
            if primary not in known:
                problems.append(f"{record['id']}: unknown primary_source_id {primary}")
            if primary not in refs:
                problems.append(f"{record['id']}: primary_source_id not in source_refs")
        for record in facts + inferences + proposals:
            refs = record.get("source_refs", [])
            if not refs:
                problems.append(f"{record['id']}: no source_refs")
            for ref in refs:
                references += 1
                if ref not in known:
                    problems.append(f"{record['id']}: unknown source ref {ref}")
        for record in cases:
            references += 1
            if record.get("source_id") not in known:
                problems.append(f"{record['id']}: unknown source_id {record.get('source_id')}")
        for name in (FEATURES, DIFFERENTIALS, TESTS):
            for ref in _collect_source_ids(self._read(name), set()):
                references += 1
                if ref not in known:
                    problems.append(f"{name}: unknown source ref {ref}")

        for record in facts:
            if record.get("statement_type") != "documented_fact":
                problems.append(f"{record['id']}: non-fact record in data/")
        for record in inferences:
            if record.get("statement_type") != "inference":
                problems.append(f"{record['id']}: non-inference record in inferences/")
            if record.get("owner_facing_allowed") is not False:
                problems.append(f"{record['id']}: inference marked owner-facing")
        for record in proposals:
            if record.get("status") != PENDING_REVIEW:
                problems.append(f"{record['id']}: safety proposal not pending review")
        for record in cases:
            if record.get("used_for_validation") is not False:
                problems.append(f"{record['id']}: case marked for validation")

        if problems:
            raise KnowledgeIntegrityError("; ".join(problems))
        return {
            "version": manifest.get("version"),
            "files_verified": len(listed),
            "ids": len(seen),
            "source_references": references,
            "facts": len(facts),
            "inferences": len(inferences),
            "safety_proposals_inactive": len(proposals),
            "cases": len(cases),
        }


def load_package(root=DEFAULT_PACKAGE_DIR):
    return KnowledgePackage(root)
