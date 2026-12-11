# Source registry (review required)

- S01: [Merck Veterinary Manual — When to See a Veterinarian](https://www.merckvetmanual.com/multimedia/table/when-to-see-a-veterinarian). Illustrative emergency reminders; not exhaustive or validated in JOY.
- S02: [AAHA 2023 — Canine hypoadrenocorticism diagnostic testing and monitoring](https://www.aaha.org/resources/2023-aaha-selected-endocrinopathies-of-dogs-and-cats-guidelines/diagnostic-testing-and-monitoring-3/). Background for discussion of adrenal testing.
- S03: [AAHA 2023 — Selected endocrinopathies guidelines](https://www.aaha.org/resources/2023-aaha-selected-endocrinopathies-of-dogs-and-cats-guidelines/). Background on presentation and treatment.
- S04: [AAHA 2021 — Nutrition and weight management guidelines](https://www.aaha.org/resources/2021-aaha-nutrition-and-weight-management-guidelines/). Background for veterinarian-directed nutritional support.

## Mapping to the canine hypoadrenocorticism knowledge package

The IDs above stay unchanged. The versioned package registry is
[`knowledge/canine-hypoadrenocorticism/1.0.0-rc1/data/sources.jsonl`](../knowledge/canine-hypoadrenocorticism/1.0.0-rc1/data/sources.jsonl)
(66 sources, each with bibliographic identifiers, license and `redistributable` flag).

- S02 and S03 (AAHA 2023 guideline pages) map to `SRC-AAHA2023`.
- S01 and S04 have no counterpart in that package. Its MSD Veterinary Manual entry (`SRC-MSDVET2024`) is the professional hypoadrenocorticism chapter, not the S01 emergency table.

In the package, every clinical claim carries a retrievable locator (`primary_source_id`
plus `source_refs`) and its uncertainty (`limitations_uncertainties`). The package
is research data pending veterinary review and is not used by `build_handoff()`.

No source full texts are redistributed. Verify links, version, date, species, author, permitted uses and review status before clinical retrieval. Every clinical claim needs a retrievable locator and uncertainty.

See [Addison evidence design](ADDISON-EVIDENCE.md) for additional candidate
sources and their intended scope. See [evidence intake](EVIDENCE-INTAKE.md) for
the untrusted envelope; it is not the clinical corpus.
