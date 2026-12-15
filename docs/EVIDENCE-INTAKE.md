# Evidence intake (research only)

Validate the synthetic example offline:

```sh
PYTHONPATH=src python -m joy.intake examples/synthetic_intake.json
```

This command validates structure and emits counts only. It does not import into a
database, fetch links, evaluate text, grant citation permissions or make anything
available for retrieval. The Grok export has not been supplied; there is no
mapping from an unverified vendor format. Until acquisition, test only with
synthetic fixtures. Do not send live exports or records to CI or public GitHub.

## joy.intake/1 envelope

All keys listed are required; unknown keys, duplicate object keys and
out-of-scope species fail closed. JSON input is limited to 1 MiB. IDs are
batch-local ASCII slugs (1–64 chars, lowercase alphanumeric, hyphens and
underscores, alphanumeric first character).

- Batch: `schema_version` (`joy.intake/1`), `batch_id`, `origin` (`synthetic`
  or `grok_export`), `sources` (1–250) and `claims` (1–500).
- Source: `id`, `citation` (1–500 chars), `locator` (1–300), `rights`
  (`unknown`, `link_only` or `claimed_open_license`). Rights are imported
  assertions, not a license grant or a verified observation.
- Claim: `id`, `statement` (1–2,000 chars), `species` (`dog`), `kind`
  (`terminology`, `presentation`, `diagnostics`, `management` or `method`),
  `evidence` (1–20 pairs of `source_id` and `locator` within the cited source).
  Source IDs, claim IDs and same-claim evidence pairs are unique within their
  respective scopes. Each source reference must resolve within its batch.
- No approval fields are accepted. The only possible successful state is
  `quarantined`, with `eligible_for_retrieval: false`.

## Promotion is deliberately not implemented

An eventual private adapter should inventory the actual export's format,
origin and terms, and record a raw digest without retaining a public copy. A
separate reviewed corpus must require claim revision, normalized concept
and species scope, source version/hash and precise locator, evidence design
and limitations, a distinct rights clearance and a veterinary sign-off on
the exact version. It must support supersession/retraction and versioned
corpus snapshots without enabling raw export publication. Reference
[PROV-O](https://www.w3.org/TR/prov-o/) for semantics, not an RDF dependency.
Future laboratory mappings may use [UCUM](https://ucum.org/license) and
[LOINC](https://loinc.org/kb/license) only after verifying specimen, method,
timing, original value/unit and applicable licenses. Neither coding system
supplies a universal reference interval.

## Local synthetic quarantine

Add `--quarantine-db quarantine.sqlite` to persist a validated synthetic
envelope. A repeated batch with identical canonical JSON is idempotent.
Reusing a batch ID for changed content is rejected. The database is local
plaintext and only accepts synthetic fixtures. Validation without the
option still reports counts without writing a database.

## Structural contract in CI

[`joy.intake/1`](../schemas/joy.intake.v1.json) describes the intake envelope
using JSON Schema Draft 2020-12. CI checks the shipped synthetic fixture and
negative examples with both a development-only JSON Schema validator and
the runtime validator. Run locally with `jsonschema==4.26.0` installed and
`PYTHONPATH=src python scripts/check_intake_schema.py`.

JSON Schema is not a promotion or persistence gate. Runtime validation
remains authoritative for cross-record references, unique IDs, strict JSON
parsing and the separate synthetic-only quarantine restriction. The schema
workflow does not access or distribute the research corpus.

The text pattern defines blank characters explicitly to match Python's
`str.strip()` in ECMAScript Unicode mode. CI also runs the shared edge cases
through Node (`node scripts/check_intake_text_regex.mjs`); the Node check covers
only the text patterns, not the entire envelope schema.
