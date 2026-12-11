import unittest

from joy.timeline import SyntheticTimeline


class LabReviewTest(unittest.TestCase):
    def test_draft_becomes_visible_only_after_confirmation(self):
        early = "2026-01-01T10:00:00Z"
        late = "2026-01-02T10:00:00Z"
        with SyntheticTimeline() as db:
            db.create_animal("synthetic-a")
            db.create_episode("synthetic-a", "episode")
            scope = ("synthetic-a", "episode", "reading", "original")
            db.stage_lab_extract(*scope, source_id="fixture", code="example", page=2,
                                 observed_at=early, reported_value="2.00", reported_unit="mg/dL",
                                 low="0.5", high="1.8")
            self.assertEqual(db.lab_as_of(*scope[:2], late), [])
            db.confirm_lab_extract(*scope, confirmed_at=late)
            self.assertEqual(db.lab_as_of(*scope[:2], early), [])
            report = db.episode_handoff(*scope[:2], late)
            lab = report["timeline_lab_versions"][0]
            self.assertEqual((lab["review"]["page"], lab["reported_value"], lab["flag"]),
                             (2, "2.00", "above"))
            self.assertEqual(db.export_lab_audit(scope[0])["versions"][0], lab)
            db.stage_lab_extract(*scope[:3], "correction", source_id="fixture", code="example",
                                 page=3, observed_at=early, reported_value="1.00",
                                 reported_unit="mg/dL", low="0.5", high="1.8",
                                 supersedes="original")
            final = "2026-01-03T10:00:00Z"
            sequence = db.confirm_lab_extract(*scope[:3], "correction", confirmed_at=final)
            self.assertEqual(db.confirm_lab_extract(*scope[:3], "correction",
                                                    confirmed_at=final), sequence)
            self.assertEqual(db.lab_as_of(*scope[:2], late)[0]["version_id"], "original")
            self.assertEqual(db.lab_as_of(*scope[:2], final)[0]["flag"], "within_reported_interval")

            db.stage_lab_extract(*scope[:2], "draft", "first", source_id="fixture",
                                 code="example", page=1, observed_at=early,
                                 reported_value="1", reported_unit="mg/dL")
            db.delete_animal(scope[0])
            db.create_animal(scope[0])
            db.create_episode(*scope[:2])
            self.assertEqual(db.export_lab_audit(scope[0])["versions"], [])
            with self.assertRaises(ValueError):
                db.confirm_lab_extract(*scope[:2], "draft", "first", confirmed_at=final)
