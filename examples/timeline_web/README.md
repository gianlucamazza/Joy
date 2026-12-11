# Bilingual synthetic timeline demo

Generate the demo from the built-in SQLite fixture, then serve the generated
directory locally.

```sh
PYTHONPATH=src python examples/timeline_web/build.py dist/timeline-web
python -m http.server 3000 --bind 127.0.0.1 --directory dist/timeline-web
```

Open `http://127.0.0.1:3000/` for English or `/it.html` for Italian.
Both pages have links to two frozen captures of Episode A. The first shows
the original lab version and an unknown observation state. The second shows
the next-day correction and an observation appended after capture even though
its recording time precedes the first cutoff. The demo reads both captures
through JOY's snapshot API after making those writes.

The episode sections and JSON download show the synthetic export audit,
including any lab versions with unknown visibility. The frozen section shows
only the handoff projection for its capture, with its own cutoff and alerts.

Use a capture's own download link to save that handoff as JSON. Both
languages link to the same files, `first-capture.json` and
`second-capture.json`. These contain the JOY snapshot ID, scope, UTC cutoff,
observation and lab watermarks, and handoff output. The IDs are created in the
in-memory fixture database for each build. Use the UTC cutoff and capture label
to compare different builds.

To check keyboard and screen-reader navigation in each language, follow the
skip link, open either capture link, then read the focused heading, cutoff,
observation state, alerts and lab version. The first capture shows 2.00 and
the second shows 3.00, both in the fictional unit.

The build uses an in-memory store and creates six static files. It accepts
only an output directory. The pages contain no scripts, upload fields, remote
assets or data-entry endpoints. Use only the supplied fictional example.
