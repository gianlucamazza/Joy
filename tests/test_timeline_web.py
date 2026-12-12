import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class TimelineWebTest(unittest.TestCase):
    def test_build_keeps_frozen_snapshots_separate_from_audit_in_both_languages(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            subprocess.run(
                [sys.executable, "examples/timeline_web/build.py", directory],
                cwd=ROOT, check=True, timeout=10,
            )
            captures = []
            for key, day, value, version, alerts in (
                ("first-capture", "01", "2.00", "initial", []),
                ("second-capture", "02", "3.00", "corrected", ["collapse"]),
            ):
                report = json.loads((output / f"{key}.json").read_text(encoding="utf-8"))
                timeline = report["timeline"]
                captures.append(timeline)
                with self.subTest(download=key):
                    self.assertEqual(timeline["animal_id"], "synthetic-web")
                    self.assertEqual(timeline["episode_id"], "episode-a")
                    self.assertEqual(timeline["as_of"], f"2026-03-{day}T10:00:00Z")
                    self.assertTrue(timeline["snapshot_id"])
                    self.assertEqual([row["rule"] for row in report["alerts"]], alerts)
                    self.assertEqual(
                        [(row["version_id"], row["reported_value"])
                         for row in report["timeline_lab_versions"]],
                        [(version, value)],
                    )
            self.assertNotEqual(captures[0]["snapshot_id"], captures[1]["snapshot_id"])
            for watermark in ("cutoff_sequence", "observation_cutoff_sequence"):
                self.assertLess(captures[0][watermark], captures[1][watermark])
            for page, language, unknown, no_alerts, alert in (
                ("index.html", "en", "Unknown", "No alerts in this snapshot", "Reported collapse"),
                ("it.html", "it", "Sconosciuto", "Nessun avviso in questo snapshot", "Collasso riferito"),
            ):
                with self.subTest(language=language):
                    html = (output / page).read_text(encoding="utf-8")
                    self.assertIn(f'<html lang="{language}">', html)
                    first, second = (
                        html.split(f'<section aria-labelledby="{key}">', 1)[1].split("</section>", 1)[0]
                        for key in ("first-capture", "second-capture")
                    )
                    for key in ("first-capture", "second-capture"):
                        self.assertIn(f'href="#{key}"', html)
                        self.assertIn(f'<h3 id="{key}" tabindex="-1">', html)
                    self.assertIn('href="first-capture.json" download', first)
                    self.assertNotIn('href="second-capture.json"', first)
                    self.assertIn('href="second-capture.json" download', second)
                    self.assertNotIn('href="first-capture.json"', second)
                    self.assertEqual(html.count('href="timeline.json" download'), 1)
                    self.assertIn("2026-03-01T10:00:00Z", first)
                    self.assertIn(">2.00<", first)
                    self.assertIn(f"<dd>{unknown}</dd>", first)
                    self.assertIn(no_alerts, first)
                    self.assertNotIn(">3.00<", first)
                    self.assertNotIn(f"<li>{alert}</li>", first)
                    self.assertIn("2026-03-02T10:00:00Z", second)
                    self.assertIn(">3.00<", second)
                    self.assertIn(f"<li>{alert}</li>", second)
                    self.assertNotIn(">2.00<", second)
                    self.assertNotIn("episode-b", first + second)
            export = json.loads((output / "timeline.json").read_text(encoding="utf-8"))
            self.assertTrue(export["timeline"]["animal"]["synthetic"])
            versions = export["lab_audit"]["versions"]
            self.assertEqual([v["reported_value"] for v in versions], ["2.00", None, "3.00"])
            self.assertIsNone(versions[1]["model_visible_at"])
