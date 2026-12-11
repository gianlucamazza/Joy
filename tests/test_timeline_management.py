import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from joy.__main__ import main
from joy.timeline import SyntheticTimeline


class TimelineManagementTest(unittest.TestCase):
    def invoke(self, action, path, *flags):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            status = main(["timeline", action, "--db", str(path), "--animal", "synthetic-a", *flags])
        return status, out.getvalue()

    def test_export_and_confirmed_delete(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.sqlite"
            with SyntheticTimeline(path) as db:
                for animal in ("synthetic-a", "synthetic-b"):
                    db.create_animal(animal)
                    db.create_episode(animal, "episode")
            self.assertEqual(self.invoke("delete", path), (2, ""))
            status, out = self.invoke("export", path)
            self.assertEqual(status, 0)
            report = json.loads(out)
            self.assertEqual(report["schema_version"], "joy.synthetic_animal_export/1")
            self.assertEqual(report["timeline"]["episodes"][0]["id"], "episode")
            self.assertEqual(report["lab_audit"]["versions"], [])
            self.assertEqual(self.invoke("delete", path, "--confirm")[0], 0)
            self.assertEqual(self.invoke("export", path), (2, ""))
            with SyntheticTimeline(path) as db:
                self.assertEqual(db.export_animal("synthetic-b")["episodes"][0]["id"], "episode")
            missing = path.with_name("missing.sqlite")
            self.assertEqual(self.invoke("delete", missing, "--confirm"), (2, ""))
            self.assertFalse(missing.exists())
