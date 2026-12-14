# JOY knowledge package: canine hypoadrenocorticism (Addison's disease)

**Version:** 1.0.0-rc1 · **Verification date:** 2026-12-11 · **Species:** *Canis lupus familiaris* · **Status:** release candidate under review. It is part of the JOY repository as research data only, is **not used by `build_handoff()`**, and no record has been signed off by a licensed veterinarian.

This directory is a schema-validated, English-language evidence package for [gianlucamazza/Joy](https://github.com/gianlucamazza/Joy). It is research material for clinical *reasoning support* and veterinarian handoff. It is not a diagnostic device, a triage protocol or a source of treatment or dosing advice for owners.

## Layout (paths relative to this version directory)

| Path | Layer | Content |
|---|---|---|
| `schema.json` | — | JSON Schema (Draft 2020-12) with `$defs` for `source`, `clinical_evidence`, `safety_evidence`, `case_index`, `clinical_features`, `differential_diagnosis`, `diagnostic_tests`, `manifest` |
| `manifest.json` | — | Version, provenance, file inventory with SHA-256, byte sizes and record counts, redistributability breakdown |
| `data/sources.jsonl` | (a) data | Registry of every source, with bibliographic metadata re-fetched live from PubMed / Crossref / the publisher page |
| `data/evidence_facts.jsonl` | (a) data | Atomic claims (one statement per record) with `statement_type: documented_fact` |
| `data/clinical_features.json` | (a) data | Disease forms, manifestations and laboratory patterns with cohort-specific frequencies |
| `data/differential_diagnosis.json` | (a) data | Mimics, overlapping findings, discriminators and discriminating tests |
| `data/diagnostic_tests.json` | (a) data | Tests, thresholds, reported sensitivity/specificity, confounders and limitations |
| `data/case_index.jsonl` | (a) data | De-identified original summaries of published case reports (never used for validation) |
| `inferences/evidence_inferences.jsonl` | (b) inferences | Curator syntheses with `statement_type: inference`; never owner-facing |
| `safety-proposals/safety_evidence.jsonl` | (c) proposals | Proposed red-flag and hazard rules, all `pending_veterinary_review`; **not active policy** |
| `docs/DATA_CARD.md` | — | Quality, coverage, bias, privacy and licensing |
| `docs/RESEARCH_GAPS.md` | — | Contradictions, outdated figures, gaps and next steps |
| `docs/AUDIT.md` | — | Audit results and the integration plan for JOY |

`data/evidence_facts.jsonl` and `inferences/evidence_inferences.jsonl` are a mechanical split, by `statement_type`, of the single `clinical_evidence` record set produced during curation (91 + 8 = 99 records). Record IDs and contents are unchanged.

## Methodology

1. **Prior material.** We read the earlier Italian owner guide `gianlucamazza/morbo-di-addison-cani` (through the GitHub API) and saved copies of two of its sources (the Bologna 2019 therapy update and the Lathan & Thompson 2018 PMC page). We used them only as a checklist of topics and sources. No claim cites the prior guide.
2. **Literature retrieval.** We ran targeted PubMed E-utilities searches (`esearch`, `esummary`, `efetch`) for epidemiology, genetics, atypical/EEH disease, screening tests, the ACTH stimulation test, endogenous ACTH and ratios, DOCP dosing, pseudo-hypoadrenocorticism, AKI mimicry, prognosis, owner quality of life, machine-learning screening and case reports. We kept 60 PubMed records. For each one we fetched the title, the authors, the journal, the date, the DOI, the PMCID, the publication type and the abstract on 2026-12-11. Abstracts were used for extraction only and are **not** included in this repository.
3. **Guidelines and labels.** We fetched the AAHA 2023 Selected Endocrinopathies guideline pages and verified the DOI `10.5326/JAAHA-MS-7368` through Crossref. We also fetched the MSD Veterinary Manual professional chapter (July 2024), the EU Zycortal SPC PDF and the EMA EPAR page.
4. **Extraction.** Every claim is an original paraphrase. Numbers were copied exactly from the fetched abstract or page. Where an abstract is internally inconsistent, the record says so instead of correcting it silently (see `RESEARCH_GAPS.md`).
5. **Fact vs inference.** `documented_fact` means the statement is directly supported by the cited primary text. `inference` means a curator synthesis across verified records. The schema forces inference records to `evidence_level: INF` and `owner_facing_allowed: false`.
6. **Validation.** Every record was validated against `schema.json`; IDs are unique and every source reference resolves. Every PMID, DOI and URL was re-checked live on 2026-12-11. In the repository, `tests/test_knowledge.py` (standard-library `unittest`) re-checks hashes, IDs, references and layer separation on every CI run.

### Evidence levels

`GL` consensus guideline · `L1` systematic review (none included) · `L2` prospective study or trial · `L3` retrospective cohort, case-control or diagnostic-model study · `L4` case series or case report · `L5` narrative review or reference text · `REG` regulatory label · `SURV` owner or veterinarian survey · `INF` curator inference.

## Separation of layers

| Layer | Where | Rule |
|---|---|---|
| (a) Curated data | `data/` | Immutable per version. Corrections are appended with `supersedes` in later versions (ADR-002) |
| (b) Analytical inferences | `inferences/` | Never shown to owners. Each one must cite verified records or sources |
| (c) Safety proposals | `safety-proposals/` | Proposals only, until a veterinarian approves them. Only approved rules may enter JOY's deterministic policy (`src/joy/core.py`), in a separate change that bumps `POLICY_VERSION` |
| (d) Model reasoning | Not in this package | A future model may retrieve record IDs. It cannot create facts, change urgency or give doses (JOY ADR-001) |

An `owner_facing_allowed` flag marks audience suitability, not clinical or
redistribution approval. `research_evidence(owner_audience_only=True)` is an
explicitly unapproved research preview. Do not pass the research reader to
models or owner-facing workflows.

`evidence()` returns no records by default. A future trusted application can
supply an independently approved manifest SHA-256 and a current allowlist of
record IDs for that exact revision. An owner-eligible record must also carry
veterinary review metadata. An altered fact or source breaks the authorized
revision even when the new manifest is internally consistent. Revoked IDs are
omitted on the next lookup with current approval; do not cache results across
approval changes. This package supplies no authorization and is not wired into
the handoff. Approval issuance, identity and rights review are out of scope.

The default location is for source checkouts, not installed wheels. No corpus
is bundled into a wheel by this change.

## How to validate

From the repository root:

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -p test_knowledge.py -v   # stdlib only
PYTHONPATH=src python3 -c "from joy.knowledge import load_package; print(load_package().verify())"
```

Optional full JSON Schema validation (development only; `jsonschema` is not a runtime dependency):

```sh
python3 -m venv .venv && .venv/bin/pip install jsonschema
.venv/bin/python - <<'PY'
import json, jsonschema
from pathlib import Path
root = Path("knowledge/canine-hypoadrenocorticism/1.0.0-rc1")
schema = json.loads((root / "schema.json").read_text(encoding="utf-8"))
manifest = json.loads((root / "manifest.json").read_text())
for entry in manifest["file_inventory"]:
    ref = entry.get("schema_ref")
    if not ref:
        continue
    sub = {"$ref": ref, "$defs": schema["$defs"]}
    path = root / entry["path"]
    docs = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.suffix == ".jsonl" else [json.loads(path.read_text(encoding="utf-8"))]
    for doc in docs:
        jsonschema.validate(doc, sub, cls=jsonschema.Draft202012Validator)
jsonschema.validate(manifest, {"$ref": "#/$defs/manifest", "$defs": schema["$defs"]}, cls=jsonschema.Draft202012Validator)
print("ok")
PY
```

The curation builders and the captured PubMed responses used to produce the records are not part of this package; the records themselves are the reviewable unit.

## Licensing and privacy policy

- Record text and the schema are original work offered under **Apache-2.0**, matching JOY's license.
- Third-party sources keep their own terms. No full text, abstract text, figures or tables are redistributed. Every journal article is marked `redistributable: false` unless its license was verified. AAHA is CC BY-NC-ND 4.0 per Crossref, so it is cited and paraphrased, never adapted.
- The package contains no owner data, medical reports, private conversations, names, contact details or microchip numbers. **JOY's founding case is excluded** from every record and must never be used as validation evidence.
