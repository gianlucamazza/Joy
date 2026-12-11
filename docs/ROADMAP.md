# Roadmap

Status: pre-alpha, synthetic-only, no hosted intake, no clinical deployment.
Work in small pull requests. A technically green change does not constitute
clinical acceptance. This roadmap supersedes the earlier four-phase numbering.

| Milestone | Depends on | Exit evidence |
| --- | --- | --- |
| M0 — Repository Foundation & Governance | — | Reproducible CLI/test receipt, least-privilege CI, contribution and privacy rules, release checklist and backlog. |
| M1 — Clinical Evidence Infrastructure | M0 | Versioned contracts and validator; source provenance, rights and review states; synthetic import; quarantine cannot reach retrieval. |
| M2 — Addison Knowledge Module | M1 | Reviewed scope and terminology; claim-level evidence and uncertainty; documented permission for any redistribution; clinician sign-off on the exact module revision. |
| M3 — Longitudinal Clinical Workspace | M1 | Local multi-animal and episode model; typed sourced events; verified extraction/timeline, explicit export and deletion with isolation tests. Synthetic only before approval. |
| M4 — AI Reasoning & Safety Harness | M1, M2 and local handoff surface | Model-off fallback; strict evidence-bound outputs; deterministic safety precedence; clinician-reviewed policy; prompt-injection and failure regressions. |
| M5 — Web Application & Accessibility | M3; M4 for assisted flows | Italian/English mobile-first synthetic workflows; browser and assistive-technology checks; privacy controls; no real-data collection by default. |
| M6 — Independent Clinical Validation | M2–M5, external approvals | Preregistered retrospective evaluation, then approved silent prospective evaluation; blinded adjudication, group splits and uncertainty reporting. |
| M7 — Public Research Release | engineering gates; M6 for clinical claims | Reviewed scope and artifact provenance; signed go/no-go for any owner-facing clinical deployment. Only approved or clearly synthetic materials released. |

## Delivery status

- **M0** — Local CLI, automated CI and research release documentation are in place.
- **M1** — The versioned intake validator and persistent synthetic quarantine are available. Reviewed corpus snapshots and retrieval are pending.
- **M2** — The Addison bibliography and evidence design are available. Rights clearance and veterinary approval of the exact claim revisions are pending.
- **M3** — The local synthetic workflow includes episodes, versioned laboratory results, manual confirmation through the Python API, historical handoff, animal export and scoped deletion.
- **M4–M5** — Deterministic follow-up questions, the optional provider and the bilingual interface are pending.
- **M6–M7** — The research pre-release ships local synthetic workflows. Independent validation and the decision about an owner-facing pilot remain separate milestones.

Next engineering priorities are reviewed corpus snapshots and deterministic follow-up questions. Source rights and clinical review can proceed alongside them. Original records, the founding transcript and external datasets remain private. See [release readiness](RELEASE.md).
