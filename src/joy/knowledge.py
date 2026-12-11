"""Standard-library loader and integrity checks for JOY knowledge packages.

Research-only. Nothing in this module is used by ``joy.core.build_handoff``.
The package keeps three layers apart:

* ``data/``: curated documented facts, sources, catalogues and case index;
* ``inferences/``: curator inferences, never available in owner mode;
* ``safety-proposals/``: proposed safety rules pending veterinary review,
  inactive and never available in owner mode.
"""
from copy import deepcopy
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
REVIEWED = "veterinary_reviewed"
_DATA_FILES = {SOURCES, FACTS, FEATURES, DIFFERENTIALS, TESTS, CASES, INFERENCES, SAFETY_PROPOSALS}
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

    # -- raw research loading --------------------------------------------
    @staticmethod
    def _parse(relative, raw):
        text = raw.decode("utf-8")
        if relative.endswith(".jsonl"):
            return [_loads(line) for line in text.splitlines() if line.strip()]
        return _loads(text)

    def _read(self, relative):
        if relative not in self._cache:
            self._cache[relative] = self._parse(relative, (self.root / relative).read_bytes())
        return deepcopy(self._cache[relative])

    @property
    def manifest(self):
        return self._read(MANIFEST)

    def sources(self):
        """Raw research catalogue, not an approved runtime view."""
        return self._read(SOURCES)

    def source_index(self):
        return {source["id"]: source for source in self.sources()}

    def facts(self):
        """Raw research fact records, including unreviewed candidates."""
        return self._read(FACTS)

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

    def research_evidence(self, *, owner_audience_only=False):
        """Inspect candidates; audience suitability does not authorize use."""
        if owner_audience_only:
            return [r for r in self.facts() if r.get("owner_facing_allowed") is True]
        return self.facts() + self.inferences()

    def evidence(self, *, approved_manifest_sha256=None, approved_record_ids=()):
        """Return owner-eligible evidence from a currently authorized revision.

        Both arguments must come from the trusted application, not the package,
        a user request, or a model. The manifest digest pins all fact and source
        bytes. There is no bundled authorization and no retained approval cache.
        Requery with current authorization; do not retain results across revocation.
        """
        allowed = frozenset(approved_record_ids)
        if not approved_manifest_sha256 or not allowed:
            return []
        snapshot = self._verified_snapshot(approved_manifest_sha256)
        if snapshot is None:
            return []
        _, facts = snapshot
        result = []
        for record in facts:
            review = record.get("verification_status")
            if (record.get("id") in allowed and record.get("owner_facing_allowed") is True
                    and isinstance(review, dict)
                    and review.get("veterinary_review_status") == REVIEWED
                    and isinstance(review.get("reviewed_by"), str)
                    and review["reviewed_by"].strip()):
                result.append(record)
        return result

    def verify(self):
        """Check package integrity, not clinical or redistribution approval."""
        summary, _ = self._verified_snapshot()
        return summary

    def _verified_snapshot(self, approved_digest=None):
        try:
            return self._read_verified_snapshot(approved_digest)
        except KnowledgeIntegrityError:
            raise
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError) as exc:
            raise KnowledgeIntegrityError("Invalid knowledge package") from exc

    def _read_verified_snapshot(self, approved_digest):
        # Read each file once; selection uses only records parsed from those bytes.
        manifest_path = self.root / MANIFEST
        if manifest_path.is_symlink():
            raise KnowledgeIntegrityError("Manifest must not be a symlink")
        raw_manifest = manifest_path.read_bytes()
        if approved_digest is not None and hashlib.sha256(raw_manifest).hexdigest() != approved_digest:
            return None
        manifest = self._parse(MANIFEST, raw_manifest)
        problems = []
        listed = set()
        parsed = {}
        root = self.root.resolve()
        for entry in manifest["file_inventory"]:
            path = entry["path"]
            relative = Path(path)
            target = self.root / relative
            if (relative.is_absolute() or path != relative.as_posix()
                    or ".." in relative.parts or path in (".", MANIFEST)
                    or path in listed or target.resolve() != root / relative):
                raise KnowledgeIntegrityError(f"Invalid inventory path: {path}")
            listed.add(path)
            if not target.is_file():
                raise KnowledgeIntegrityError(f"Missing inventory file: {path}")
            raw = target.read_bytes()
            if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
                problems.append(f"sha256 mismatch: {path}")
                continue
            if len(raw) != entry["bytes"]:
                problems.append(f"byte size mismatch: {path}")
            if path in _DATA_FILES:
                parsed[path] = self._parse(path, raw)
            if "records" in entry:
                count = sum(1 for line in raw.decode("utf-8").splitlines() if line.strip())
                if count != entry["records"]:
                    problems.append(f"record count mismatch: {path}")
        for target in self.root.rglob("*"):
            relative = target.relative_to(self.root).as_posix()
            if target.is_file() and relative != MANIFEST and relative not in listed:
                problems.append(f"file not in manifest: {relative}")
        if _DATA_FILES - parsed.keys():
            problems.append("missing or unverified required data")
        if problems:
            raise KnowledgeIntegrityError("; ".join(problems))

        sources, facts = parsed[SOURCES], parsed[FACTS]
        inferences, proposals, cases = parsed[INFERENCES], parsed[SAFETY_PROPOSALS], parsed[CASES]
        catalogue_items = (
            list(parsed[FEATURES].get("forms", []))
            + list(parsed[DIFFERENTIALS].get("differentials", []))
            + list(parsed[TESTS].get("tests", []))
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
            if not isinstance(refs, list) or not all(isinstance(ref, str) for ref in refs):
                raise KnowledgeIntegrityError(f"{record['id']}: invalid source_refs")
            if not isinstance(primary, str) or primary not in known:
                problems.append(f"{record['id']}: unknown primary_source_id {primary}")
            if primary not in refs:
                problems.append(f"{record['id']}: primary_source_id not in source_refs")
        for record in facts + inferences + proposals:
            refs = record.get("source_refs", [])
            if not isinstance(refs, list) or not refs or not all(isinstance(ref, str) for ref in refs):
                raise KnowledgeIntegrityError(f"{record['id']}: missing or invalid source_refs")
            for ref in refs:
                references += 1
                if ref not in known:
                    problems.append(f"{record['id']}: unknown source ref {ref}")
        for record in cases:
            references += 1
            if record.get("source_id") not in known:
                problems.append(f"{record['id']}: unknown source_id {record.get('source_id')}")
        for name in (FEATURES, DIFFERENTIALS, TESTS):
            for ref in _collect_source_ids(parsed[name], set()):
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
        }, facts


def load_package(root=DEFAULT_PACKAGE_DIR):
    """Open a checkout research view; verify or use evidence() before trusting bytes."""
    return KnowledgePackage(root)
