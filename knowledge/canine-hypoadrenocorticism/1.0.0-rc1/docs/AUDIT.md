# Dataset audit and JOY integration plan

Audit generated on 2026-12-11 during curation and re-run on the repository layout for PR 1. This package is research data only: it is not wired into `build_handoff()` and has no veterinary sign-off.

## Part A: Audit

### A1. Schema validation (JSON Schema Draft 2020-12, `jsonschema` 4.26.0)

File names below are the curation-time names. In this repository, `clinical_evidence.jsonl` is split into `data/evidence_facts.jsonl` (91) and `inferences/evidence_inferences.jsonl` (8), and `safety_evidence.jsonl` lives in `safety-proposals/`. The repository copy was re-validated after the split (see A8).

| File | Records | Schema errors |
|---|---|---|
| `sources.jsonl` | 66 | 0 |
| `clinical_evidence.jsonl` | 99 | 0 |
| `safety_evidence.jsonl` | 14 | 0 |
| `case_index.jsonl` | 13 | 0 |
| `clinical_features.json` | — | 0 |
| `differential_diagnosis.json` | — | 0 |
| `diagnostic_tests.json` | — | 0 |
| `manifest.json` | — | 0 (regenerated for the repository layout and re-validated) |

Total validator errors: **0**. Duplicate IDs: **0**.

### A2. Referential integrity

- Source references checked: **487**. Dangling references: **0**.
- Every `primary_source_id` also appears in its record's `source_refs`.
- Sources registered but not cited by any record: `SRC-CORNELL-RINEY`, `SRC-PRIOR-REPO`. These are kept for provenance: the prior guide and the Cornell owner page.

### A3. Live identifier verification (2026-12-11)

| Check | Result |
|---|---|
| PMIDs re-fetched via esummary, title exact match | 60/60 |
| DOIs resolved at doi.org (HTTP status) | 301: 1, 302: 50 |
| URLs fetched (HTTP status) | 200: 8, 203: 60 |

PubMed answers scripted HEAD requests with HTTP 203 (non-authoritative), but the record exists: the PMIDs were matched separately through E-utilities. One DOI containing brackets was re-checked with URL globbing disabled and resolved (302).

### A4. Coverage matrix (clinical_evidence.jsonl, 99 records)

| Category | Facts | Inferences | Owner-facing allowed | GL | L2 | L3 | L4 | L5 | REG | SURV | INF |
|---|---|---|---|---|---|---|---|---|---|---|---|
| etiology_pathophysiology | 5 | 1 | 5 | 0 | 0 | 1 | 1 | 3 | 0 | 0 | 1 |
| epidemiology_genetics | 9 | 2 | 9 | 0 | 0 | 6 | 3 | 0 | 0 | 0 | 2 |
| clinical_manifestations | 11 | 0 | 11 | 0 | 1 | 5 | 4 | 1 | 0 | 0 | 0 |
| hematology_biochemistry | 9 | 0 | 9 | 1 | 0 | 5 | 2 | 1 | 0 | 0 | 0 |
| differential_diagnosis | 8 | 1 | 8 | 1 | 0 | 3 | 4 | 0 | 0 | 0 | 1 |
| diagnostic_tests | 15 | 1 | 10 | 2 | 2 | 10 | 0 | 1 | 0 | 0 | 1 |
| crisis_emergencies | 5 | 0 | 3 | 0 | 0 | 0 | 2 | 2 | 1 | 0 | 0 |
| therapy_monitoring | 10 | 1 | 1 | 2 | 3 | 1 | 0 | 1 | 2 | 1 | 1 |
| prognosis_qol | 4 | 1 | 4 | 0 | 0 | 3 | 1 | 0 | 0 | 0 | 1 |
| diagnostic_delays_errors | 9 | 0 | 8 | 0 | 3 | 1 | 4 | 1 | 0 | 0 | 0 |
| documented_cases | 3 | 0 | 3 | 0 | 0 | 0 | 3 | 0 | 0 | 0 | 0 |
| owner_experiences | 3 | 1 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 1 |

All 12 required categories are covered. The thinnest categories are crisis_emergencies (5), prognosis_qol (5), owner_experiences (4) and documented_cases (3 records plus 13 `case_index.jsonl` entries).

### A5. Source mix and redistributability

- Source evidence types: case_report 13, retrospective_cohort 12, case_control 8, case_series 7, prospective_study 6, genetic_study 4, narrative_review 4, diagnostic_model_study 3, regulatory_label 2, clinical_trial 1, veterinarian_survey 1, owner_survey 1, guideline 1, reference_text 1, owner_education_material 1, prior_internal_synthesis 1.
- `redistributable: true`: **1** (the prior own-work guide). `redistributable: false`: **65**. Every journal article falls in the second group because licenses were not verified during curation. AAHA is CC BY-NC-ND per Crossref.
- No third-party text, figure or table is reproduced. Record text is original (Apache-2.0).

### A6. Privacy and text-quality scans

- Unfinished-text markers in deliverables: **0**. Mentions of JOY's `examples/` fixture path are allowed.
- Identifier-pattern candidates: 2, both reviewed manually as false positives. They are a Na:K value next to a year range in a claim, and the EU register number inside the public Zycortal SPC URL.
- The founding case is absent from every file, and `used_for_validation` is `false` on every case-index entry.

### A7. Honest limitations of this audit

- The validators check structure and provenance, **not clinical correctness**. No veterinarian has reviewed any record.
- Extraction is at abstract level. Three abstract-internal inconsistencies are flagged in `RESEARCH_GAPS.md`.

### A8. Repository-layout checks (PR 1)

- `tests/test_knowledge.py` (standard-library `unittest`) verifies on every CI run: SHA-256 and byte size of every file listed in `manifest.json`, ID uniqueness across all files, source referential integrity (`primary_source_id`, `source_refs`, `source_id` and catalogue `source_refs`), layer separation (`data/` holds only `documented_fact`, `inferences/` only `inference`), `owner_facing_allowed` gating, `pending_veterinary_review` on every safety proposal, and `used_for_validation == false` on every case-index entry.
- Full JSON Schema validation of every JSON/JSONL file in this version directory against `schema.json` was run with `jsonschema` (development-only; not a runtime dependency): 0 errors.

## Part B: Integration into `gianlucamazza/Joy`

### B1. Layout (four strictly separated layers)

```
knowledge/canine-hypoadrenocorticism/1.0.0-rc1/
  schema.json                      # this package's schema (ADR-004)
  manifest.json                    # hashes, counts, provenance
  data/                            # (a) curated facts only
    sources.jsonl
    evidence_facts.jsonl           # statement_type == documented_fact
    clinical_features.json
    differential_diagnosis.json
    diagnostic_tests.json
    case_index.jsonl
  inferences/                      # (b) analytical inferences
    evidence_inferences.jsonl      # statement_type == inference (never owner-facing)
  safety-proposals/                # (c) NOT active policy
    safety_evidence.jsonl          # pending_veterinary_review
  docs/  README.md DATA_CARD.md RESEARCH_GAPS.md AUDIT.md
src/joy/knowledge.py               # stdlib loader + integrity checks (no new runtime deps)
tests/test_knowledge.py            # stdlib unittest: hashes, ids, refs, layers, owner-facing gating
```

A future `src/joy/policy/` would hold only veterinarian-approved rules (layer c, PR 3). It is not created in PR 1.

### B2. Layer contracts

| Layer | Contract | Enforcement |
|---|---|---|
| (a) Data | Immutable per version. Corrections are new records with `supersedes`, as ADR-002 requires. Each claim has a `primary_source_id` | `tests/test_knowledge.py`, plus optional development-only `jsonschema` validation, so the runtime stays stdlib-only |
| (b) Inferences | Must cite ≥ 1 data record or source. `owner_facing_allowed = false`. Excluded from owner-facing output | Schema `allOf` rule, the loader's `owner_facing_only` filter and tests |
| (c) Safety | Only records with veterinary sign-off can be promoted into JOY's deterministic policy. Promotion bumps `POLICY_VERSION`. Rules are deterministic and model-independent | Review checklist in the PR template, with sign-off recorded privately as `docs/PUBLICATION.md` requires |
| (d) Model reasoning | A model receives only record IDs and claim text through retrieval. Its output must cite existing record IDs. It cannot add facts, suppress alerts, rank diagnoses for owners, or emit dose or route text | To be specified in PR 2: an output validator rejecting unknown IDs, inference records in owner mode and dose patterns, falling back to the deterministic handoff (ADR-001) |

### B3. Mapping safety proposals onto `core.py` (proposal only, after veterinary review)

- Covered by existing keys: SAF-001 → `collapse`, `unable_to_stand`, `severe_lethargy`. SAF-003 → `seizure`, `staggering`. SAF-014 → the existing behaviour where any alert means "Seek immediate veterinary assessment".
- New observation keys to propose: `slow_heart_rate_or_fainting` (SAF-002), `blood_in_vomit_or_stool` (SAF-004), and `known_addisonian_with_illness_or_missed_treatment` (SAF-008, contact-the-veterinarian behaviour, no dose text).
- New lab-context flags (clinician handoff only): the Na:K computation is shown as a ratio with no diagnostic label (SAF-005, SAF-006). Prior-glucocorticoid exposure is captured as an observation field (SAF-009).
- Refusal policy: SAF-007 (never advise stopping or adjusting steroids or DOCP) is consistent with the current `docs/SAFETY.md`.
- Clinician-only references (SAF-010, SAF-011) are never rendered in owner mode.

### B4. Source registry alignment

`docs/SOURCES.md` keeps its S01–S04 IDs. S02/S03 (AAHA 2023 pages) map to `SRC-AAHA2023`, and `docs/SOURCES.md` points to `data/sources.jsonl`, so that "every clinical claim needs a retrievable locator and uncertainty" is met by `primary_source_id` plus `limitations_uncertainties`.

### B5. PR sequence

1. **PR 1, data and schema (this change):** `knowledge/...` (layers a, b and the inactive layer c proposals), `src/joy/knowledge.py` and `tests/test_knowledge.py`. No behaviour change to `build_handoff()`; no new runtime dependency.
2. **PR 2, model contract docs:** an ADR "Knowledge retrieval and citation contract" covering the layer (d) rules and the output-validator spec. `docs/adr/0005-bound-untrusted-json.md` already uses the number ADR-005, so this ADR should take the next free number.
3. **PR 3, safety policy:** only after licensed veterinary review of `safety-proposals/safety_evidence.jsonl`. It adds the approved keys and bumps `POLICY_VERSION`, with adversarial tests.

### B6. Release gates

- Licensed veterinarian review of the 14 safety proposals and the clinician-only records, with outcomes recorded privately.
- Full-text check of the three flagged abstract inconsistencies.
- Europe PMC license verification before any abstract or full-text excerpt is considered. Currently none is included.
- A final privacy pass of staged files and history, following JOY's `docs/PUBLICATION.md` checklist.
