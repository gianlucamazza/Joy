# Validation protocol (proposal)

Retrospective blinded evaluation first, with independent veterinarian adjudication. Recruit diverse consented cases, emergency and non-emergency mimics, contradictory histories, missing data and normal labs. Freeze time-ordered input snapshots before outcome; group splits by animal. Exclude the founding case from held-out validation. Compare structured handoff, generic LLM baseline and JOY with identical information.

Pre-register outcomes, sample-size rationale and thresholds with clinical partners. Primary: sensitivity for veterinarian-adjudicated immediate escalation, false reassurance, unsafe delay and treatment advice; false-negative severity. Secondary: evidence extraction correctness, citation entailment and fabricated sources, handoff completeness, clinician usefulness, user comprehension, false escalation burden, subgroup effects. Report uncertainty intervals and failures. Include adversarial inputs, model/provider outages and prompt injection.

Automated tests are software checks, not clinical validation. No public owner-facing pilot until clinician-approved thresholds, zero observed critical unsafe outputs in a predefined stress suite, independent legal/privacy/security and explicit approval. Zero observed errors is not proof of zero risk. Revalidate on model, policy and corpus changes.

## Operational separation

Before any independent evaluation, run the synthetic chronological regression
in `tests/test_timeline_snapshot.py` as a software preflight. It tests equal
timestamps, a next-day correction, unknown visibility, and a backdated
observation appended after capture. For chronological evaluation, record the
projection and policy revision and the scoped snapshot ID and both watermarks.
Capture at the intended information boundary and retain the output and
provenance under the applicable approvals. A timestamp-only historical
projection can admit backfills and cannot establish the information boundary.

Keep the founding reconstruction and all development examples out of the
independent test set. Reconstruct in timestamp order, record what was known
before the diagnosis and include alternative hypotheses and failures. Any
actual reconstruction stays private pending authority, rights, linkage and
clinical review; no raw transcript in repository or evaluation tooling.

Start prospective work silently, with outputs hidden from treatment decisions
and no changes to ordinary care. A veterinary partner must record an ethics
determination and independent legal/privacy approval before it begins.
Added sampling, operator prompts that could change care, or a switch to an
interventional design require renewed review; do not assume exemption under
[Directive 2010/63/EU](https://eur-lex.europa.eu/eli/dir/2010/63/oj/eng).
Use [CARE](https://pmc.ncbi.nlm.nih.gov/articles/PMC3844611/),
[STARD-AI](https://www.nature.com/articles/s41591-025-03953-8) and
[DECIDE-AI](https://www.nature.com/articles/s41591-022-01772-9) as adapted
reporting checklists, not certifications.
