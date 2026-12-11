# Architecture and ADRs

```mermaid
flowchart TD
 A[Owner input] --> B[Untrusted ingestion and review]
 B --> C[Evidence ledger]
 C --> D[Deterministic safety policy]
 C --> E[Case projection]
 E --> F[Optional model]
 R[Curated source retrieval] --> F
 F --> G[Schema and evidence validation]
 D --> H[Handoff]
 E --> H
 G --> H
```

The local implementation includes structured handoff, illustrative reminders,
synthetic quarantine and a versioned SQLite timeline. Model integration and
curated retrieval are roadmap components.

- ADR-001: Deterministic shell, untrusted model. A model cannot mutate facts, approve triage, prescribe or suppress warnings. Failure falls back to local handoff.
- ADR-002: Evidence-first. Append corrections with provenance, time, verification and supersedes. Privacy deletion removes data and derived projections; no immutable personal data storage.
- ADR-003: Model/transport independent. Typed provider contract; local first, explicit opt-in for remote processing; minimum payload, no raw prompt logs. Model and corpus versions recorded for evaluation.
- ADR-004: Standard first. Python domain core, proposed SQLite and JSON Schema; assess relevant veterinary vocabularies before mappings; no unsupported interoperability claims.

Uploads, retrieved content, model output and OCR are untrusted. Never execute embedded instructions. Deny model tool access by default.
