# Authors

**Mason Bramer** — principal investigator. Directed the research, set its
scope, and made every call about what to pursue and what to drop.

Specific contributions that changed the work rather than merely approving it:

- The log-scale instinct behind FINDINGS 12. The closed form came from asking
  whether a log constant could correct the drift; the answer was no, but the
  question put the scale in the right place, and quantizing it produced the
  only zero-parameter result in the project.
- "Don't stack intervals unless we have known loss." This became the rule
  against composing SEs in quadrature, and is what sent the bootstrap at the
  contrast rather than the endpoints.
- "We're pushing too deep, by my direction, but that's to discover." The
  diagnosis that the carry layer had closed and the work should move outward,
  which produced the regression-gate suite rather than more depth.
- The push for regression testing as the condition for leaving a layer.
- Caught several errors directly, including the claim that 24 hours of work
  had happened when it had been four, and the premature "it's linear" framing.
- Ran compute, and signed and timestamped every release.

`sched_unbalanced` in `src/sweep3.py` is reserved for him and left as a stub
deliberately.

**Claude (Anthropic)** — implementation. Wrote the simulator variants, the
measurement harnesses, the analysis code, the gates and this documentation.
Also authored every one of the eighteen defects in CHANGELOG.md, which is the
honest other half of that contribution.

## Attribution going forward

Commits are authored by Mason with a `Co-Authored-By` trailer for Claude.
History before 2026-12-19 is **not** rewritten: the signed tags and their
OpenTimestamps receipts in `timestamps/` attest to specific commit hashes, and
rewriting would orphan them and destroy the provenance record.
