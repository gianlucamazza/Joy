from pathlib import Path
from contextlib import closing
import sqlite3
import tempfile
import unittest

from joy.timeline import SyntheticTimeline


class TimelineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "synthetic.sqlite"
        self.store = self.enterContext(SyntheticTimeline(self.path))
        for animal in ("synthetic-a", "synthetic-b"):
            self.store.create_animal(animal)
            self.store.create_episode(animal, "episode-a")

    def add(self, animal, event, second, observed):
        self.store.add_observation(
            animal, "episode-a", event, "fixture-1", "sample-observation",
            f"2026-01-01T10:00:{second:02d}Z", "2026-01-01T11:00:00Z", observed,
        )

    def test_persistent_timeline_preserves_order_unknown_and_provenance(self):
        self.add("synthetic-a", "event-2", 2, None)
        self.add("synthetic-a", "event-1", 1, False)
        self.add("synthetic-b", "event-1", 1, True)
        with SyntheticTimeline(self.path) as opened:
            export = opened.export_animal("synthetic-a")
        events = export["episodes"][0]["observations"]
        self.assertEqual([row["id"] for row in events], ["event-1", "event-2"])
        self.assertIs(events[0]["reported"], False)
        self.assertIsNone(events[1]["reported"])
        self.assertEqual(events[0]["source"], {"kind": "synthetic", "id": "fixture-1"})
        self.assertEqual(events[1]["verification"], "synthetic_unverified")
        self.assertEqual(events[1]["recorded_at"], "2026-01-01T11:00:00Z")

    def test_delete_is_scoped_and_persists(self):
        self.add("synthetic-a", "event-1", 1, True)
        self.add("synthetic-b", "event-1", 1, False)
        self.assertTrue(self.store.delete_animal("synthetic-a"))
        self.assertFalse(self.store.delete_animal("synthetic-a"))
        with SyntheticTimeline(self.path) as opened:
            with self.assertRaises(ValueError):
                opened.export_animal("synthetic-a")
            self.assertEqual(len(opened.export_animal("synthetic-b")["episodes"][0]["observations"]), 1)
            opened.create_animal("synthetic-a")
            opened.create_episode("synthetic-a", "episode-a")
            self.assertEqual(opened.export_animal("synthetic-a")["episodes"][0]["observations"], [])

    def test_rejects_out_of_scope_and_duplicate_events(self):
        self.add("synthetic-a", "event-1", 1, True)
        for args in (
            ("synthetic-a", "event-1", 2, False),
            ("synthetic-missing", "event-1", 2, False),
            ("synthetic-a", "event-2", 1, "true"),
            ("synthetic-a", "event-3", 99, True),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.add(*args)
        self.assertEqual(len(self.store.export_animal("synthetic-a")["episodes"][0]["observations"]), 1)

    def test_refuses_to_initialize_an_unrelated_database(self):
        other = Path(self.tmp.name) / "unrelated.sqlite"
        with closing(sqlite3.connect(other)) as conn, conn:
            conn.execute("CREATE TABLE unrelated (id INTEGER)")
        with self.assertRaises(ValueError):
            SyntheticTimeline(other)
        with closing(sqlite3.connect(other)) as conn, conn:
            self.assertEqual(conn.execute("SELECT name FROM sqlite_schema").fetchall(),
                             [("unrelated",)])

    def test_episode_ids_and_events_are_separately_scoped(self):
        self.store.create_episode("synthetic-a", "episode-b")
        self.add("synthetic-a", "event-1", 1, True)
        self.store.add_observation(
            "synthetic-a", "episode-b", "event-1", "fixture-2", "sample-observation",
            "2026-01-01T10:00:00Z", "2026-01-01T11:00:00Z", False,
        )
        self.assertEqual(
            [x["observations"][0]["reported"] for x in self.store.export_animal("synthetic-a")["episodes"]],
            [True, False],
        )

    def lab(self, version="v1", *, animal="synthetic-a", episode="episode-a",
            lineage="reading-a", source="fixture-a", code="mock-assay", parent=None,
            value="7.00", unit="mock-unit", absent=None, observed="2026-01-01T10:00:00Z",
            issued="2026-01-01T12:00:00Z", recorded="2026-01-01T14:55:00Z",
            visible="2026-01-01T15:00:00Z"):
        return self.store.add_lab_version(
            animal, episode, lineage, version, source, code,
            observed_at=observed, source_issued_at=issued, recorded_at=recorded,
            model_visible_at=visible, reported_value=value, reported_unit=unit,
            absence_reason=absent, supersedes=parent,
        )

    def view(self, when, **kwargs):
        return self.store.lab_as_of("synthetic-a", "episode-a", when, **kwargs)

    def test_lab_as_of_does_not_backdate_and_preserves_audit(self):
        self.add("synthetic-a", "existing-event", 1, False)
        legacy_export = self.store.export_animal("synthetic-a")
        seq = self.lab()
        self.lab("v2", parent="v1", value="9", issued="2026-01-02T08:30:00Z",
                 recorded="2026-01-02T08:55:00Z", visible="2026-01-02T09:00:00Z")
        self.lab("other", lineage="reading-b", source="fixture-b", value="00",
                 visible="2026-01-01T15:00:00Z")
        self.lab("hidden", lineage="reading-c", visible=None)
        self.lab("missing", lineage="reading-d", value=None, unit=None,
                 absent="not_collected", visible="2026-01-02T10:00:00Z")
        self.lab(animal="synthetic-b")
        for cutoff in ("2026-01-01T13:00:00Z", "2026-01-01T14:59:59Z"):
            self.assertEqual(self.view(cutoff), [])
        self.assertEqual([x["version_id"] for x in self.view(
            "2026-01-01T15:00:00Z", cutoff_sequence=seq)], ["v1"])
        previous = self.view("2026-01-01T16:00:00Z")
        self.assertEqual([x["version_id"] for x in previous], ["v1", "other"])
        self.assertEqual(previous[0]["reported_value"], "7.00")
        self.assertEqual(previous[1]["reported_value"], "00")
        current = self.view("2026-01-02T10:00:00Z")
        self.assertEqual([x["version_id"] for x in current], ["v2", "other", "missing"])
        self.assertEqual(current[0]["supersedes"], "v1")
        self.assertEqual(current[2]["absence_reason"], "not_collected")
        self.assertIsNone(current[2]["reported_value"])
        self.assertEqual(self.store.export_animal("synthetic-a"), legacy_export)
        with SyntheticTimeline(self.path) as reopened:
            audit = reopened.export_lab_audit("synthetic-a")
            self.assertEqual(audit["schema_version"], "joy.synthetic_lab_audit/1")
            self.assertEqual([x["version_id"] for x in audit["versions"]],
                             ["v1", "v2", "other", "hidden", "missing"])
            self.assertIsNone(audit["versions"][3]["model_visible_at"])
            self.assertNotEqual(audit, reopened.export_lab_audit("synthetic-b"))
            self.assertEqual(reopened.lab_as_of("synthetic-a", "episode-a",
                                               "2026-01-02T10:00:00Z"), current)

    def test_lab_rejects_wrong_parent_forks_and_out_of_scope(self):
        self.lab("v1")
        self.store.create_episode("synthetic-a", "episode-b")
        for kwargs in (
            {"parent": "absent"},
            {"parent": "v1", "animal": "synthetic-b"},
            {"parent": "v1", "episode": "episode-b"},
            {"parent": "v1", "lineage": "wrong"},
            {"parent": "v1", "source": "other"},
            {"parent": "v1", "code": "other"},
            {"parent": "v1", "visible": "2026-01-01T14:59:59Z"},
            {"episode": "absent"},
            {"value": None},
            {"absent": "unknown"},
            {"issued": "2026-01-01T09:59:59Z"},
            {"visible": "2026-01-01T11:59:59Z"},
            {},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.lab("v2", **kwargs)
        first = self.view("2026-01-01T15:00:00Z")[0]["sequence"]
        self.lab("v2", parent="v1")
        self.assertEqual(self.view("2026-01-01T15:00:00Z",
                                   cutoff_sequence=first)[0]["version_id"], "v1")
        self.assertEqual(self.view("2026-01-01T15:00:00Z")[0]["version_id"], "v2")
        with self.assertRaises(ValueError):
            self.lab("v3", parent="v1")
        with self.assertRaises(ValueError):
            self.store.lab_as_of("synthetic-b", "episode-b", "2026-01-01T15:00:00Z")
        self.assertEqual(self.store.export_lab_audit("synthetic-b")["versions"], [])

    def test_frozen_ledger_excludes_backfilled_fixture_records(self):
        frozen_sequence = self.lab()
        self.lab("late", lineage="reading-b", visible="2026-01-01T14:00:00Z")
        cutoff = "2026-01-01T16:00:00Z"
        self.assertEqual([x["version_id"] for x in self.view(cutoff)], ["v1", "late"])
        self.assertEqual([x["version_id"] for x in self.view(
            cutoff, cutoff_sequence=frozen_sequence)], ["v1"])

    @staticmethod
    def restore_legacy_observation_schema(conn):
        conn.execute("DROP TABLE episode_snapshots")
        conn.execute("ALTER TABLE observations RENAME TO observations_v4")
        conn.execute("""CREATE TABLE observations (
            animal_id TEXT NOT NULL, episode_id TEXT NOT NULL, id TEXT NOT NULL,
            source_id TEXT NOT NULL, code TEXT NOT NULL, observed_at TEXT NOT NULL,
            recorded_at TEXT NOT NULL, reported INTEGER CHECK (reported IN (0, 1)),
            PRIMARY KEY (animal_id, episode_id, id),
            FOREIGN KEY (animal_id, episode_id) REFERENCES episodes(animal_id, id) ON DELETE CASCADE
        )""")
        conn.execute("""INSERT INTO observations
            SELECT animal_id, episode_id, id, source_id, code, observed_at, recorded_at, reported
            FROM observations_v4""")
        conn.execute("DROP TABLE observations_v4")

    def test_snapshot_schema_migrates_v3_without_changing_exports(self):
        self.add("synthetic-a", "old-event", 1, None)
        self.lab()
        before = self.store.export_animal_bundle("synthetic-a")
        with closing(sqlite3.connect(self.path)) as conn, conn:
            self.restore_legacy_observation_schema(conn)
            conn.execute("PRAGMA user_version = 3")
        with SyntheticTimeline(self.path) as opened:
            self.assertEqual(opened.export_animal_bundle("synthetic-a"), before)
            snapshot = opened.capture_episode_snapshot(
                "synthetic-a", "episode-a", "2026-01-01T16:00:00Z",
            )
            frozen = opened.episode_handoff("synthetic-a", "episode-a", snapshot_id=snapshot)
        with SyntheticTimeline(self.path, read_only=True) as opened:
            self.assertEqual(opened.episode_handoff(
                "synthetic-a", "episode-a", snapshot_id=snapshot), frozen)

    def test_review_schema_migrates_v2_with_existing_lab(self):
        self.lab()
        before = self.store.export_lab_audit("synthetic-a")
        with closing(sqlite3.connect(self.path)) as conn, conn:
            self.restore_legacy_observation_schema(conn)
            conn.execute("DROP TABLE lab_extracts")
            conn.execute("PRAGMA user_version = 2")
        with SyntheticTimeline(self.path) as opened:
            self.assertEqual(opened.export_lab_audit("synthetic-a"), before)
        with SyntheticTimeline(self.path, read_only=True) as opened:
            self.assertEqual(opened.export_lab_audit("synthetic-a"), before)

    def test_lab_migrates_v1_and_cascades_on_deletion(self):
        self.add("synthetic-a", "old-event", 1, True)
        before = self.store.export_animal("synthetic-a")
        with closing(sqlite3.connect(self.path)) as conn, conn:
            self.restore_legacy_observation_schema(conn)
            conn.execute("DROP TABLE lab_extracts")
            conn.execute("DROP TABLE IF EXISTS lab_versions")
            conn.execute("PRAGMA user_version = 1")
        with SyntheticTimeline(self.path) as opened:
            self.assertEqual(opened.export_animal("synthetic-a"), before)
        self.lab()
        self.lab(animal="synthetic-b")
        self.assertTrue(self.store.delete_animal("synthetic-a"))
        self.store.create_animal("synthetic-a")
        self.store.create_episode("synthetic-a", "episode-a")
        self.assertEqual(self.store.export_lab_audit("synthetic-a")["versions"], [])
        self.assertEqual(len(self.store.export_lab_audit("synthetic-b")["versions"]), 1)
