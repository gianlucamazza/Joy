"""Local persistence for synthetic canine research examples, not clinical records."""
from datetime import datetime
from decimal import Decimal
from hashlib import sha256
from importlib.resources import files
import json
from pathlib import Path
import re
import sqlite3
from uuid import uuid4

_APP_ID = 0x4A4F5901
_VERSION = 5
_PROJECTION_VERSION = "joy.synthetic_episode_handoff/2"
_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
_TIMESTAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")

_DDL = (
    """CREATE TABLE animals (
           id TEXT PRIMARY KEY NOT NULL
       )""",
    """CREATE TABLE episodes (
           animal_id TEXT NOT NULL REFERENCES animals(id) ON DELETE CASCADE,
           id TEXT NOT NULL, PRIMARY KEY (animal_id, id)
       )""",
)
_OBSERVATION_DDL = """CREATE TABLE observations (
           sequence INTEGER PRIMARY KEY AUTOINCREMENT,
           animal_id TEXT NOT NULL, episode_id TEXT NOT NULL, id TEXT NOT NULL,
           source_id TEXT NOT NULL, code TEXT NOT NULL, observed_at TEXT NOT NULL,
           recorded_at TEXT NOT NULL, reported INTEGER CHECK (reported IN (0, 1)),
           UNIQUE (animal_id, episode_id, id),
           FOREIGN KEY (animal_id, episode_id) REFERENCES episodes(animal_id, id) ON DELETE CASCADE
       )"""
_SNAPSHOT_DDL = """CREATE TABLE episode_snapshots (
    id TEXT PRIMARY KEY NOT NULL,
    animal_id TEXT NOT NULL, episode_id TEXT NOT NULL, cutoff_at TEXT NOT NULL,
    observation_sequence INTEGER NOT NULL, lab_sequence INTEGER NOT NULL,
    payload BLOB, payload_sha256 TEXT,
    FOREIGN KEY (animal_id, episode_id) REFERENCES episodes(animal_id, id) ON DELETE CASCADE
)"""


_LAB_DDL = (
    """CREATE TABLE lab_versions (
           sequence INTEGER PRIMARY KEY AUTOINCREMENT,
           animal_id TEXT NOT NULL, episode_id TEXT NOT NULL,
           lineage_id TEXT NOT NULL, version_id TEXT NOT NULL,
           source_id TEXT NOT NULL, code TEXT NOT NULL,
           observed_at TEXT, source_issued_at TEXT, recorded_at TEXT NOT NULL,
           model_visible_at TEXT, reported_value TEXT, reported_unit TEXT,
           absence_reason TEXT, supersedes TEXT,
           UNIQUE (animal_id, episode_id, lineage_id, version_id),
           UNIQUE (animal_id, episode_id, lineage_id, supersedes),
           FOREIGN KEY (animal_id, episode_id) REFERENCES episodes(animal_id, id) ON DELETE CASCADE
       )""",
    """CREATE UNIQUE INDEX one_lab_root ON lab_versions (animal_id, episode_id, lineage_id)
       WHERE supersedes IS NULL""",
)
_REVIEW_DDL = """CREATE TABLE lab_extracts (
    animal_id TEXT NOT NULL, episode_id TEXT NOT NULL, lineage_id TEXT NOT NULL,
    version_id TEXT NOT NULL, source_id TEXT NOT NULL, code TEXT NOT NULL,
    page INTEGER NOT NULL, observed_at TEXT, reported_value TEXT NOT NULL,
    reported_unit TEXT NOT NULL, low TEXT, high TEXT, supersedes TEXT,
    confirmed_at TEXT, sequence INTEGER UNIQUE REFERENCES lab_versions(sequence) ON DELETE CASCADE,
    PRIMARY KEY (animal_id, episode_id, lineage_id, version_id),
    FOREIGN KEY (animal_id, episode_id) REFERENCES episodes(animal_id, id) ON DELETE CASCADE
)"""
_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")


def _decimal(value):
    return Decimal(value) if value is not None and _DECIMAL.fullmatch(value) else None


_LAB_FIELDS = (
    "sequence", "episode_id", "lineage_id", "version_id", "source_id", "code",
    "observed_at", "source_issued_at", "recorded_at", "model_visible_at",
    "reported_value", "reported_unit", "absence_reason", "supersedes",
)
_ABSENCE_REASONS = ("unknown", "not_collected", "result_not_available")


def _literal(value):
    # Preserve the reported spelling, including numeric precision and unit.
    if value is not None and (
        not isinstance(value, str) or not value.strip() or len(value) > 160
        or any(not c.isprintable() for c in value)
    ):
        raise ValueError("Invalid fixture result literal")
    return value


def _lab_export(row):
    record = dict(zip(_LAB_FIELDS, row))
    record["source"] = {"kind": "synthetic", "id": record.pop("source_id")}
    return {**record, "kind": "lab_version", "verification": "synthetic_unverified"}


def _identifier(value):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError("Invalid fixture identifier")
    return value


def _animal(value):
    if not _identifier(value).startswith("synthetic-") or value == "synthetic-":
        raise ValueError("Synthetic animal identifier required")
    return value


def _timestamp(value):
    if not isinstance(value, str) or not _TIMESTAMP.fullmatch(value):
        raise ValueError("UTC timestamp with whole seconds required")
    datetime.fromisoformat(value)
    return value


class SnapshotUnavailable(ValueError):
    """The requested historical handoff cannot be reconstructed."""


class SyntheticTimeline:
    """Versioned SQLite fixture store. It does not detect or protect private data."""

    def __init__(self, path=":memory:", *, read_only=False, require_current=False):
        if read_only or require_current:
            mode = "ro" if read_only else "rw"
            self._db = sqlite3.connect(Path(path).resolve().as_uri() + f"?mode={mode}", uri=True)
        else:
            self._db = sqlite3.connect(path)
        try:
            self._db.execute("PRAGMA foreign_keys = ON")
            with self._db:
                self._db.execute("BEGIN" if read_only else "BEGIN IMMEDIATE")
                app_id = self._db.execute("PRAGMA application_id").fetchone()[0]
                version = self._db.execute("PRAGMA user_version").fetchone()[0]
                if (app_id, version) == (_APP_ID, _VERSION):
                    return
                if read_only or require_current:
                    raise ValueError("A current JOY timeline database is required")
                if (app_id, version) == (_APP_ID, 4):
                    # Watermark-only snapshots have no known interpretation revision.
                    self._db.execute("ALTER TABLE episode_snapshots ADD COLUMN payload BLOB")
                    self._db.execute("ALTER TABLE episode_snapshots ADD COLUMN payload_sha256 TEXT")
                    self._db.execute(f"PRAGMA user_version = {_VERSION}")
                    return
                if (app_id, version) == (_APP_ID, 1):
                    for statement in _LAB_DDL:
                        self._db.execute(statement)
                elif app_id != _APP_ID or version not in (2, 3):
                    objects = self._db.execute("SELECT 1 FROM sqlite_schema LIMIT 1").fetchone()
                    if app_id or version or objects:
                        raise ValueError("Not a supported JOY synthetic timeline database")
                    for statement in _DDL + _LAB_DDL:
                        self._db.execute(statement)
                    self._db.execute(f"PRAGMA application_id = {_APP_ID}")
                if version < 3:
                    self._db.execute(_REVIEW_DDL)
                if version:
                    self._db.execute("ALTER TABLE observations RENAME TO observations_old")
                self._db.execute(_OBSERVATION_DDL)
                if version:
                    self._db.execute(
                        """INSERT INTO observations
                           (animal_id, episode_id, id, source_id, code, observed_at, recorded_at, reported)
                           SELECT animal_id, episode_id, id, source_id, code, observed_at, recorded_at, reported
                           FROM observations_old ORDER BY animal_id, episode_id, id"""
                    )
                    self._db.execute("DROP TABLE observations_old")
                self._db.execute(_SNAPSHOT_DDL)
                self._db.execute(f"PRAGMA user_version = {_VERSION}")
        except (sqlite3.Error, ValueError):
            self._db.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self._db.close()

    def _insert(self, statement, params):
        try:
            with self._db:
                self._db.execute(statement, params)
        except sqlite3.IntegrityError:
            raise ValueError("Unknown parent or duplicate fixture identifier") from None

    def create_animal(self, animal_id):
        self._insert("INSERT INTO animals VALUES (?)", (_animal(animal_id),))

    def create_episode(self, animal_id, episode_id):
        self._insert("INSERT INTO episodes VALUES (?, ?)", (_animal(animal_id), _identifier(episode_id)))

    def add_observation(self, animal_id, episode_id, event_id, source_id, code,
                        observed_at, recorded_at, reported):
        observed_at, recorded_at = _timestamp(observed_at), _timestamp(recorded_at)
        if observed_at > recorded_at or (reported is not None and type(reported) is not bool):
            raise ValueError("Invalid fixture chronology or observation state")
        self._insert(
            """INSERT INTO observations
               (animal_id, episode_id, id, source_id, code, observed_at, recorded_at, reported)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (_animal(animal_id), _identifier(episode_id), _identifier(event_id),
             _identifier(source_id), _identifier(code), observed_at, recorded_at, reported),
        )

    def add_lab_version(self, animal_id, episode_id, lineage_id, version_id, source_id, code,
                        *, observed_at, source_issued_at, recorded_at, model_visible_at,
                        reported_value, reported_unit=None, absence_reason=None, supersedes=None):
        """Append one fictional result version, returning its fixture ledger sequence.

        Visibility is supplied by the synthetic fixture, not derived from reported
        dates. The store is not an ingestion or authorization boundary for real data.
        """
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            return self._append_lab(
                animal_id, episode_id, lineage_id, version_id, source_id, code,
                observed_at=observed_at, source_issued_at=source_issued_at,
                recorded_at=recorded_at, model_visible_at=model_visible_at,
                reported_value=reported_value, reported_unit=reported_unit,
                absence_reason=absence_reason, supersedes=supersedes,
            )

    def _append_lab(self, animal_id, episode_id, lineage_id, version_id, source_id, code,
                    *, observed_at, source_issued_at, recorded_at, model_visible_at,
                    reported_value, reported_unit=None, absence_reason=None, supersedes=None):
        scope = (_animal(animal_id), _identifier(episode_id), _identifier(lineage_id))
        version_id, source_id, code = map(_identifier, (version_id, source_id, code))
        if supersedes is not None:
            supersedes = _identifier(supersedes)
        observed, issued, visible = (
            None if x is None else _timestamp(x)
            for x in (observed_at, source_issued_at, model_visible_at)
        )
        recorded = _timestamp(recorded_at)
        if any(a is not None and b is not None and a > b for a, b in (
            (observed, issued), (observed, recorded), (observed, visible), (issued, visible),
        )):
            raise ValueError("Invalid lab fixture chronology")
        value, unit = _literal(reported_value), _literal(reported_unit)
        if value is None:
            if absence_reason not in _ABSENCE_REASONS or unit is not None:
                raise ValueError("A missing result requires an explicit absence state")
        elif absence_reason is not None:
            raise ValueError("A reported result cannot also be absent")

        try:
            if supersedes is not None:
                parent = self._db.execute(
                    """SELECT source_id, code, observed_at, source_issued_at, recorded_at,
                              model_visible_at FROM lab_versions
                       WHERE animal_id=? AND episode_id=? AND lineage_id=? AND version_id=?""",
                    (*scope, supersedes),
                ).fetchone()
                if parent is None or parent[:3] != (source_id, code, observed):
                    raise ValueError("Correction must match an earlier version of this reading")
                if (
                    recorded < parent[4]
                    or (issued is not None and parent[3] is not None and issued < parent[3])
                    or (visible is not None and (parent[5] is None or visible < parent[5]))
                ):
                    raise ValueError("Correction cannot precede its parent")
            cursor = self._db.execute(
                """INSERT INTO lab_versions (
                       animal_id, episode_id, lineage_id, version_id, source_id, code,
                       observed_at, source_issued_at, recorded_at, model_visible_at,
                       reported_value, reported_unit, absence_reason, supersedes
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*scope, version_id, source_id, code, observed, issued, recorded,
                 visible, value, unit, absence_reason, supersedes),
            )
        except sqlite3.IntegrityError:
            raise ValueError("Unknown episode, duplicate version or correction fork") from None
        return cursor.lastrowid

    def stage_lab_extract(self, animal_id, episode_id, lineage_id, version_id, *,
                          source_id, code, page, observed_at, reported_value, reported_unit,
                          low=None, high=None, supersedes=None):
        """Store an unconfirmed structured extract of a synthetic document."""
        key = (_animal(animal_id), *map(_identifier, (episode_id, lineage_id, version_id)))
        if type(page) is not int or not 1 <= page < 2**63:
            raise ValueError("Invalid document page")
        value, unit, low, high = map(_literal, (reported_value, reported_unit, low, high))
        if value is None or unit is None:
            raise ValueError("Extract requires a reported value and unit")
        lower, upper = _decimal(low), _decimal(high)
        if lower is not None and upper is not None and lower > upper:
            raise ValueError("Reference range inverted")
        self._insert(
            """INSERT INTO lab_extracts (
                   animal_id, episode_id, lineage_id, version_id, source_id, code,
                   page, observed_at, reported_value, reported_unit, low, high, supersedes
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (*key, _identifier(source_id), _identifier(code), page,
             None if observed_at is None else _timestamp(observed_at), value, unit, low, high,
             None if supersedes is None else _identifier(supersedes)),
        )

    def confirm_lab_extract(self, animal_id, episode_id, lineage_id, version_id, *, confirmed_at):
        """Atomically publish a draft as a visible lab version."""
        key = (_animal(animal_id), *map(_identifier, (episode_id, lineage_id, version_id)))
        confirmed_at = _timestamp(confirmed_at)
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            draft = self._db.execute(
                """SELECT source_id, code, observed_at, reported_value, reported_unit,
                          supersedes, confirmed_at, sequence FROM lab_extracts
                   WHERE animal_id=? AND episode_id=? AND lineage_id=? AND version_id=?""", key,
            ).fetchone()
            if draft is None:
                raise ValueError("Unknown synthetic extract")
            source, code, observed, value, unit, parent, previous, sequence = draft
            if previous is not None:
                if previous != confirmed_at:
                    raise ValueError("Extract already confirmed")
                return sequence
            sequence = self._append_lab(
                *key, source, code, observed_at=observed, source_issued_at=None,
                recorded_at=confirmed_at, model_visible_at=confirmed_at,
                reported_value=value, reported_unit=unit, supersedes=parent,
            )
            self._db.execute(
                "UPDATE lab_extracts SET confirmed_at=?, sequence=? WHERE sequence IS NULL "
                "AND animal_id=? AND episode_id=? AND lineage_id=? AND version_id=?",
                (confirmed_at, sequence, *key),
            )
            return sequence

    def _reviewed_lab_export(self, row):
        record = _lab_export(row)
        review = self._db.execute(
            "SELECT page, low, high, confirmed_at FROM lab_extracts WHERE sequence=?", (row[0],),
        ).fetchone()
        if review is None:
            return record
        page, low, high, confirmed = review
        value, lower, upper = map(_decimal, (record["reported_value"], low, high))
        flag = "range_unknown"
        if all(number is not None for number in (value, lower, upper)):
            flag = "below" if value < lower else "above" if value > upper else "within_reported_interval"
        record["review"] = {"status": "confirmed", "page": page, "low": low,
                            "high": high, "confirmed_at": confirmed}
        record["flag"] = flag
        return record

    def lab_as_of(self, animal_id, episode_id, cutoff_at, *, cutoff_sequence=None):
        """Project the newest visible fixture version per lineage, not the audit trail.

        An optional ledger watermark freezes appended rows (including cases
        backfilled with earlier visibility). For equal visibility times within
        that prefix, the higher sequence is newer. Unknown visibility is audit-only.
        """
        scope, cutoff_at = self._projection_args(animal_id, episode_id, cutoff_at, cutoff_sequence)
        with self._db:
            self._begin_episode_read(scope)
            return self._visible_labs(scope, cutoff_at, cutoff_sequence)

    def capture_episode_snapshot(self, animal_id, episode_id, cutoff_at):
        """Freeze handoff output and provenance in the transaction that sets both watermarks."""
        scope, cutoff_at = self._projection_args(animal_id, episode_id, cutoff_at, None)
        snapshot_id = uuid4().hex
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            if self._db.execute(
                "SELECT 1 FROM episodes WHERE animal_id=? AND id=?", scope,
            ).fetchone() is None:
                raise ValueError("Unknown synthetic episode")
            observation_sequence, lab_sequence = self._db.execute(
                """SELECT
                      (SELECT COALESCE(MAX(sequence), 0) FROM observations
                       WHERE animal_id=? AND episode_id=?),
                      (SELECT COALESCE(MAX(sequence), 0) FROM lab_versions
                       WHERE animal_id=? AND episode_id=?)""",
                (*scope, *scope),
            ).fetchone()
            handoff = self._project_handoff(scope, cutoff_at, lab_sequence, observation_sequence)
            handoff["timeline"].update(
                snapshot_id=snapshot_id,
                observation_cutoff_sequence=observation_sequence,
                provenance={
                    "policy_version": handoff["policy_version"],
                    "projection_version": _PROJECTION_VERSION,
                    "knowledge_revision": None,  # This synthetic projection uses no corpus.
                    "source_sha256": {
                        name: sha256(files("joy").joinpath(name).read_bytes()).hexdigest()
                        for name in ("core.py", "timeline.py")
                    },
                },
            )
            payload = json.dumps(handoff, allow_nan=False, sort_keys=True,
                                 separators=(",", ":")).encode("utf-8")
            self._db.execute(
                """INSERT INTO episode_snapshots
                   (id, animal_id, episode_id, cutoff_at, observation_sequence,
                    lab_sequence, payload, payload_sha256)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (snapshot_id, *scope, cutoff_at, observation_sequence, lab_sequence,
                 payload, sha256(payload).hexdigest()),
            )
        return snapshot_id

    def episode_handoff(self, animal_id, episode_id, cutoff_at=None, *,
                        cutoff_sequence=None, snapshot_id=None):
        if snapshot_id is not None:
            if cutoff_at is not None or cutoff_sequence is not None:
                raise ValueError("Snapshot already defines its cutoffs")
            scope = (_animal(animal_id), _identifier(episode_id))
            _identifier(snapshot_id)
            return self._frozen_handoff(scope, snapshot_id)
        scope, cutoff_at = self._projection_args(animal_id, episode_id, cutoff_at, cutoff_sequence)
        with self._db:
            self._begin_episode_read(scope)
            return self._project_handoff(scope, cutoff_at, cutoff_sequence, None)

    def _frozen_handoff(self, scope, snapshot_id):
        row = self._db.execute(
            """SELECT cutoff_at, observation_sequence, lab_sequence, payload, payload_sha256
               FROM episode_snapshots WHERE id=? AND animal_id=? AND episode_id=?""",
            (snapshot_id, *scope),
        ).fetchone()
        if row is not None:
            cutoff_at, observation_sequence, lab_sequence, payload, digest = row
            if isinstance(payload, bytes) and sha256(payload).hexdigest() == digest:
                try:
                    result = json.loads(payload)
                    timeline = result["timeline"]
                    if (
                        timeline["snapshot_id"], timeline["animal_id"], timeline["episode_id"],
                        timeline["as_of"], timeline["observation_cutoff_sequence"],
                        timeline["cutoff_sequence"],
                    ) == (snapshot_id, *scope, cutoff_at, observation_sequence, lab_sequence):
                        return result
                except (ValueError, KeyError, TypeError, RecursionError):
                    pass
        raise SnapshotUnavailable("Snapshot unavailable for this database and episode")

    def _project_handoff(self, scope, cutoff_at, cutoff_sequence, observation_sequence):
        from .core import RULES, build_handoff

        by_code = {}
        latest = {}
        for code, source, event, observed, recorded, reported in self._db.execute(
            """SELECT code, source_id, id, observed_at, recorded_at, reported
               FROM observations
               WHERE animal_id=? AND episode_id=? AND recorded_at <= ?
                 AND (? IS NULL OR sequence <= ?)
               ORDER BY code, source_id, observed_at DESC, recorded_at DESC, id""",
            (*scope, cutoff_at, observation_sequence, observation_sequence),
        ):
            if code not in RULES:
                continue
            tick = (observed, recorded)
            if latest.setdefault((code, source), tick) != tick:
                continue
            by_code.setdefault(code, []).append({
                "id": event, "source_id": source, "observed_at": observed,
                "recorded_at": recorded, "reported": None if reported is None else bool(reported),
            })

        observations, conflicts = {}, {}
        for code, reports in by_code.items():
            stated = {r["reported"] for r in reports if r["reported"] is not None}
            if len(stated) > 1:
                conflicts[code] = reports
                observations[code] = None
            else:
                observations[code] = next(iter(stated), None)

        result = build_handoff({"species": "dog", "observations": observations})
        if conflicts:
            # Keep the existing illustrative alerts triggered by a positive report
            # without representing an unresolved observation as an established value.
            alert_inputs = {**observations, **{code: True for code in conflicts}}
            policy = build_handoff({"species": "dog", "observations": alert_inputs})
            result.update(alerts=policy["alerts"], next_step=policy["next_step"])
        labs = self._visible_labs(scope, cutoff_at, cutoff_sequence)
        return {
            **result,
            "observation_conflicts": conflicts,
            "timeline": {"animal_id": scope[0], "episode_id": scope[1], "as_of": cutoff_at,
                         "cutoff_sequence": cutoff_sequence},
            "timeline_lab_versions": labs,
        }

    @staticmethod
    def _projection_args(animal_id, episode_id, cutoff_at, cutoff_sequence):
        scope = (_animal(animal_id), _identifier(episode_id))
        cutoff_at = _timestamp(cutoff_at)
        if cutoff_sequence is not None and (
            type(cutoff_sequence) is not int or not 0 <= cutoff_sequence < 2**63
        ):
            raise ValueError("Invalid fixture ledger sequence")
        return scope, cutoff_at

    def _begin_episode_read(self, scope):
        self._db.execute("BEGIN")
        if self._db.execute(
            "SELECT 1 FROM episodes WHERE animal_id=? AND id=?", scope,
        ).fetchone() is None:
            raise ValueError("Unknown synthetic episode")


    def _visible_labs(self, scope, cutoff_at, cutoff_sequence):
        rows = self._db.execute(
            f"""SELECT {', '.join(_LAB_FIELDS)} FROM lab_versions
                WHERE animal_id=? AND episode_id=?
                  AND model_visible_at <= ? AND (? IS NULL OR sequence <= ?)
                ORDER BY lineage_id, model_visible_at, sequence""",
            (*scope, cutoff_at, cutoff_sequence, cutoff_sequence),
        )
        latest = {}
        for row in rows:
            latest[row[2]] = self._reviewed_lab_export(row)
        return list(latest.values())

    def export_lab_audit(self, animal_id):
        """Export every fixture version for one animal without changing v1 export."""
        animal_id = _animal(animal_id)
        with self._db:
            self._db.execute("BEGIN")
            return self._export_lab_audit(animal_id)

    def _export_lab_audit(self, animal_id):
        if self._db.execute("SELECT 1 FROM animals WHERE id=?", (animal_id,)).fetchone() is None:
            raise ValueError("Unknown synthetic animal")
        versions = [self._reviewed_lab_export(row) for row in self._db.execute(
            f"SELECT {', '.join(_LAB_FIELDS)} FROM lab_versions WHERE animal_id=? ORDER BY sequence",
            (animal_id,),
        )]
        return {
            "schema_version": "joy.synthetic_lab_audit/1",
            "animal": {"id": animal_id, "species": "dog", "synthetic": True},
            "versions": versions,
        }

    def export_animal(self, animal_id):
        animal_id = _animal(animal_id)
        with self._db:
            self._db.execute("BEGIN")
            return self._export_animal(animal_id)

    def _export_animal(self, animal_id):
        if self._db.execute("SELECT 1 FROM animals WHERE id = ?", (animal_id,)).fetchone() is None:
            raise ValueError("Unknown synthetic animal")
        episodes = {row[0]: [] for row in self._db.execute(
            "SELECT id FROM episodes WHERE animal_id = ? ORDER BY id", (animal_id,),
        )}
        for ep, event, src, code, observed, recorded, reported in self._db.execute(
            """SELECT episode_id, id, source_id, code, observed_at, recorded_at, reported
               FROM observations WHERE animal_id = ?
               ORDER BY episode_id, observed_at, recorded_at, id""", (animal_id,),
        ):
            episodes[ep].append({
                "id": event, "kind": "observation", "code": code,
                "source": {"kind": "synthetic", "id": src},
                "observed_at": observed, "recorded_at": recorded,
                "reported": None if reported is None else bool(reported),
                "verification": "synthetic_unverified",
            })
        return {
            "schema_version": "joy.synthetic_timeline/1",
            "animal": {"id": animal_id, "species": "dog", "synthetic": True},
            "episodes": [{"id": ep, "observations": rows} for ep, rows in episodes.items()],
        }

    def export_animal_bundle(self, animal_id):
        animal_id = _animal(animal_id)
        with self._db:
            self._db.execute("BEGIN")
            return {
                "schema_version": "joy.synthetic_animal_export/1",
                "timeline": self._export_animal(animal_id),
                "lab_audit": self._export_lab_audit(animal_id),
            }

    def delete_animal(self, animal_id):
        with self._db:
            cursor = self._db.execute("DELETE FROM animals WHERE id = ?", (_animal(animal_id),))
        return cursor.rowcount == 1
