"""Validate a local evidence-import envelope without granting trust."""
import argparse
from contextlib import closing
from hashlib import sha256
import sqlite3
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


def quarantine_batch(path, payload):
    """Persist a synthetic envelope in the local quarantine store."""
    summary = validate_intake(payload)
    if payload["origin"] != "synthetic":
        raise ValueError("Only synthetic batches may be stored")
    body = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    digest = sha256(body.encode("ascii")).hexdigest()
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS quarantined_batches (
                       id TEXT PRIMARY KEY NOT NULL, origin TEXT NOT NULL,
                       digest TEXT NOT NULL, payload TEXT NOT NULL)""")
        existing = db.execute(
            "SELECT digest FROM quarantined_batches WHERE id=?", (payload["batch_id"],)
        ).fetchone()
        if existing is None:
            db.execute("INSERT INTO quarantined_batches VALUES (?, ?, ?, ?)",
                       (payload["batch_id"], payload["origin"], digest, body))
        elif existing[0] != digest:
            raise ValueError("Conflicting quarantine batch identifier")
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description="Validate a local JOY evidence envelope")
    parser.add_argument("batch", type=Path)
    parser.add_argument("--quarantine-db", type=Path, help="Local synthetic quarantine store")
    args = parser.parse_args(argv)
    try:
        payload = load_json(args.batch)
        summary = (validate_intake(payload) if args.quarantine_db is None
                   else quarantine_batch(args.quarantine_db, payload))
    except (ValueError, OSError, UnicodeError, RecursionError, sqlite3.Error):
        print(json.dumps({"error": "Evidence envelope rejected; no import performed."}),
              file=sys.stderr)
        return 2
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
