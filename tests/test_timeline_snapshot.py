import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from joy.timeline import SyntheticTimeline


class TimelineSnapshotTest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(directory) / "fixture.sqlite"
        self.cutoff = "2026-03-01T10:00:00Z"
        self.next_day = "2026-03-02T10:00:00Z"
        self.animal, self.episode = "synthetic-snapshot", "episode"
        with SyntheticTimeline(self.path) as db:
            db.create_animal(self.animal)
            db.create_episode(self.animal, self.episode)

    def cli(self, action, *options, path=None, animal=None, episode=None):
        executable = os.environ.get("JOY_TEST_EXECUTABLE")
        command = [executable] if executable else [sys.executable, "-m", "joy"]
        command.extend(["timeline", action, "--db", str(path or self.path),
                        "--animal", animal or self.animal])
        if action != "delete":
            command.extend(["--episode", episode or self.episode])
        return subprocess.run([*command, *options], capture_output=True, text=True)

    def report(self, action, *options):
        result = self.cli(action, *options)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def lab(self, db, version, visible, *, lineage="reading", parent=None,
            value="2.00", unit="fixture-unit", absence=None):
        return db.add_lab_version(
            self.animal, self.episode, lineage, version, "fixture", "example",
            observed_at="2026-03-01T08:00:00Z", source_issued_at="2026-03-01T09:00:00Z",
            recorded_at=self.cutoff, model_visible_at=visible, reported_value=value,
            reported_unit=unit, absence_reason=absence, supersedes=parent,
        )

    def test_backdated_observation_does_not_change_frozen_handoff(self):
        with SyntheticTimeline(self.path) as db:
            sequence = self.lab(db, "initial", self.cutoff)
            self.lab(db, "unknown", None, lineage="hidden")
            self.lab(db, "missing", self.cutoff, lineage="absent", value=None, unit=None,
                     absence="result_not_available")
        legacy = ("--as-of", self.cutoff, "--cutoff-sequence", str(sequence))
        snapshot = self.report("snapshot", "--as-of", self.cutoff)["snapshot_id"]
        frozen = self.report("handoff", "--snapshot", snapshot)
        live_before = self.report("handoff", *legacy)
        with SyntheticTimeline(self.path) as db:
            db.add_observation(self.animal, self.episode, "late-append", "fixture", "collapse",
                               "2026-03-01T09:00:00Z", self.cutoff, True)
            self.lab(db, "same-second", self.cutoff, parent="initial", value="3.00")
            self.lab(db, "next-day", self.next_day, parent="same-second", value="4.00")

        self.assertEqual(self.report("handoff", "--snapshot", snapshot), frozen)
        self.assertEqual(frozen["alerts"], [])
        self.assertIn("collapse", frozen["unknown_observations"])
        rows = frozen["timeline_lab_versions"]
        self.assertEqual([row["version_id"] for row in rows], ["missing", "initial"])
        self.assertEqual(rows[0]["absence_reason"], "result_not_available")
        self.assertIsNone(rows[0]["reported_value"])
        self.assertEqual((rows[1]["reported_value"], rows[1]["reported_unit"]),
                         ("2.00", "fixture-unit"))

        live_after = self.report("handoff", *legacy)
        self.assertEqual(live_after["timeline_lab_versions"], live_before["timeline_lab_versions"])
        self.assertEqual([item["rule"] for item in live_after["alerts"]], ["collapse"])
        for cutoff, version in ((self.cutoff, "same-second"), (self.next_day, "next-day")):
            snapshot = self.report("snapshot", "--as-of", cutoff)["snapshot_id"]
            report = self.report("handoff", "--snapshot", snapshot)
            self.assertEqual([item["rule"] for item in report["alerts"]], ["collapse"])
            self.assertEqual([row["version_id"] for row in report["timeline_lab_versions"]],
                             ["missing", version])

    def test_snapshot_requires_its_database_and_episode_and_expires_on_deletion(self):
        other_path = self.path.with_name("other.sqlite")
        with SyntheticTimeline(other_path) as db:
            db.create_animal(self.animal)
            db.create_episode(self.animal, self.episode)
        with SyntheticTimeline(self.path) as db:
            db.create_episode(self.animal, "other")
            db.create_animal("synthetic-other")
            db.create_episode("synthetic-other", self.episode)
            db.add_observation("synthetic-other", self.episode, "event", "fixture", "collapse",
                               self.cutoff, self.cutoff, True)
            db.add_observation(self.animal, "other", "event", "fixture", "collapse",
                               self.cutoff, self.cutoff, True)
        snapshot = self.report("snapshot", "--as-of", self.cutoff)["snapshot_id"]
        self.assertEqual(self.report("handoff", "--snapshot", snapshot)["alerts"], [])
        for scope in ({"path": other_path}, {"animal": "synthetic-other"}, {"episode": "other"}):
            self.assert_unavailable(self.cli("handoff", "--snapshot", snapshot, **scope))
        self.assert_unavailable(self.cli("handoff", "--snapshot", "missing"))
        self.report("delete", "--confirm")
        self.assert_unavailable(self.cli("handoff", "--snapshot", snapshot))
        with SyntheticTimeline(self.path) as db:
            db.create_animal(self.animal)
            db.create_episode(self.animal, self.episode)
        self.assert_unavailable(self.cli("handoff", "--snapshot", snapshot))

    def assert_unavailable(self, result):
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("Historical snapshot unavailable", json.loads(result.stderr)["error"])
