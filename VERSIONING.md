# Versioning

Tags are signed and timestamped by `./release.sh`; `PROVENANCE.tsv` and
`timestamps/` are the record.

    patch   vX.Y.Z+1   routine work: gates, fixes, measurements, reorganisation
    minor   vX.Y+1     a result that changes what the project claims
    major   vX+1.0     a breakthrough -- reserved, used sparingly

**Default to patch.** A new finding is not automatically a minor bump; it earns
one only if it changes a claim in FINDINGS.md. Majors are for breakthroughs
only, so the tag list stays readable as a history of real progress rather than
of activity.

Use `./release.sh --next patch|minor|major [message]` to compute the next
version from the latest tag rather than picking one by hand.

## So far

    v0.3  first validated crossing
    v0.4  validation suite; standard errors understated
    v0.5  release tooling
    v0.6  regression gates; coverage figure corrected
    0.6   malformed, delete it (predates the version guard)
