"""Local persistence for synthetic canine research examples, not clinical records."""
from datetime import datetime
import re
import sqlite3

_APP_ID = 0x4A4F5901
_VERSION = 2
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
    """CREATE TABLE observations (
           animal_id TEXT NOT NULL, episode_id TEXT NOT NULL, id TEXT NOT NULL,
           source_id TEXT NOT NULL, code TEXT NOT NULL, observed_at TEXT NOT NULL,
           recorded_at TEXT NOT NULL, reported INTEGER CHECK (reported IN (0, 1)),
           PRIMARY KEY (animal_id, episode_id, id),
           FOREIGN KEY (animal_id, episode_id) REFERENCES episodes(animal_id, id) ON DELETE CASCADE
       )""",
)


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


class SyntheticTimeline:
    """Versioned SQLite fixture store. It does not detect or protect private data."""

    def __init__(self, path=":memory:"):
        self._db = sqlite3.connect(path)
        try:
            self._db.execute("PRAGMA foreign_keys = ON")
            with self._db:
                self._db.execute("BEGIN IMMEDIATE")
                app_id = self._db.execute("PRAGMA application_id").fetchone()[0]
                version = self._db.execute("PRAGMA user_version").fetchone()[0]
                if (app_id, version) == (_APP_ID, _VERSION):
                    return
                if (app_id, version) == (_APP_ID, 1):
                    for statement in _LAB_DDL:
                        self._db.execute(statement)
                else:
                    objects = self._db.execute("SELECT 1 FROM sqlite_schema LIMIT 1").fetchone()
                    if app_id or version or objects:
                        raise ValueError("Not a supported JOY synthetic timeline database")
                    for statement in _DDL + _LAB_DDL:
                        self._db.execute(statement)
                    self._db.execute(f"PRAGMA application_id = {_APP_ID}")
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
            "INSERT INTO observations VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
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
            with self._db:
                self._db.execute("BEGIN IMMEDIATE")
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

    def lab_as_of(self, animal_id, episode_id, cutoff_at, *, cutoff_sequence=None):
        """Project the newest visible fixture version per lineage, not the audit trail.

        An optional ledger watermark freezes appended rows (including cases
        backfilled with earlier visibility). For equal visibility times within
        that prefix, the higher sequence is newer. Unknown visibility is audit-only.
        """
        scope = (_animal(animal_id), _identifier(episode_id))
        cutoff_at = _timestamp(cutoff_at)
        if cutoff_sequence is not None and (
            type(cutoff_sequence) is not int or not 0 <= cutoff_sequence < 2**63
        ):
            raise ValueError("Invalid fixture ledger sequence")
        with self._db:
            self._db.execute("BEGIN")
            if self._db.execute(
                "SELECT 1 FROM episodes WHERE animal_id=? AND id=?", scope,
            ).fetchone() is None:
                raise ValueError("Unknown synthetic episode")
            rows = self._db.execute(
                f"""SELECT {', '.join(_LAB_FIELDS)} FROM lab_versions
                    WHERE animal_id=? AND episode_id=?
                      AND model_visible_at <= ? AND (? IS NULL OR sequence <= ?)
                    ORDER BY lineage_id, model_visible_at, sequence""",
                (*scope, cutoff_at, cutoff_sequence, cutoff_sequence),
            )
            latest = {}
            for row in rows:
                latest[row[2]] = _lab_export(row)
            return list(latest.values())

    def export_lab_audit(self, animal_id):
        """Export every fixture version for one animal without changing v1 export."""
        animal_id = _animal(animal_id)
        with self._db:
            self._db.execute("BEGIN")
            if self._db.execute("SELECT 1 FROM animals WHERE id=?", (animal_id,)).fetchone() is None:
                raise ValueError("Unknown synthetic animal")
            versions = [_lab_export(row) for row in self._db.execute(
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

    def delete_animal(self, animal_id):
        with self._db:
            cursor = self._db.execute("DELETE FROM animals WHERE id = ?", (_animal(animal_id),))
        return cursor.rowcount == 1
