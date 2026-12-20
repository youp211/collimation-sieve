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
- The better normalization for the scale-curve threshold, found by inspection:
  counting full-rate levels rather than all productive levels widens the class
  gap from 1.21x to 1.38x on the same eight points.
- Diagnosed the convolution failure as a cadence-baseline error rather than a
  modelling problem, and said so before any more fitting happened. Loss had been
  measured against the budget instead of against the ideal schedule's own m at
  the level that sets the cadence, charging every run a constant 4 bits. Fixing
  the baseline is what closed the accounting (CHANGELOG 31).
- The multiple-filters framing: correcting for deviance through several filters
  aligned on a set cadence, rather than one threshold. That is the decomposition
  `deficit = loss + carry_final - spare`, which turned out to be exact and
  retired the threshold entirely (FINDINGS 26).
- Ran compute, and signed and timestamped every release.

`sched_unbalanced` in `src/sweep3.py` is reserved for him and left as a stub
deliberately.

**Claude (Anthropic)** — implementation. Wrote the simulator variants, the
measurement harnesses, the analysis code, the gates and this documentation.
Also authored every one of the thirty-one defects in CHANGELOG.md, which is the
honest other half of that contribution.

## Attribution going forward

Commits are authored by Mason with a `Co-Authored-By` trailer for Claude.
History before 2026-12-19 is **not** rewritten: the signed tags and their
OpenTimestamps receipts in `timestamps/` attest to specific commit hashes, and
rewriting would orphan them and destroy the provenance record.

## Acknowledgments

Chris Peikert, "He Gives C-Sieves on the CSIDH" (eprint 2019/725, EUROCRYPT
2020) -- the analysis this project is measured against, and the source of the
depth relation that FINDINGS 12 independently rediscovered. See
notes/peikert-2019-725.md.

### What was derived here, and what came from the literature

The distinction is verifiable from the commit DAG rather than from anyone's
recollection. Wall-clock times in `git log` mix two timezones (a cloud
container and a Mac), so the parent-child ordering is the evidence.

**Derived from measurement, before 2019/725 was read** -- all ancestors of
`ccd4a40`, the commit that introduces notes/peikert-2019-725.md, and all
contained in the signed and timestamped tag **v0.6.1**:

- the closed form `L_min = ceil(n / floor(log2 budget)) + growth`, and that
  deferred attains it exactly (`16b815a`, FINDINGS 12)
- feasibility as arithmetic: infeasible iff max sum(t) < n, 48/48 cells
  (`955b4ec`, FINDINGS 9)
- the greedy and deferred carry rules themselves, which are inventions of this
  project and have no counterpart in the paper
- the two-regime solve curve, the structural zeros, the validated crossing, and
  the whole measurement apparatus -- gates, golden benchmark, bootstrap

**Taken from 2019/725 after reading it:**

- interval collimation, where survivors occupy a contiguous range selected by
  the quotient floor(b'/S), rather than a congruence class selected by a
  low-bit mask (`205e55e`)
- arity as a parameter, and the (r-1) term in the depth relation
- the published CSIDH-512 figures used as validation targets

**What Peikert's paper already contains**, and which the closed form therefore
rediscovers rather than establishes: the depth relation
`d ~ log_L(N/S0)/(r-1)`. At arity 2 and S0 ~ 1 this is `log_L(N)`, which is
exactly `n / log2(budget)`. The agreement is structural, not approximate.

Independent rediscovery is worth stating plainly and is not a weaker claim than
novelty: landing where the published analysis lands is evidence the reasoning
was sound. It does not reduce the citation obligation, which is unconditional.
