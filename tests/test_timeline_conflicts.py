from itertools import product
import unittest

from joy.timeline import SyntheticTimeline


class TimelineConflictTest(unittest.TestCase):
    scope = ("synthetic-a", "episode")
    first = "2026-03-01T10:00:00Z"
    later = "2026-03-02T10:00:00Z"

    def new_timeline(self):
        db = self.enterContext(SyntheticTimeline())
        db.create_animal(self.scope[0])
        db.create_episode(*self.scope)
        return db

    def add(self, db, event, source, value, *, time=None):
        t = time or self.first
        db.add_observation(*self.scope, event, source, "collapse", t, t, value)

    def test_conflict_retains_both_sources_and_no_winner_under_id_or_order_swaps(self):
        positive = self.new_timeline()
        self.add(positive, "only", "source-yes", True)
        positive_step = positive.episode_handoff(*self.scope, self.first)["next_step"]
        negative = self.new_timeline()
        self.add(negative, "only", "source-no", False)
        negative_step = negative.episode_handoff(*self.scope, self.first)["next_step"]
        self.assertNotEqual(positive_step, negative_step)
        for swap_ids, swap_order in product((False, True), repeat=2):
            with self.subTest(swap_ids=swap_ids, swap_order=swap_order):
                db = self.new_timeline()
                rows = [("a" if not swap_ids else "z", "source-yes", True),
                        ("z" if not swap_ids else "a", "source-no", False)]
                for row in (reversed(rows) if swap_order else rows):
                    self.add(db, *row)
                output = db.episode_handoff(*self.scope, self.first)
                self.assertIsNone(output["reported_observations"]["collapse"])
                conflict = output["observation_conflicts"]["collapse"]
                self.assertEqual([(x["source_id"], x["reported"]) for x in conflict],
                                 [("source-no", False), ("source-yes", True)])
                self.assertEqual({x["id"] for x in conflict}, {"a", "z"})
                self.assertTrue(all(x["observed_at"] == self.first for x in conflict))
                self.assertEqual([x["rule"] for x in output["alerts"]], ["collapse"])
                self.assertEqual(output["next_step"], positive_step)

    def test_update_only_replaces_own_projection_and_frozen_handoff_is_unchanged(self):
        db = self.new_timeline()
        self.add(db, "a", "source-yes", True)
        self.add(db, "b", "source-no", False)
        sid = db.capture_episode_snapshot(*self.scope, self.first)
        original = db.episode_handoff(*self.scope, snapshot_id=sid)
        self.add(db, "c", "source-yes", False, time=self.later)
        self.assertEqual(db.episode_handoff(*self.scope, snapshot_id=sid), original)
        self.assertEqual(len(original["observation_conflicts"]["collapse"]), 2)
        current = db.episode_handoff(*self.scope, self.later)
        self.assertEqual(current["observation_conflicts"], {})
        self.assertIs(current["reported_observations"]["collapse"], False)
        self.assertEqual(current["alerts"], [])
        self.assertEqual(len(db.export_animal(self.scope[0])["episodes"][0]["observations"]), 3)

    def test_same_source_ties_are_not_broken_by_arbitrary_event_id(self):
        db = self.new_timeline()
        self.add(db, "first", "same-source", True)
        self.add(db, "last", "same-source", False)
        current = db.episode_handoff(*self.scope, self.first)
        self.assertIsNone(current["reported_observations"]["collapse"])
        self.assertEqual(len(current["observation_conflicts"]["collapse"]), 2)
