from pathlib import Path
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
        with sqlite3.connect(other) as conn:
            conn.execute("CREATE TABLE unrelated (id INTEGER)")
        with self.assertRaises(ValueError):
            SyntheticTimeline(other)
        with sqlite3.connect(other) as conn:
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
