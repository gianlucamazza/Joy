"""Local persistence for synthetic canine research examples, not clinical records."""
from datetime import datetime
import re
import sqlite3

_APP_ID = 0x4A4F5901
_VERSION = 1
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
                objects = self._db.execute("SELECT 1 FROM sqlite_schema LIMIT 1").fetchone()
                if app_id or version or objects:
                    raise ValueError("Not a supported JOY synthetic timeline database")
                for statement in _DDL:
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
