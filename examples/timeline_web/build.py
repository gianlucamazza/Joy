"""Build the bilingual, synthetic-only timeline demo as static files."""
import argparse
from html import escape
import json
from pathlib import Path
import shutil

from joy.timeline import SyntheticTimeline

ANIMAL = "synthetic-web"
EPISODES = ("episode-a", "episode-b")
COPY = {
    "en": {
        "title": "Synthetic timeline", "skip": "Skip to timeline",
        "note": "Fictional records for research. Use only the included example.",
        "animal": "Animal", "episodes": "Episodes", "download": "Download synthetic JSON",
        "observations": "Observations", "labs": "Lab versions", "source": "Source",
        "observed": "Observed (UTC)", "recorded": "Recorded (UTC)",
        "visibility": "First visibility (UTC)", "reported": "Reported state",
        "value": "Reported value", "unit": "Reported unit", "version": "Version",
        "unknown": "Unknown", "true": "Yes", "false": "No",
        "result_not_available": "Result unavailable", "not_collected": "Not collected",
        "activity": "Activity observation", "example": "Example measurement",
        "episode-a": "Episode A", "episode-b": "Episode B",
    },
    "it": {
        "title": "Cronologia sintetica", "skip": "Vai alla cronologia",
        "note": "Dati inventati per la ricerca. Usa solo l’esempio incluso.",
        "animal": "Animale", "episodes": "Episodi", "download": "Scarica il JSON sintetico",
        "observations": "Osservazioni", "labs": "Versioni dei referti", "source": "Fonte",
        "observed": "Osservato (UTC)", "recorded": "Registrato (UTC)",
        "visibility": "Prima visibilità (UTC)", "reported": "Stato riportato",
        "value": "Valore riportato", "unit": "Unità riportata", "version": "Versione",
        "unknown": "Sconosciuto", "true": "Sì", "false": "No",
        "result_not_available": "Risultato non disponibile", "not_collected": "Non raccolto",
        "activity": "Osservazione di attività", "example": "Misurazione di esempio",
        "episode-a": "Episodio A", "episode-b": "Episodio B",
    },
}


def fixture_export():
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
        return db.export_animal_bundle(ANIMAL)


def record(heading, fields):
    details = "".join(
        f"<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>"
        for label, value in fields
    )
    return f"<li><h4>{escape(heading)}</h4><dl>{details}</dl></li>"


def episode_html(episode, labs, labels):
    key = escape(episode["id"])
    observations = "".join(
        record(labels[row["code"]], (
            (labels["observed"], row["observed_at"]),
            (labels["recorded"], row["recorded_at"]),
            (labels["source"], row["source"]["id"]),
            (labels["reported"], labels[{True: "true", False: "false", None: "unknown"}[row["reported"]]]),
        ))
        for row in episode["observations"]
    )
    versions = "".join(
        record(labels[row["code"]], (
            (labels["version"], row["version_id"]),
            (labels["observed"], row["observed_at"] or labels["unknown"]),
            (labels["recorded"], row["recorded_at"]),
            (labels["visibility"], row["model_visible_at"] or labels["unknown"]),
            (labels["source"], row["source"]["id"]),
            (labels["value"], row["reported_value"] or labels[row["absence_reason"]]),
            (labels["unit"], row["reported_unit"] or labels["unknown"]),
        ))
        for row in labs if row["episode_id"] == episode["id"]
    )
    return f"""<section id="{key}" aria-labelledby="{key}-heading">
  <h2 id="{key}-heading">{labels[episode["id"]]}</h2>
  <div class="records">
    <div><h3>{labels["observations"]}</h3><ul class="cards">{observations}</ul></div>
    <div><h3>{labels["labs"]}</h3><ul class="cards">{versions}</ul></div>
  </div>
</section>"""


def render(bundle, language):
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
    bundle = fixture_export()
    for language, page in (("en", "index.html"), ("it", "it.html")):
        (output / page).write_text(render(bundle, language), encoding="utf-8")
    (output / "timeline.json").write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
    shutil.copyfile(Path(__file__).with_name("timeline.css"), output / "timeline.css")


if __name__ == "__main__":
    main()
