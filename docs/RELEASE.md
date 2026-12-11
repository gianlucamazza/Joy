# Release readiness

## Engineering pre-alpha

- [ ] Exact release-candidate test matrix green and review delivery scope.
- [ ] Run synthetic CLI handoff from a clean checkout and record exact revision.
- [ ] Inspect changed files and history for private artifacts or third-party assets.
- [ ] Record known limitations, source and policy versions, and rollback path.
- [ ] Verify authorized tag and artifact settings separately; no automated package publishing.

## v0.1.0a1 research pre-release

- Distribution is via GitHub source archives.
- Runtime policy is `illustrative-0.1`. The intake schema is `joy.intake/1` and the synthetic timeline database schema is v3.
- Before a writable upgrade from timeline v1 or v2, retain a copy of the synthetic database. To roll back, restore that copy and use the prior repository revision.
- The release includes the local synthetic workflow. Corpus approval, assisted reasoning and independent clinical validation remain roadmap work.

## Clinical or hosted release (blocked)

Requires qualified veterinary sign-off on exact corpus/policy revisions, independent
validation, legal/privacy review, accessibility and security acceptance, and an
explicit recorded go/no-go. No real-data upload endpoint or public case release
before these gates and the applicable rights and approvals. An open repository,
successful CI, or a consented case does not satisfy this checklist.
