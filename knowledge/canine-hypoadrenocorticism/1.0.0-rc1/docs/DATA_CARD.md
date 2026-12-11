# Data card: JOY canine hypoadrenocorticism KB 1.0.0-rc1

## Summary

| Item | Value |
|---|---|
| Species | *Canis lupus familiaris* only |
| Verification date | 2026-12-11 |
| Sources | 66: 60 PubMed-indexed articles, AAHA 2023 guideline, MSD Veterinary Manual chapter, Zycortal SPC, EMA EPAR page, Cornell health topic (not cited) and the prior JOY-team guide (not cited) |
| Clinical evidence records | 99: 91 `documented_fact` (`data/evidence_facts.jsonl`) and 8 `inference` (`inferences/evidence_inferences.jsonl`) |
| Safety proposals | 14, all `pending_veterinary_review` (`safety-proposals/`, inactive) |
| Published case summaries | 13 (12 summarised from the abstract, 1 from the title only) |
| Veterinary sign-off | **None yet** |

## Prior material actually accessed

- `gianlucamazza/morbo-di-addison-cani` (CC-BY-4.0, commit `7829f0f`): the Italian owner guide and `docs/fonti.md`, read through `gh api`.
- Saved copies of two sources listed in that guide: the Bologna 2019 therapy-update PDF and the Lathan & Thompson 2018 PMC page. They were used as a topic checklist only and are not included here.
- **Not accessed or included:** private owner chat logs, original veterinary reports, laboratory printouts, images, or any record of JOY's founding animal. No prior conversation transcript was ingested.

## Quality controls

- Bibliographic metadata comes from live PubMed, Crossref and publisher responses on 2026-12-11. All 60 PMIDs re-matched their titles, all 51 DOIs resolved at doi.org, and all 68 URLs returned HTTP 2xx (the verification report is not included in this package).
- Claims are drawn from abstracts and guideline or label pages. **Full texts were not reviewed**, so some nuances such as subgroup definitions and assay methods may be missing.
- Three internal inconsistencies in source abstracts are flagged, not corrected (see `RESEARCH_GAPS.md` §1).

## Coverage by category (`data/evidence_facts.jsonl` + `inferences/evidence_inferences.jsonl`)

| Category | Records |
|---|---|
| etiology_pathophysiology | 6 |
| epidemiology_genetics | 11 |
| clinical_manifestations | 11 |
| hematology_biochemistry | 9 |
| differential_diagnosis | 9 |
| diagnostic_tests | 16 |
| crisis_emergencies | 5 |
| therapy_monitoring | 11 |
| prognosis_qol | 5 |
| diagnostic_delays_errors | 9 |
| documented_cases | 3, plus 13 entries in `data/case_index.jsonl` |
| owner_experiences | 4 (peer-reviewed owner surveys only; strictly separated) |

## Known biases

- **Referral and teaching-hospital bias.** Most cohorts are from referral or academic centres. That inflates severity and EEH proportions and limits primary-care relevance. Schofield 2021 is the only primary-care cohort.
- **Breed-study bias.** The genetic evidence is concentrated in Standard Poodles, Portuguese Water Dogs, NSDTRs and Soft-coated Wheaten Terriers.
- **Era bias.** The 1979–1997 series predate modern DOCP-era practice. Their survival and dose figures are kept with explicit era labels.
- **Spectrum bias in diagnostic accuracy.** Case-control studies such as Lennon, Bovens, Adler and Seth overestimate real-world accuracy, and several have 10–14 cases.
- **Language and publication bias.** The searches were in English, apart from one German article with an English abstract. Case reports favour unusual presentations.
- **Geography.** The sources are mostly from the US, UK, Switzerland, Italy, Germany and Sweden.
- **Survey bias.** The owner and veterinarian surveys use self-selected respondents.

## Privacy guarantees

- There is no personal data. Case summaries generalise signalment (no names, institutions, exact dates or owners).
- Automated scans run during curation checked for emails, phone numbers, 15-digit microchip-like numbers and IPv4 addresses. Two candidate hits were reviewed manually as false positives: a Na:K value next to a year range, and an EU register number inside a public URL.

## Licensing and redistributability matrix

| Material | License | Redistributable in public JOY repo |
|---|---|---|
| Record text and schema (original) | Apache-2.0 | Yes |
| Bibliographic metadata (titles, authors, IDs) | Facts / metadata | Yes, as citation |
| Journal article full texts and abstracts (60) | Publisher terms, not verified during curation | **No.** Paraphrase and metadata only |
| AAHA 2023 guideline | CC BY-NC-ND 4.0 (Crossref) | **No** adaptation. Cite and paraphrase facts only |
| MSD Veterinary Manual | Publisher copyright | **No** |
| Zycortal SPC / EMA EPAR | EU reuse terms not verified | **No** (link only) |
| Prior JOY-team guide | CC-BY-4.0 | Yes (own work; not cited as evidence) |

Where a license was uncertain, the source is marked `redistributable: false`.

## JOY founding case: explicit non-validation notice

JOY was inspired by an owner-reported case in which an AI assistant raised Addison's disease before a veterinary diagnosis. That case is **excluded** from `data/case_index.jsonl` and from all evidence. It is **not** evidence of diagnostic accuracy, causation or generalisability, and it must never be used as a held-out or independent validation sample. This matches JOY `docs/VALIDATION.md` and `docs/CASE-001.md`.

## Intended and out-of-scope use

- **Intended:** curated retrieval for veterinarian-facing discussion topics, citation grounding, and test fixtures for JOY's evidence and safety layers after review.
- **Out of scope:** owner-facing diagnosis, triage clearance ("safe to wait"), medication or dose advice, and use for other species.
