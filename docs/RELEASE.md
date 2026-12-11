# Release readiness

## Engineering pre-alpha

- [ ] Exact PR-head test matrix green and review delivery scope.
- [ ] Run synthetic CLI handoff from a clean checkout and record exact revision.
- [ ] Inspect changed files and history for private artifacts or third-party assets.
- [ ] Record known limitations, source and policy versions, and rollback path.
- [ ] Verify authorized tag and artifact settings separately; no automated package publishing.

## Clinical or hosted release (blocked)

Requires qualified veterinary sign-off on exact corpus/policy revisions, independent
validation, legal/privacy review, accessibility and security acceptance, and an
explicit recorded go/no-go. No real-data upload endpoint or public case release
before these gates and the applicable rights and approvals. An open repository,
successful CI, or a consented case does not satisfy this checklist.
