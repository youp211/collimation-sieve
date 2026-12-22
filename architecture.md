# Architecture

**Mason Bramer**
December 2026

How `collimation-sieve` is built, and why each part is shaped the way it is.
Every design decision below was forced by something that broke; the defect that
forced it is cited.


## The shape of the thing

Four layers, each depending only on the one beneath it.

```
  prediction     predict.py, feasible.py        no sampling at all
  measurement    sensitivity.py, disttest.py,   draws samples, records
                 dst_cells.py                   its own parameters
  verification   benchmark.py, regress.py,      pins behaviour, refuses
                 test_estimators.py             inadequate evidence
  simulation     src/sieve_modes.py             one definition of a trial
```

The layering is the architecture. A result produced at the prediction layer costs
nothing to recompute; one at the measurement layer costs compute; and the
verification layer exists to stop the measurement layer from reporting things
that aren't there. Nothing skips a layer.

## Simulation: one definition of a trial

`src/sieve_modes.py` is 320 lines and exports four things: `collimate`,
`collimate_fast`, `level_t` and `trial`. **Everything else in the project imports
`trial` from here.** That is the single most load-bearing decision in the
codebase, and it is load-bearing because of what happened when it was violated.

`analysis/trace.py` once reimplemented collimation inline so it could report
per-level detail. The golden benchmark then pinned the tracer's copy rather than
the simulator, and went blind to three real perturbations — two "BENCHMARK OK"
lines certifying nothing (CHANGELOG 19). The fix was deleting the duplicate and
threading a `stats` dict through the real `collimate` instead.

The same discipline governs the remote runners. `remote/dst_cells.py` imports
`sieve_modes` from its own directory rather than embedding a copy, so two files
are copied to the remote host instead of one. The older `remote/dst_run.py` does
embed a copy, which then had to be verified behaviourally identical across 240
trials, six cells, two modes, two carry rules and three arities. The import is
cheaper than the proof.

### Where the variation lives

The simulator carries four orthogonal axes, all parameters rather than forks:

**Collimation rule.** `mask` keeps a congruence class selected by a low-bit mask
and relabels by shifting. `interval` keeps a contiguous range selected by the
quotient, which is Peikert's rule. Both live behind one flag so a comparison is a
parameter change, not a code path.

**`mask_fast`.** The mask rule, bitwise-decomposed: the bucket is chosen before
any bucket is enumerated, and membership is decided on the low `t` bits alone,
so the full-width sum is computed only for survivors. 1.8–1.9× end-to-end at
n ≥ 32, and peak memory per collimation falls from 185.5 KiB to 5.7 KiB because
the dict of all 2^t buckets is never built. **Mask-only by construction** — the
interval key is the high bits, which depend on carries out of the low bits, so
there is no corresponding decomposition. Verified: 24,470 mismatches in 50,000
when attempted.

**Carry policy.** `greedy` spends the carried fraction as soon as it accumulates;
`deferred` banks it unless spending would starve the next level; `adaptive`
computes slack from pool size and remaining modulus and switches between them,
with `ADAPTIVE_THETA` as a strength dial. The first two are inventions of this
project. The dial is module-level state, which the remote runner passes to
workers explicitly through the pool initialiser rather than relying on fork
inheritance.

**Arity.** How many vectors combine per level. Bits per level scale as (r−1).

## Verification: pin, then gate, then refuse

Three mechanisms, each catching a different class of error.

**The golden benchmark** (`bench/benchmark.py`, 166 lines) replays twelve traces
across eighty levels and asserts byte-identical behaviour. Six configurations
spanning both carry rules and arities 2, 3 and 4. It catches any change that
touches the RNG stream, which is most changes. Exit 1 means a trace differs,
and nothing else; identical traces on an interpreter other than the recording
one exit 0 and say so, and `--accept-python` records that interpreter in
`golden.json` (CHANGELOG 51). `--record` re-baselines deliberately.

Its limit is precise and matters: it can only certify changes that leave the RNG
stream alone. Three exact optimisations passed it unchanged (1.35–1.56× faster,
traces byte-identical). `mask_fast` reorders RNG consumption, so the benchmark is
silent on it by construction, which is why the next mechanism exists.

**Property gates** (`regress.py`, 370 lines) assert twelve properties rather
than behaviour: determinism, bit-accounting, mechanism, feasibility,
closed-form, estimator-recovery, memory-model, memory-refusal, grid-refusal,
percentile-coverage, kinked-bias, bracket-agreement. They survive intentional
changes that the benchmark would flag, so the two are complementary rather
than redundant. Since CHANGELOG 52 the runner also carries a thirteenth gate,
`golden-trace`, which runs the benchmark's trace comparison, so one
`regress.py` run exercises both mechanisms.

**Distributional equivalence with a canary** (`analysis/disttest.py`, 152 lines)
handles what the benchmark cannot. Three arms per cell: the claim, a control
where the null is true by construction, and **a canary — a deliberately broken
bucket rule that must be detected.** The run fails if the claim fires *or if the
canary does not*.

That second condition is the design point. CHANGELOG 15 records two "BENCHMARK
OK" lines that certified nothing because the perturbations they were meant to
catch had silently never applied — a `sed -i ''` that GNU sed read as a filename.
**A test that cannot demonstrate its own sensitivity proves nothing by passing.**
Measured: claim p 0.770–0.984 across five cells, canary p 5.9e-38 to 5.9e-84.

**Refusal over biased answers.** `analysis/fitlib.py`'s `strict_crossing`
declines to return an estimate when the grid is inadequate, rather than returning
a number with a fictitious standard error. Its criterion was itself rebuilt once:
the original bounded the straddling pair by distance in log2 budget, which is
scale-dependent, so it silently refused small-budget cells already at maximum
resolution while accepting coarser grids at large budget. It now bounds the rate
gap, which is scale-free.

## Measurement: record the conditions with the result

Every measurement tool writes its own parameters into its output. This is not
bookkeeping; it is the fix for a specific defect class.

`analysis/sensitivity.py` (81 lines) re-measures a named cell and records the
seed count *and the seed base* with every row. The scale curve was built by
declaring L_min from whichever of 64 seeds first solved — max-over-seeds with no
confidence attached, blind to any rate below ~4.7e-2, in a problem whose
transitions live in exactly that band (CHANGELOG 27). The points survived
re-measurement, but the method could not have known that.

`remote/dst_cells.py` (306 lines) is the remote classifier. Resumable, and the
resume key includes the carry policy — without it, sweeping policies on one cell
silently skips every run after the first, which cost a whole smoke test's worth
of empty output before it was noticed. Interrupt-safe: workers install `SIG_IGN`
for SIGINT so the parent handles it alone and records the completed batches
(CHANGELOG 22, where the opposite behaviour discarded a 3,600-seed result and
emitted 950 lines of BrokenPipeError). Three modes: solve-rate classification,
`--loss` for per-level drain profiles, and `--sweep` to run several policies in
turn, each getting the full process count rather than competing.

`--sweep` exists because a shell loop over two fields per policy lost every
`--theta` argument to quoting. **A parameterised script that records its
parameters, rather than a command block to paste.**

## Prediction: no sampling at all

Two tools compute from measured laws instead of drawing samples.

`analysis/predict.py` (111 lines) implements the depth predictor. Every constant
is labelled with where it was measured and how to re-measure it, and a
`--selftest` reproduces all nine measured cells. This layer exists because the
project's main result lived only in prose and throwaway scripts until it was
written down as code — nothing could re-run it.

`analysis/feasible.py` (100 lines) answers which cells are runnable before any
are queued, applying the peak-memory law and a pair-operations cost model
calibrated against four timed runs. It exists because a profile was queued
needing 67 GiB against 64 GB of RAM — an OOM the project's own memory formula
predicts exactly, with the formula sitting unread in its own FINDINGS
(CHANGELOG 37). Its element-cost constant carries a 3× safety factor, because
two cells that fit on paper still died.

## Provenance

`release.sh` signs a tag, pushes it, timestamps it through OpenTimestamps and
appends to `PROVENANCE.tsv`. Receipts live in `timestamps/` and are committed,
because the receipt is the only proof the timestamp exists.

The dirty-tree check **fails** rather than warns. It used to warn and carry on,
which is how one tag was cut over a snapshot that did not contain the findings it
was meant to certify — and the timestamp receipt was already minted by the time
anyone looked. `timestamps/` and `PROVENANCE.tsv` are exempt, since the script
stages those itself and would otherwise refuse on its own output.

History is not rewritten. Signed tags attest to specific commit hashes, so
rewriting would orphan the receipts and destroy the record. When a tag lands on
the wrong snapshot the correction is a new tag, not a deleted one.

## Documents as part of the system

`FINDINGS.md` carries results with inline correction pointers at the head of
superseded sections, so a top-down reader cannot take a withdrawn claim as
settled. `CHANGELOG.md` carries thirty-seven defects with mechanisms rather than
descriptions. `AUTHORS.md` separates what was derived here from what came from
the literature, keyed to the commit DAG rather than to recollection, because
wall-clock times mix two timezones and parent-child ordering is the evidence.

The defect log is not an apology. It is the thing that makes the results legible:
a reader can see which claims were tested against which alternatives and what
each one survived.

## What is weakest

Nine definitions of `trial()` exist repo-wide, and three older analysis scripts
import from `src/deferred.py` — a different simulator than `sieve_modes.py`. Any
result those produced came from code the benchmark does not cover. That is the
CHANGELOG 19 pattern, still live in the older layer.

Seven files hardcode `deferred` rather than taking it as a parameter. Given that
greedy beat deferred 26× at one cell, the carry policy being duplicated instead
of injected is the weakest spot in the modularity claim.

Neither is urgent. Both are the kind of thing the gates will surface if they
start to matter, which is what the gates are for.


