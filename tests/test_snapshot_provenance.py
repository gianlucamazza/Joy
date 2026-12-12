from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from joy import core
from joy.timeline import SnapshotUnavailable, SyntheticTimeline


class SnapshotProvenanceTest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(directory) / "fixture.sqlite"
        self.scope = ("synthetic-a", "episode")
        self.as_of = "2026-03-01T10:00:00Z"
        with SyntheticTimeline(self.path) as db:
            db.create_animal(self.scope[0])
            db.create_episode(*self.scope)

    def test_snapshot_preserves_output_and_versions_when_policy_changes(self):
        with SyntheticTimeline(self.path) as db:
            sid = db.capture_episode_snapshot(*self.scope, self.as_of)
            frozen = db.episode_handoff(*self.scope, snapshot_id=sid)
        with SyntheticTimeline(self.path, read_only=True) as db:
            with patch.object(core, "POLICY_VERSION", "fictional-next-policy"):
                self.assertEqual(db.episode_handoff(*self.scope, self.as_of)["policy_version"],
                                 "fictional-next-policy")
                self.assertEqual(db.episode_handoff(*self.scope, snapshot_id=sid), frozen)
        provenance = frozen["timeline"]["provenance"]
        self.assertEqual(provenance["policy_version"], frozen["policy_version"])
        self.assertEqual(provenance["projection_version"], "joy.synthetic_episode_handoff/1")
        self.assertIsNone(provenance["knowledge_revision"])
        for digest in provenance["source_sha256"].values():
            self.assertRegex(digest, r"^[a-f0-9]{64}$")
        self.assertEqual(set(provenance["source_sha256"]), {"core.py", "timeline.py"})

    def test_v4_snapshot_is_not_replayed_under_current_policy(self):
        with sqlite3.connect(self.path) as db:
            db.execute("DROP TABLE episode_snapshots")
            db.execute("""CREATE TABLE episode_snapshots (
                id TEXT PRIMARY KEY NOT NULL, animal_id TEXT NOT NULL,
                episode_id TEXT NOT NULL, cutoff_at TEXT NOT NULL,
                observation_sequence INTEGER NOT NULL, lab_sequence INTEGER NOT NULL,
                FOREIGN KEY(animal_id, episode_id) REFERENCES episodes(animal_id, id)
                ON DELETE CASCADE
            )""")
            db.execute("INSERT INTO episode_snapshots VALUES (?, ?, ?, ?, 0, 0)",
                       ("old", *self.scope, self.as_of))
            db.execute("PRAGMA user_version=4")
        with SyntheticTimeline(self.path) as db:
            with self.assertRaises(SnapshotUnavailable):
                db.episode_handoff(*self.scope, snapshot_id="old")
            sid = db.capture_episode_snapshot(*self.scope, self.as_of)
            self.assertEqual(db.episode_handoff(*self.scope, snapshot_id=sid)["timeline"]["snapshot_id"],
                             sid)

    def test_corrupted_payload_is_unavailable_without_recomputing(self):
        with SyntheticTimeline(self.path) as db:
            sid = db.capture_episode_snapshot(*self.scope, self.as_of)
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE episode_snapshots SET payload=? WHERE id=?", (b'{}', sid))
        with SyntheticTimeline(self.path, read_only=True) as db:
            with self.assertRaises(SnapshotUnavailable):
                db.episode_handoff(*self.scope, snapshot_id=sid)
