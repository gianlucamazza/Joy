# JOY — Open Veterinary Intelligence

**Evidence before inference. Veterinary care before automation.**

JOY is an open-source, model-agnostic research project for organizing longitudinal veterinary evidence and improving communication between owners and veterinarians. It was inspired by a real conversation in which an AI assistant raised canine Addison's disease among several hypotheses before the owner reported a veterinary diagnosis. This is not a validated clinical result.

**Pre-alpha — research only.** Not a veterinarian, validated triage system, diagnostic device or emergency service. Never rely on this software to determine whether an animal can safely wait for care. If an animal is seriously ill, contact a veterinarian immediately. Do not change treatments based on this software.

## Implemented

- Python 3.11+ standard-library-only command-line handoff.
- Structured dog observations; preservation of missing information, source, units and reference intervals.
- Illustrative conservative safety reminders, independent of any model.
- Local synthetic timeline with episode handoff, reviewed lab extracts, animal export and scoped deletion.
- Synthetic example and automated tests. Local UTF-8 JSON input is limited to 1 MiB; ambiguous or non-finite input is rejected without echoing it.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -e .
joy examples/synthetic_urgent.json
PYTHONPATH=src python -m unittest discover -s tests -v
```

Without installation: `PYTHONPATH=src python -m joy examples/synthetic_urgent.json`.

No network access or telemetry in the CLI. No LLM, OCR, diagnosis ranking, real-case store or web application yet. Use synthetic data only. Do not post clinical records in public issues.

## Release scope

The GitHub pre-release contains the local research CLI and synthetic fixtures.
Use the [timeline guide](docs/SYNTHETIC-TIMELINE.md) for historical handoff,
export and deletion. The [roadmap](docs/ROADMAP.md) tracks corpus review,
assisted workflows and independent validation.

## Research and governance

- [Requirements](docs/PRD.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Safety](docs/SAFETY.md)
- [Validation](docs/VALIDATION.md)
- [Public origin and educational scenario](docs/CASE-001.md)
- [Sources](docs/SOURCES.md) and [Addison evidence design](docs/ADDISON-EVIDENCE.md)
- [Offline evidence intake](docs/EVIDENCE-INTAKE.md): validates the synthetic envelope only; no approved corpus or clinical retrieval.
- [Synthetic longitudinal store](docs/SYNTHETIC-TIMELINE.md): local fixture-only episodes, provenance and timeline.
- [Roadmap](docs/ROADMAP.md)
- [Publication and privacy](docs/PUBLICATION.md)

Contributions from veterinarians, researchers and engineers are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Public source availability does not imply clinical approval. The full founding case and records remain restricted pending consent, rights clearance and privacy and clinical review.

## License

Apache-2.0 for software and original documentation. No rights to third-party clinical records or literature are granted.
