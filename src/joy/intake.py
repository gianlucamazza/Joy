"""Validate a local evidence-import envelope without granting trust."""
import argparse
import json
from pathlib import Path
import re
import sys

from .json_input import load_json

VERSION = "joy.intake/1"
_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
ORIGINS = ("synthetic", "grok_export")
RIGHTS = ("unknown", "link_only", "claimed_open_license")
KINDS = ("terminology", "presentation", "diagnostics", "management", "method")


def _fields(row, *names):
    if not isinstance(row, dict) or set(row) != set(names):
        raise ValueError("Unexpected or missing fields")


def _identifier(value):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError("Invalid identifier")
    return value


def _text(value, limit):
    if (
        not isinstance(value, str) or not value.strip() or len(value) > limit
        or any(0xD800 <= ord(char) <= 0xDFFF for char in value)
    ):
        raise ValueError("Invalid text")
    return value


def _rows(value, limit):
    if not isinstance(value, list) or not 1 <= len(value) <= limit:
        raise ValueError("Invalid row count")
    return value


def _add_unique(values, value):
    if value in values:
        raise ValueError("Duplicate reference or identifier")
    values.add(value)


def validate_intake(payload):
    """Return a content-free validation summary, never a reviewed claim."""
    _fields(payload, "schema_version", "batch_id", "origin", "sources", "claims")
    if payload["schema_version"] != VERSION or payload["origin"] not in ORIGINS:
        raise ValueError("Unsupported schema version or origin")
    _identifier(payload["batch_id"])
    sources = _rows(payload["sources"], 250)
    claims = _rows(payload["claims"], 500)
    source_ids, claim_ids = set(), set()
    for source in sources:
        _fields(source, "id", "citation", "locator", "rights")
        _add_unique(source_ids, _identifier(source["id"]))
        _text(source["citation"], 500)
        _text(source["locator"], 300)
        if source["rights"] not in RIGHTS:
            raise ValueError("Invalid rights claim")
    for claim in claims:
        _fields(claim, "id", "statement", "species", "kind", "evidence")
        _add_unique(claim_ids, _identifier(claim["id"]))
        _text(claim["statement"], 2000)
        if claim["species"] != "dog" or claim["kind"] not in KINDS:
            raise ValueError("Unsupported species or category")
        refs = set()
        for link in _rows(claim["evidence"], 20):
            _fields(link, "source_id", "locator")
            source_id = _identifier(link["source_id"])
            if source_id not in source_ids:
                raise ValueError("Unknown source reference")
            _add_unique(refs, (source_id, _text(link["locator"], 300)))
    return {
        "schema_version": VERSION,
        "status": "quarantined",
        "eligible_for_retrieval": False,
        "source_count": len(sources),
        "claim_count": len(claims),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate a local JOY evidence envelope")
    parser.add_argument("batch", type=Path)
    args = parser.parse_args(argv)
    try:
        summary = validate_intake(load_json(args.batch))
    except (ValueError, OSError, UnicodeError, RecursionError):
        print(json.dumps({"error": "Evidence envelope rejected; no import performed."}),
              file=sys.stderr)
        return 2
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
