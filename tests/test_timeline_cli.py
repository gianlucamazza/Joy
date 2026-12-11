import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from joy.__main__ import main
from joy.timeline import SyntheticTimeline


class TimelineCliTest(unittest.TestCase):
    def test_handoff_projects_episode_at_cutoff(self):
        early = "2026-01-01T10:00:00Z"
        late = "2026-01-02T10:00:00Z"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.sqlite"
            with SyntheticTimeline(path) as db:
                db.create_animal("synthetic-a")
                db.create_episode("synthetic-a", "episode")
                db.add_observation("synthetic-a", "episode", "a", "fixture", "collapse",
                                   early, early, True)
                db.add_observation("synthetic-a", "episode", "b", "fixture", "collapse",
                                   early, late, False)
                for version, stamp, value, parent in (
                    ("original", early, "2.00", None), ("correction", late, "3.00", "original")
                ):
                    db.add_lab_version("synthetic-a", "episode", "reading", version,
                                       "fixture", "example", observed_at=early,
                                       source_issued_at=stamp, recorded_at=stamp,
                                       model_visible_at=stamp, reported_value=value,
                                       supersedes=parent)
            args = ["timeline", "handoff", "--db", str(path), "--animal", "synthetic-a",
                    "--episode", "episode", "--as-of", early]
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main(args), 0)
            report = json.loads(output.getvalue())
            self.assertEqual([alert["rule"] for alert in report["alerts"]], ["collapse"])
            self.assertEqual(report["timeline_lab_versions"][0]["reported_value"], "2.00")
            args[args.index("episode")] = "missing"
            with contextlib.redirect_stdout(io.StringIO()) as output, contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(args), 2)
            self.assertEqual(output.getvalue(), "")
