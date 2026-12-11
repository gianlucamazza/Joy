# Bilingual synthetic timeline demo

Generate the demo from the built-in SQLite fixture, then serve the generated
directory locally.

```sh
PYTHONPATH=src python examples/timeline_web/build.py dist/timeline-web
python -m http.server 3000 --bind 127.0.0.1 --directory dist/timeline-web
```

Open `http://127.0.0.1:3000/` for English or `/it.html` for Italian.
Both pages offer episode navigation and download the same versioned JOY
animal export. The lab list is the synthetic export audit and identifies
unknown visibility. It does not feed the handoff or represent a frozen view.

The build uses an in-memory store and creates four static files. It accepts
only an output directory. The pages contain no scripts, upload fields, remote
assets or data-entry endpoints. Use only the supplied fictional example.
