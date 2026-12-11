# Synthetic longitudinal store

M3 starts with a local, dependency-free SQLite fixture store. Animals are
synthetic canine identifiers, episodes are scoped to one animal, and coded
observations are scoped to that episode. Each observation carries a synthetic
source ID, observed and recorded UTC timestamps, a true/false/unknown report
and an unverified status. No interpretation or diagnosis is inferred. Export
is a versioned snapshot of one animal; logical row deletion cascades to its
episodes and observations. Another animal's rows are unaffected.

```python
from joy.timeline import SyntheticTimeline

with SyntheticTimeline() as db:  # in memory by default
    db.create_animal("synthetic-a")
    db.create_episode("synthetic-a", "episode-a")
    db.add_observation(
        "synthetic-a", "episode-a", "event-a", "fixture-1", "sample-observation",
        "2026-01-01T10:00:00Z", "2026-01-01T11:00:00Z", None,
    )
    snapshot = db.export_animal("synthetic-a")
    db.delete_animal("synthetic-a")
```

Passing a local path persists plaintext fixture data across connections; filing
an ID as synthetic does not anonymize or validate the input. **Never use real
records.** Logical deletion is not secure erasure of files, journals, backups
or exported copies. There is no shared-service authorization, encryption,
report ingestion, treatment tracking, clinical export, GUI or migration of
real data. Production controls and clinician review remain independent gates.

## Versioned lab fixtures

`add_lab_version` appends an exact version of a fictional reading. The identity
is scoped by animal, episode and lineage; a correction refers to a prior version
of the same source, code and observation time. Independent reports stay in
separate lineages. Literal values and units are not normalized. Missing values
use `unknown`, `not_collected`, or `result_not_available`.

Collection, source issuance, recording and first evidenced model visibility
are distinct UTC timestamps. The last is supplied by the synthetic fixture,
never inferred from generation or recording. `lab_as_of` returns the newest
version visible at a specified cutoff per lineage. Unknown visibility stays
in the audit only. An optional `cutoff_sequence` freezes a ledger prefix so a
later backfill cannot change a previously frozen view. A single dated regression
in `test_lab_as_of_does_not_backdate_and_preserves_audit` covers the historical
original, next-day correction, and independent conflicting report.

`export_lab_audit` includes all versions for one animal separately from the
unchanged Boolean observation export. A v1 synthetic database is upgraded
on open; the migration and scoped logical deletion are covered by tests. These
fixtures and interfaces are not an authorization or interoperability boundary.

## Episode handoff

For an existing v3 fixture database:

```sh
joy timeline handoff --db demo.sqlite --animal synthetic-a --episode episode-a --as-of 2026-01-01T11:00:00Z
```

The command opens the database read-only and evaluates the latest recorded
observation for each supported Boolean rule. It includes visible lab versions
as reported. The optional `--cutoff-sequence` applies to lab versions. Save
the JSON output to preserve a snapshot of the entire handoff.

## Manual review of structured extracts

Open the fixture store with its default writable mode to upgrade a v1 or v2
database to v3. Use `stage_lab_extract` to enter a structured draft from a
synthetic document, including its source ID, page, and literal result and unit.
Use `confirm_lab_extract` with an explicit UTC confirmation timestamp to
publish the version. An optional `supersedes` links corrections to the prior
version. Drafts are excluded from projections. The audit export includes the
page, literal interval and confirmation date of published extracts. Numeric
flags require a confirmed value and both interval bounds in decimal notation.

## Export and deletion

```sh
joy timeline export --db demo.sqlite --animal synthetic-a
joy timeline delete --db demo.sqlite --animal synthetic-a --confirm
```

Export emits one JSON snapshot containing the timeline and published lab audit.
Deletion requires an existing v3 database and explicit confirmation. It
cascades to that animal's observations, published results and drafts.
