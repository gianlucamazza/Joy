"""Build the bilingual, synthetic-only timeline demo as static files."""
import argparse
from html import escape
import json
from pathlib import Path
import shutil

from joy.timeline import SyntheticTimeline

ANIMAL = "synthetic-web"
EPISODES = ("episode-a", "episode-b")
SNAPSHOTS = ("first-capture", "second-capture")
STATES = {True: "true", False: "false", None: "unknown"}
COPY = {
    "en": {
        "title": "Synthetic timeline", "skip": "Skip to timeline",
        "note": "Fictional records for research. Use only the included example.",
        "animal": "Animal", "episodes": "Episodes", "download": "Download full audit (JSON)",
        "observations": "Observations", "labs": "Lab versions", "source": "Source",
        "observed": "Observed (UTC)", "recorded": "Recorded (UTC)",
        "visibility": "First visibility (UTC)", "reported": "Reported state",
        "value": "Reported value", "unit": "Reported unit", "version": "Version",
        "unknown": "Unknown", "true": "Yes", "false": "No",
        "result_not_available": "Result unavailable", "not_collected": "Not collected",
        "activity": "Activity observation", "example": "Example measurement",
        "episode-a": "Episode A", "episode-b": "Episode B",
        "snapshots": "Frozen snapshots", "snapshot_nav": "Choose a capture",
        "snapshot_note": "Both captures show Episode A. The second includes a lab correction and an observation entered after the first capture.",
        "first-capture": "First capture", "second-capture": "Second capture",
        "first-capture-download": "Download first capture (JSON)",
        "second-capture-download": "Download second capture (JSON)",
        "cutoff": "Cutoff (UTC)", "alerts": "Illustrative alerts", "no_alerts": "No alerts in this snapshot",
        "collapse": "Reported collapse",
    },
    "it": {
        "title": "Cronologia sintetica", "skip": "Vai alla cronologia",
        "note": "Dati inventati per la ricerca. Usa solo l’esempio incluso.",
        "animal": "Animale", "episodes": "Episodi", "download": "Scarica l’audit completo (JSON)",
        "observations": "Osservazioni", "labs": "Versioni dei referti", "source": "Fonte",
        "observed": "Osservato (UTC)", "recorded": "Registrato (UTC)",
        "visibility": "Prima visibilità (UTC)", "reported": "Stato riportato",
        "value": "Valore riportato", "unit": "Unità riportata", "version": "Versione",
        "unknown": "Sconosciuto", "true": "Sì", "false": "No",
        "result_not_available": "Risultato non disponibile", "not_collected": "Non raccolto",
        "activity": "Osservazione di attività", "example": "Misurazione di esempio",
        "episode-a": "Episodio A", "episode-b": "Episodio B",
        "snapshots": "Snapshot congelati", "snapshot_nav": "Scegli una cattura",
        "snapshot_note": "Entrambe le catture mostrano l’Episodio A. La seconda include un referto corretto e un’osservazione inserita dopo la prima cattura.",
        "first-capture": "Prima cattura", "second-capture": "Seconda cattura",
        "first-capture-download": "Scarica la prima cattura (JSON)",
        "second-capture-download": "Scarica la seconda cattura (JSON)",
        "cutoff": "Cutoff (UTC)", "alerts": "Avvisi dimostrativi", "no_alerts": "Nessun avviso in questo snapshot",
        "collapse": "Collasso riferito",
    },
}


def build_fixture():
    with SyntheticTimeline() as db:
        db.create_animal(ANIMAL)
        for episode, day, reported in zip(EPISODES, ("01", "02"), (True, None)):
            observed = f"2026-03-{day}T08:00:00Z"
            recorded = f"2026-03-{day}T09:00:00Z"
            db.create_episode(ANIMAL, episode)
            db.add_observation(ANIMAL, episode, "observation", "fixture", "activity",
                               observed, recorded, reported)
            db.add_lab_version(
                ANIMAL, episode, "reading", "initial", "fixture", "example",
                observed_at=observed, source_issued_at=recorded, recorded_at=recorded,
                model_visible_at=recorded if reported is True else None,
                reported_value="2.00" if reported is True else None,
                reported_unit="fixture-unit" if reported is True else None,
                absence_reason=None if reported is True else "result_not_available",
            )
        episode = EPISODES[0]
        first = db.capture_episode_snapshot(ANIMAL, episode, "2026-03-01T10:00:00Z")
        db.add_observation(ANIMAL, episode, "backfill", "fixture", "collapse",
                           "2026-03-01T08:30:00Z", "2026-03-01T09:30:00Z", True)
        correction = "2026-03-02T09:00:00Z"
        db.add_lab_version(
            ANIMAL, episode, "reading", "corrected", "fixture", "example",
            observed_at="2026-03-01T08:00:00Z", source_issued_at=correction,
            recorded_at=correction, model_visible_at=correction,
            reported_value="3.00", reported_unit="fixture-unit", supersedes="initial",
        )
        second = db.capture_episode_snapshot(ANIMAL, episode, "2026-03-02T10:00:00Z")
        snapshots = [
            db.episode_handoff(ANIMAL, episode, snapshot_id=snapshot)
            for snapshot in (first, second)
        ]
        return db.export_animal_bundle(ANIMAL), snapshots


def record(heading, fields, heading_level=4):
    details = "".join(
        f"<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>"
        for label, value in fields
    )
    tag = f"h{heading_level}"
    return f"<li><{tag}>{escape(heading)}</{tag}><dl>{details}</dl></li>"


def lab_versions(rows, labels, heading_level=4):
    return "".join(
        record(labels[row["code"]], (
            (labels["version"], row["version_id"]),
            (labels["observed"], row["observed_at"] or labels["unknown"]),
            (labels["recorded"], row["recorded_at"]),
            (labels["visibility"], row["model_visible_at"] or labels["unknown"]),
            (labels["source"], row["source"]["id"]),
            (labels["value"], row["reported_value"] or labels[row["absence_reason"]]),
            (labels["unit"], row["reported_unit"] or labels["unknown"]),
        ), heading_level)
        for row in rows
    )


def episode_html(episode, labs, labels):
    key = escape(episode["id"])
    observations = "".join(
        record(labels[row["code"]], (
            (labels["observed"], row["observed_at"]),
            (labels["recorded"], row["recorded_at"]),
            (labels["source"], row["source"]["id"]),
            (labels["reported"], labels[STATES[row["reported"]]]),
        ))
        for row in episode["observations"]
    )
    versions = lab_versions((row for row in labs if row["episode_id"] == episode["id"]), labels)
    return f"""<section id="{key}" aria-labelledby="{key}-heading">
  <h2 id="{key}-heading">{labels[episode["id"]]}</h2>
  <div class="records">
    <div><h3>{labels["observations"]}</h3><ul class="cards">{observations}</ul></div>
    <div><h3>{labels["labs"]}</h3><ul class="cards">{versions}</ul></div>
  </div>
</section>"""


def snapshot_html(key, report, labels):
    timeline = report["timeline"]
    cutoff = escape(timeline["as_of"])
    episode = labels[timeline["episode_id"]]
    collapse_state = labels[STATES[report["reported_observations"].get("collapse")]]
    alerts = "".join(f'<li>{labels[row["rule"]]}</li>' for row in report["alerts"])
    alert_status = f'<ul>{alerts}</ul>' if alerts else f'<p>{labels["no_alerts"]}</p>'
    versions = lab_versions(report["timeline_lab_versions"], labels, heading_level=5)
    return f"""<section aria-labelledby="{key}">
  <h3 id="{key}" tabindex="-1">{labels[key]}</h3>
  <dl>
    <div><dt>{labels["episodes"]}</dt><dd>{episode}</dd></div>
    <div><dt>{labels["cutoff"]}</dt><dd><time datetime="{cutoff}">{cutoff}</time></dd></div>
  </dl>
  <div class="records">
    <div>
      <h4>{labels["observations"]}</h4>
      <dl><div><dt>{labels["collapse"]}</dt><dd>{collapse_state}</dd></div></dl>
      <h4>{labels["alerts"]}</h4>
      {alert_status}
    </div>
    <div><h4>{labels["labs"]}</h4><ul class="cards">{versions}</ul></div>
  </div>
  <p><a class="download" href="{key}.json" download>{labels[key + "-download"]}</a></p>
</section>"""


def render(bundle, snapshots, language):
    labels = COPY[language]
    timeline = bundle["timeline"]
    episodes = timeline["episodes"]
    other_language = ('en', 'index.html', 'English') if language == "it" else ('it', 'it.html', 'Italiano')
    code, page, name = other_language
    episode_links = "".join(
        f'<li><a href="#{escape(episode["id"])}">{labels[episode["id"]]}</a></li>'
        for episode in episodes
    )
    sections = "\n".join(
        episode_html(episode, bundle["lab_audit"]["versions"], labels) for episode in episodes
    )
    snapshot_links = "".join(
        f'<li><a href="#{key}">{labels[key]}</a></li>' for key in SNAPSHOTS
    )
    captures = "\n".join(
        snapshot_html(key, report, labels) for key, report in zip(SNAPSHOTS, snapshots)
    )
    return f"""<!doctype html>
<html lang="{language}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy"
        content="default-src 'none'; style-src 'self'; base-uri 'none'; form-action 'none'">
  <title>JOY · {labels["title"]}</title>
  <link rel="stylesheet" href="timeline.css">
  <link rel="alternate" hreflang="{code}" href="{page}">
</head>
<body>
  <a class="skip" href="#timeline">{labels["skip"]}</a>
  <header>
    <div class="topline"><span>JOY</span><a href="{page}" hreflang="{code}" lang="{code}">{name}</a></div>
    <h1>{labels["title"]}</h1>
    <p>{labels["note"]}</p>
  </header>
  <main id="timeline" tabindex="-1">
    <div class="toolbar">
      <p>{labels["animal"]} <strong>{escape(timeline["animal"]["id"])}</strong></p>
      <a class="download" href="timeline.json" download>{labels["download"]}</a>
    </div>
    <nav aria-label="{labels["episodes"]}"><ul>{episode_links}</ul></nav>
    <section aria-labelledby="snapshots">
      <h2 id="snapshots">{labels["snapshots"]}</h2>
      <p>{labels["snapshot_note"]}</p>
      <nav aria-label="{labels["snapshot_nav"]}"><ul>{snapshot_links}</ul></nav>
      {captures}
    </section>
    {sections}
  </main>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=True)
    bundle, snapshots = build_fixture()
    for language, page in (("en", "index.html"), ("it", "it.html")):
        (output / page).write_text(render(bundle, snapshots, language), encoding="utf-8")
    (output / "timeline.json").write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    for key, report in zip(SNAPSHOTS, snapshots):
        (output / f"{key}.json").write_text(
            json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8",
        )
    shutil.copyfile(Path(__file__).with_name("timeline.css"), output / "timeline.css")


if __name__ == "__main__":
    main()
