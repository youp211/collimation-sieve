# collimation-sieve

> **What this measures.** This harness measures **schedule reach, not key
> recovery.** "Solved" here means `M == 1` — the schedule cleared `n` bits. The
> main harness never plants a secret and never checks a value against one: leaf
> pools are `[0, random]` and the final survivor is trivially 0. Every result
> recorded here, including the n = 136 confirmation and the 198-bit frontier
> figure, is a statement about schedule reach and capacity, and **not** about
> key recovery.
>
> A separate value-faithful harness, which does plant a secret and carry it as a
> phase through the mask arithmetic, measured recovery at **0.00 whenever the
> real fat-level survivors are absent** — fabricating the level, or keeping 50%,
> 25% or 10% of it and refilling the count, each solved the schedule and
> recovered nothing. A final survivor yields the secret only if its entire
> lineage to the leaves is real. **Completing the schedule is not getting the
> secret.**

**Scope, first: this is not a faithful model of Kuperberg's collimation sieve.**
At a fixed budget it scales as `2^(n/log2(budget))`, which is exponential in
`n`; the collimation sieve runs in `exp(O(sqrt(log N)))` time and queries, which
for an `n`-bit group order is `2^O(sqrt(n))`. Those are different cost
functions, so this simulates the *shape* of a collimation-style search, not the
algorithm it is named after. (`2^(n/4)`, quoted here until entry 56, is the
budget-18 row of that relation, not a property of the construction; the slope at
a fixed budget is `1/log2(budget)` -- see `RESULTS.md`.)
Nothing measured here is evidence about collimation sieves, CSIDH, or
isogeny-based cryptography. It is a learning artifact plus a reusable
measurement harness.

### What the real algorithms solve, and what this is not

Stated precisely, because a scope note only means something if the thing being
disclaimed is identified.

The target is the **dihedral hidden subgroup problem**, equivalently the
**abelian hidden shift problem**: given `f` and `g` on an abelian group with
`g(x) = f(x + s)`, recover the shift `s`. Kuperberg gave two quantum algorithms
for it -- the 2003 sieve, and the 2011/2013 *collimation* sieve this repository
is named after, which keeps the `exp(O(sqrt(log N)))` running time while needing
only `O(log N)` qubits in place of the first algorithm's subexponential quantum
space, at the cost of `exp(O(sqrt(log N)))` classical memory.

CSIDH's security rests on the **group action inverse problem**, also called
vectorization: given `x` and `g * x` under a commutative class-group action on
supersingular curves, recover `g`. Because that action is commutative, the
problem is an instance of abelian hidden shift, which is the only reason a sieve
bears on it at all. The concrete-cost analyses for CSIDH parameters are Peikert
(eprint 2019/725) and Bonnetain-Schrottenloher (eprint 2018/537).

This simulator addresses none of that. It has no group action, no isogenies and
no quantum state. It is a classical model of a collimation-shaped search over
integers mod `2^n`, and `n` here is a bit-width in that model, not a class-group
order.

## What is here

| Path | What it is |
| --- | --- |
| `src/sieve_modes.py` | **The production simulator.** Both collimation rules (`mask`, `interval`), the bitwise-decomposed `mask_fast`, arity, and both carry policies. Everything else imports `trial()` from here. |
| `src/csieve2.py` | The earlier minimal simulator, kept as the record of what v2 measured. Superseded by `sieve_modes.py`. |
| `src/sweep3.py` | Parameter sweep. Multiprocess, resumable, atomic levels. |
| `bench/benchmark.py` | Golden-trace benchmark: 12 traces, 80 levels, byte-identical behaviour. Catches any change that touches the RNG stream. Exits 1 on a trace difference only: an interpreter change with identical traces is reported and recorded by `--accept-python`, not failed (CHANGELOG 51). `--record` re-baselines. |
| `bench/test_benchmark.py` | Self-test for the harness above: pins its decision between a behaviour change and an interpreter change. 21 checks, 7 cases, goldens built in a temp directory. |
| `regress.py` | Thirteen gates: determinism, bit accounting, mechanism, feasibility, closed form, estimator recovery, memory model, memory refusal, grid refusal, percentile coverage, kinked bias, bracket agreement, golden trace. Twelve are property gates; `golden-trace` runs the behaviour pin, so one command is the whole verification story (CHANGELOG 52). `--list` says what each one locks. |
| `analysis/sensitivity.py` | Re-measures a named cell at a stated seed count, recording the seed count and seed base with every row. |
| `analysis/disttest.py` | Distributional equivalence for modes the benchmark cannot certify. Carries a control arm and a canary arm that must fire. |
| `analysis/trace.py` | Level-by-level tracer, both rules, one seed. |
| `analysis/analyze.py` | Variant comparison with Bonferroni correction and dispersion checks. |
| `analysis/fitlib.py` | Crossing estimators. `strict_crossing` refuses an inadequate grid rather than returning a biased number. |
| `analysis/gridtest.py` | Grid-sensitivity harness: same seeds, two budget grids, measures the disagreement. |
| `analysis/test_estimators.py` | Validation gate against synthetic data whose true crossing is known by construction. |
| `analysis/predict.py` | The L_min rule in code, with a selftest over the nine measured cells. Every constant is measured, not fitted to L_min. |
| `analysis/feasible.py` | Reachable frontier from the measured cost and memory relations: largest n at each budget for a stated RAM, wall clock and process count. |
| `remote/dst_cells.py` | Cell classifier for dst. Imports `sieve_modes` from its own directory rather than embedding a copy. |
| `remote/dst_cells.py --loss` | Per-level loss profile, the cheap measurement the L_min predictor is built from: 300 seeds, no rare event. |
| `remote/dst_cells.py --sweep` | Runs several carry policies in turn on the same cells, each with the full process count. |
| `remote/dst_run.py` | Earlier standalone runner for dst. Embeds its own simulator copy, verified behaviourally identical. |

The remaining files in `analysis/` are single-question probes kept for
provenance; each is named in the `FINDINGS.md` section that used it.

See `FINDINGS.md` for results and `CHANGELOG.md` for the defect history, which
is the part that makes the rest legible.

## Reproducing

```bash
python3 src/sweep3.py --out results.csv --variants blind,grow,paired \
  --seeds 300 --ns 24,28,32 --levels 8,9,10,11 \
  --budgets 12,16,20,24,28,32,40,48,64,80

python3 analysis/analyze.py results.csv
```

Resumable: re-run the identical command and it skips rows already in the CSV.
`--max-ops` guards against configs that would wedge a core.

Grid-sensitivity check, which any crossing estimate should pass before it is
quoted:

```bash
python3 src/sweep3.py --out gA.csv --variants blind --seeds 600 \
  --ns 28 --levels 10 --budgets 12,16,20,24,28,32
python3 src/sweep3.py --out gB.csv --variants blind --seeds 600 \
  --ns 28 --levels 10 --budgets 16,17,18,19,20,21,22
python3 analysis/gridtest.py gA.csv gB.csv
```

## The portable part: knobs

Nothing in `FINDINGS.md` transfers. At a fixed budget the simulator scales
`2^(n/log2(budget))` where the real collimation sieve is subexponential in
`sqrt(n)`, so every result here is a true statement about this code and not
about any cryptosystem.

What transfers is the accounting of knobs, and it transfers because it does not
depend on the model being right. Of the fifteen defects logged on 2026-12-19,
roughly twelve were knob-handling errors rather than wrong science. There are
three kinds and they fail differently.

**Control knobs** are the ones you set: budget, arity, carry policy, seed count,
process count. They fail by being held fixed and then generalised past that
setting (the solve-rate cliff existed only at budget 64; every L_min in the
project was measured under one carry policy), by being pushed past a known limit
(a run queued at 67 GiB against 64 GB of RAM, an OOM this project's own memory
formula predicts exactly), or by being varied two at a time, which confounds
(lambda against budget while depth moved as well).

**Observable knobs** are the ones the system sets and you measure: the per-level
loss, the final carry, spare, margin. They fail by being mistaken for controls,
or by being measured against the wrong reference -- loss was first measured
against the budget rather than against the ideal schedule's own survivor count,
which charged every run a constant 4 bits.

**Apparatus knobs** are thresholds inside the measuring equipment: a
total-variation floor, a grid-adequacy rate gap, a dispersion gate, a seed count
at which a cell is declared unsolvable. These are the dangerous ones, because a
badly set apparatus knob produces findings indistinguishable from real ones. One
threshold flagged a cell that was fine. Declaring L_min from whichever of 64
seeds first solved is max-over-seeds with no confidence attached. And one
discriminator scored 5 of 8 while resting on a quantity that was identically
zero across the whole sample, so it could not have discriminated anything.

The discipline follows from the taxonomy:

- a knob held fixed is a scope limit on every finding that used it, so name it
  in the finding
- a knob extrapolated past its measured range yields a prediction, not a result
- an apparatus threshold must be checked for whether it *can* vary before its
  verdict counts
- anything treated as a control that the system actually sets will mislead about
  cause

Turning knobs is the work. Knowing which kind you are turning is what keeps the
answers honest, and that part is the same whatever is being measured.

## Tips for working in this repo

Practical, in the order they come up.

**Scale the check down before running it at size.** A question answered at
reserve 16 with 30 seeds in three minutes is usually the same question as one
answered at reserve 1024 in eleven hours. Cost per merge grows as the product,
so moving the reserve down cuts it geometrically while moving seeds down only
cuts it linearly -- and loss converges slowly in seeds anyway, five sitting
within 15% of 150. Screen by moving the reserve, keep the seeds low, and spend
the long runs only where the answer has to be defensible.

**Check the arithmetic you already derived before queueing anything.** Two runs
in this project, eleven hours and one OOM, were spent on cells that formulas
already in this repository said were impossible. Both checks are four lines.
`capacity(L) - n > 0` and the peak-memory formula are the two to run first.

**Batch smaller than you think.** `--batch` controls when output appears and
when the CSV is written, not just how work is chunked. A 60-seed run with
`--batch 200` prints nothing and writes nothing until every seed finishes, so a
kill leaves no evidence. Use a batch of a tenth of the seed count.

**600 seeds before calling a cell unsolvable.** A rate of 0.012 shows zero
solves 9% of the time at 200 seeds and 30% at 100. 200 seeds distinguishes a
rate near 0.5 from one near zero and nothing finer.

**Name the mode in the filename.** Every stage in `proof.sh` writes its own CSV,
log and `.params` with the host, process count, python version and the SHA of
both the runner and the simulator. A default output path cost one completed run.

**A constant is valid only inside the module it was measured in.** Most defects
here are one value crossing one boundary: a loss rate measured under deferred
applied to greedy, a prefix measured at one reserve applied at another, an arity
hardcoded where the equation has a parameter. Before reusing a number, ask which
module produced it.

**Prefer a two-sided test.** A run that can only confirm what you built teaches
less than one where either outcome is informative. The predictor question was
settled by the cell where two estimators disagreed, not by the cell where both
agreed.

**Match the type, not just the name.** `capacity - sum_t` and the loss profile
are both "loss" in English and different quantities in fact -- the first is
`loss + carry`. One retracted defect came from comparing them.

## Four methodological lessons

The newest first, because it has now cost two runs: **check the arithmetic you
already derived before buying compute.** A memory formula derived here predicts
that n=108 L=23 at 27 processes needs 67 GiB against 64 GB; the run was queued
anyway and died with the OOM killer in every worker (CHANGELOG 37). A capacity
formula implicit in `ideal_m_seq`, which the loss harness calls on every run,
says n=136 at budget 1024 with L=16 is ten bits short of n before any loss
exists; that cell was queued for 200 seeds and ran for eleven hours, and its null
was then read as evidence against the loss relation and drove two further runs
(CHANGELOG 40). Both formulas were in this repository, in writing, when the runs
were sized. The cost of checking is four lines; the cost of not checking was a
day of compute and a wrong inference about the quantity under study.

Next, because it decided the most: **when a quantity cannot be
measured where it matters, change the axis rather than buying more of the
measurement.** Predicting L_min at n=257 is hopeless on the depth axis -- cost
grows as 2^p while the lever arm on the loss rate grows as ln(p), so 3,400 hours
of compute halves the remaining extrapolation. Raising the budget instead moves
the operating depth from p~51 to p~16, inside the measured range, and moves the
loss rate into a regime where its exact value stops mattering because it decays
toward zero rather than growing. The same prediction that spans a full level on
one axis spans half a level on the other. See FINDINGS 34 and 35.

Next: **instrument the mechanism before fitting anything to its outcome.** Solving here turns out to
satisfy an exact identity, `deficit = loss + carry_final - spare`, with a
maximum residual of 0.000. Before that was measured, the same question had
produced a fitted boundary with a threshold constant, two failed normalisations
of that threshold, and an independence convolution that compressed every
predicted rate toward the middle. All three were attempts to predict an outcome
whose components had not yet been measured. None survived; the identity needed
no parameters at all. `CHANGELOG.md` 26 records a related failure worth naming
separately: a hypothesis that scored 5 of 8 while resting on a quantity that was
identically zero, so it could not have discriminated anything.

And the first, which still catches people: the solve-rate curve is monotone in
budget but **not logistic** in
`log2(budget)`: measured local slopes of `logit(rate)` run 21 -> 4 -> 10 across
a single transition. Any straight-line fit across a wide span is therefore
misspecified and grid-biased. Using *more* points makes it worse, not better.
Local interpolation between an adjacent straddling pair on a fine grid is the
only estimator here that agrees with itself across grids.

Python 3.9+, standard library only.
