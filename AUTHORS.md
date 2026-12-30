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
- The observation that a constant slack bias is the wrong shape for a quantity that
  varies with depth, so the correction should scale with levels remaining. It is
  implemented as `carry_mode="gradient"` and it is **refuted** -- greedy beats it
  by 4.8 SE at the most favourable measured cell -- but the reason it loses is
  the result: improving the slack estimate cannot help when the slack test is
  itself what costs (CHANGELOG 38). The idea isolated which part of the policy
  was wrong.
- The caution that a system with enough knobs can be tuned to any answer, which
  is the correct reading of this framework's main liability and the reason the
  canary arms and grid refusals are load-bearing rather than decorative.
- Designed the schedule's capacity floor, and said so from the start: the ideal
  per-level `t` follows from the budget alone, since vector length starts at 2
  and squares until the cap binds. Writing it down and testing it is what
  retired four constants from the L_min predictor -- `PREFIX_BITS`, `CARRY`, the
  level offset and the underived ~4-bit threshold were a budget-64 encoding of
  this same arithmetic. The capacity form reproduces all nine measured L_min at
  budget 64 and is correct on 8 of 9 cells at four other budgets, with no fitted
  structural constants (FINDINGS 39). It also located the error in the frontier
  run: n=136 at budget 1024 with L=16 is ten bits short of n before any loss
  exists, so its null was structural (CHANGELOG 40).
- Knew the model before the vocabulary for it. The framework in
  `archive/lambda-omega-framework.md` -- a bounded reserve against an
  accumulating drain, with the carry recovering what the floor discards -- was
  his design, described in his own terms, before any of it was matched to the
  ruin-theory literature that has studied the same shape for a century. The
  matching added names and standard machinery; it did not supply the structure.
- Read the exponent as a variance axis, which closed the per-level loss relation:
  the loss is a quantile of the chosen bucket's occupancy, and both that
  distribution and the tail depth it is read at are derivable, so the relation has no
  fitted parameter (FINDINGS 43). It replaced a two-constant fit over nine
  depths and explains the profile's shape as a consequence rather than a
  coincidence.
- The modular reading of the system: each part has a measurable interface and a
  transfer function, so the composite is composed rather than extrapolated. It
  holds up as a diagnosis of the defect log -- 17 of the last 25 entries are a
  value valid inside one module consumed by another -- and it is why the oracle
  being unmodelled is a composition step rather than a gap.
- "Test with factors of what you are": scaling a check down rather than running
  it at size. It is what exposed that the loss relation's domain is occupancy rather
  than depth, and it ran in seconds where the full cells timed out.
- Ran compute, and signed and timestamped every release.

`sched_unbalanced` in `src/sweep3.py` is reserved for him and left as a stub
deliberately.

**Claude (Anthropic)** — implementation. Wrote the simulator variants, the
measurement harnesses, the analysis code, the gates and this documentation.
Also authored every one of the forty-five defects in CHANGELOG.md, which is the
honest other half of that contribution.

## Attribution going forward

Commits are authored by Mason and carry no co-author trailer. The sentence
here used to say they carry a `Co-Authored-By` trailer for Claude; exactly one
commit of the forty does, `880b8c6`, which is the commit that added the
sentence. Sixteen commits are authored `Claude <noreply@anthropic.com>`, and
they stay that way -- the work was real and the record of it is accurate.
History is **not** rewritten: the signed tags and their OpenTimestamps receipts
in `timestamps/` attest to specific commit hashes, and rewriting would orphan
them and destroy the provenance record.

## Acknowledgments

Chris Peikert, "He Gives C-Sieves on the CSIDH" (eprint 2019/725, EUROCRYPT
2020) -- the analysis this project is measured against, and the source of the
depth relation that FINDINGS 12 independently rediscovered. See
notes/peikert-2019-725.md.

### The literature this project borrows its vocabulary from

Listed because the repository takes its name, its problem statement and its
validation targets from this work, and none of it originates here. Nothing in
this repository is a contribution to any of it -- see the README scope note.

- Greg Kuperberg, "A subexponential-time quantum algorithm for the dihedral
  hidden subgroup problem" (arXiv:quant-ph/0302112, 2003) -- the first sieve
  for the dihedral HSP, `exp(O(sqrt(log N)))` in time, queries and quantum
  space.
- Greg Kuperberg, "Another subexponential-time quantum algorithm for the
  dihedral hidden subgroup problem" (arXiv:1112.3333, 2011; TQC 2013, LIPIcs
  vol. 22, pp. 20-34) -- **the collimation sieve**, which this repository is
  named after. Same running time, `O(log N)` qubits, `exp(O(sqrt(log N)))`
  classical memory. The word "collimation" is his.
- Wouter Castryck, Tanja Lange, Chloe Martindale, Lorenz Panny and Joost Renes,
  "CSIDH: An Efficient Post-Quantum Commutative Group Action" (eprint 2018/383,
  ASIACRYPT 2018, pp. 395-427) -- the scheme whose group action inverse problem
  is the reason any of this is studied at these parameters.
- Xavier Bonnetain and Andre Schrottenloher, "Quantum Security Analysis of
  CSIDH" (eprint 2018/537, EUROCRYPT 2020; later revised as "... and Ordinary
  Isogeny-based Schemes") -- the other concrete-cost analysis of abelian hidden
  shift against CSIDH parameters, alongside Peikert. Not previously cited here,
  which was an omission: it is standard for these parameters.

The equivalence between the dihedral hidden subgroup problem and the abelian
hidden shift problem, which is what makes a commutative group action vulnerable
to a sieve at all, is also not from this repository.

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
