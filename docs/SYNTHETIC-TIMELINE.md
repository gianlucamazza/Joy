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

For an existing v5 fixture database:

```sh
joy timeline handoff --db demo.sqlite --animal synthetic-a --episode episode-a --as-of 2026-01-01T11:00:00Z
```

The command opens the database read-only and evaluates the latest recorded
observations per source for each supported Boolean rule. The latest eligible
observation and recording times within each source select its representative
reports; an exact timestamp tie retains both. Opposing reported values are
returned in `observation_conflicts` with source and event IDs and both times.
The reported value stays unknown; the demo retains existing illustrative
alerts for positive reports without deciding which source is correct. A missing
value alone is not an opposing report. This is a synthetic projection, not a
clinical conflict resolution policy. It includes visible lab versions
as reported. The optional `--cutoff-sequence` applies only to lab versions.
An observation appended later with an eligible recording time can change
the Boolean handoff when using `--as-of`, even with that option.

### Frozen handoff

```sh
joy timeline snapshot --db demo.sqlite --animal synthetic-a --episode episode-a --as-of 2026-01-01T11:00:00Z
joy timeline handoff --db demo.sqlite --animal synthetic-a --episode episode-a --snapshot SNAPSHOT_ID
```

Save the returned `snapshot_id` and use it in the second command. The first
command stores the UTC cutoff and the per-episode observation and lab ledger
watermarks and the generated handoff atomically. The second returns the
stored handoff for that animal and episode without running current policy.
In Python the equivalents are
`capture_episode_snapshot(animal_id, episode_id, cutoff_at)` and
`episode_handoff(animal_id, episode_id, snapshot_id=...)`.

Observations must have been appended by capture and have a recording time at
or before the cutoff. Projection v2 preserves conflicting eligible reports
rather than breaking ties by event ID. Older frozen projections are replayed
as stored. Lab versions
must have been appended by capture and have explicit visibility at or before
the cutoff. Equal lab visibility times are ordered by sequence within each
lineage. A new snapshot can include an eligible backfill. Capture freezes the
database as it exists at capture, so backdated data already present can be
included. A timestamp or legacy lab watermark alone cannot establish the
earlier database state.

Each frozen handoff carries the policy and projection versions and the
packaged source hashes for those two modules. The synthetic projection has
no knowledge package dependency. The stored JSON digest detects payload
corruption; a local SQLite database is not an authenticated artifact. Deleting
the animal removes its snapshots and payloads, and replay returns unavailable
even if those identifiers are recreated. Unknown scope, legacy snapshots
without a pinned interpretation, and corrupted payloads also return unavailable.
Keep the exported JSON if you need the original artifact independent of the
database; database copies include snapshots already present in the copy.

### SQLite migration and rollback

Take a consistent SQLite backup of synthetic fixtures before upgrading. Open
the database once with the writable Python API, for example
`python -c 'from joy.timeline import SyntheticTimeline; SyntheticTimeline("demo.sqlite").__exit__()'`.
The transaction upgrades v1–v4 to v5. Existing v1–v3 Boolean rows get append
sequences in identifier order, preserving timestamps and export ordering.
Lab sequences, visibility, review metadata and export schemas are preserved.
The v4 upgrade preserves watermarks but never manufactures policy or payload
provenance for legacy snapshots. Export any legacy handoffs you need with
the old software before upgrading, and label them as legacy. The CLI expects v5.

For rollback, restore the pre-upgrade backup and use the matching older JOY
version. The backup reflects its capture point and excludes later writes.
Keep any later synthetic exports you need before restoring. There is no
in-place downgrade.

## Manual review of structured extracts

Use `stage_lab_extract` to enter a structured draft from a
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
Deletion requires an existing v5 database and explicit confirmation. It
cascades to that animal's observations, published results, drafts and snapshots.
