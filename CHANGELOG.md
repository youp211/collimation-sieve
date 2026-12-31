# Defect history

Kept deliberately. Every quantitative claim this project made and withdrew was
withdrawn because of one of these, and the sequence is the main evidence that
the instrument was checked rather than trusted.

## Simulator

1. **Floored bit accounting** — `t = floor(log2(product/budget))` computed per
   level discarded the fractional remainder. Only power-of-two budgets solved,
   which made the apparent time-memory invariant an artifact of that lattice.
   Found by sweeping non-power-of-two budgets and seeing solve rates of 0.000
   everywhere except 32. Fixed by carrying the remainder (`src/csieve2.py`).
2. **Non-atomic levels** — the modulus and carry were taken from the last pair
   in a level while pairs could clear different numbers of bits. Latent in the
   first version, hidden whenever every list sat exactly at budget. Produced a
   false variant difference at p ~ 0.00. Fixed by computing `t` once per level
   and asserting a uniform modulus (`src/sweep3.py`).
3. **Carry-unaware pairing** — the residue scheduler computed its bucketing
   mask from a `t` that ignored the carry, so it bucketed on a different bit
   count than was actually cleared.

## Analysis

4. **Saturating metric** — "bits cleared at fixed query count" ceilings at `n`
   and cannot resolve differences. Replaced with queries-to-solve, then with
   interpolated 50% crossings.
5. **IRLS divergence** — logistic fitting blew up under perfect separation
   (adjacent levels at rates 0.000 and 1.000). Replaced with clamped
   logit-space least squares.
6. **Global-fit extrapolation** — fitting across saturated levels flattened the
   slope and pushed the crossing outside the sampled range, producing estimates
   like `levels50 = 4.57` from data starting at level 6. Replaced with local
   interpolation.
7. **Fictitious standard errors** — where solve rate jumps 0 to 1 between
   adjacent grid points, the "interpolated" crossing is the interval midpoint
   and its small SE is meaningless. Now flagged and excluded.
8. **Hardcoded verdict text** — the budget-crossing report printed "constant =>
   tradeoff law holds" unconditionally, next to spreads of 0.26 to 0.56. Now
   computes direction and a z statistic from the data.
9. **SE unit mismatch** — `pair_crossing` exponentiated the crossing back to
   budget units but left its standard error in log2 units, understating it by a
   factor of `b50 * ln2` (about 12). This manufactured a spurious grid
   disagreement at |z| 7.4.
10. **Return-tuple mismatch** — `logistic_crossing` returns
    `(x50, se, saturated)` while `window_crossing` returns `(x50, se, n_points)`.
    Both were unpacked as `saturated`, so every windowed fit was marked
    saturated and silently dropped from the verdict.
11. **Windowed fit was a regression** — recommended as an improvement over the
    bracketing pair. On a grid-sensitivity test it is measurably worse: against
    a true crossing of 17.953, the fine-grid pair gives 17.951 and the
    seven-point window gives 18.498. The solve curve is not logistic, so extra
    points import model error. Superseded by `strict_crossing`, which refuses
    rather than fits.
12. **Scale-dependent grid criterion** — `strict_crossing` bounded the
    straddling pair by distance in `log2(budget)`. Adjacent integers span 0.138
    at b=10 but 0.078 at b=18, so it silently refused small-budget cells already
    at maximum resolution while accepting coarser grids at large budget. That
    exclusion is what produced the spurious `A = n`. Rebased on the rate gap
    between the pair (max 0.45), which is scale-free.
13. **Guards written for the global-fit era** — three in `analyze.py`, all
    surviving an estimator change that invalidated them. The budget-crossing
    section required >=3 budgets (`strict_crossing` needs only the straddling
    pair, so a deliberate two-point deep run was refused outright). The
    saturation flag was `informative < 3`, so any two-point run was marked
    saturated and dropped. And `window_crossing` was still being called first
    despite having been measured as a regression — the full scan read 18.73
    against the two-point slice's 17.98, which is exactly its +0.55 bias.
14. **Protocol defect: two-point deepening near an integer** — pass two was
    specified as "bracket the pass-1 estimate with adjacent integers", but when
    that estimate lands within its own SE of an integer, which pair brackets is
    uncertain. Budgets 17 and 18 both measured below 0.5 at depth and returned
    "0.5 not bracketed". Needs three points in that case.
15. **Claimed SE scaling** — asserted 1/sqrt(seeds) when specifying the deep
    pass. Measured 1.28x against a predicted 2.6x, because SE also depends on
    the local slope at the bracketing pair.

## Pattern

All fifteen share one cause: the analysis was grown by targeted string
replacement rather than read whole, so each estimator change left the guards
around it carrying the previous version's assumptions. Every defect was found
by running the thing and comparing against a reference, never by review.

## 16. Understated standard errors (found 2026-12-19)

The delta method propagates the binomial variance of the two bracketing
points but ignores that *which pair brackets* is itself random. When the
crossing sits near a grid point -- 18.06 beside 18 -- replicates bracket
with different pairs, and that selection variance never enters the formula.

Coverage study, 400 replicates per curve, nominal 0.95:

    logistic              0.887    mean bias -0.004    SE low by ~1.15x (see 18)
    kinked (as measured)  0.845    mean bias +0.048    SE low by ~1.38x (single 400-rep estimate)

Near-zero bias with sub-nominal coverage can only mean the quoted SE is too
small. Every SE reported before this entry is optimistic by roughly that
factor. budget50 = 18.06 +- 0.09 restates as 18.06 +- 0.11; the three-way
agreement survives (z 0.75 -> 0.60).

Found by analysis/test_estimators.py -- the first reference this project has
had. The fix is a bootstrap over the binomial draws, NOT an inflation factor:
a factor calibrated from the coverage study would pass the coverage test by
construction and teach us nothing.

Unlike 1-15 this was found by a gate rather than a targeted probe, which is
the point of having one.

## 17. Two framing errors in one session (2026-12-19)

**Sign flip.** The deferred-carry result was described as a sign reversal
between operating points. It is the boundary of a dead zone: deferred solved
0 of 1000 at budgets 13-15. A dead region adjacent to an improved one looks
like a reversal when read off a table by eye. Claude inherited this framing
and repeated it back before checking.

**Sweep design.** The fixed-L=8 n-sweep used a relative budget window of
n-7..n+4, assuming the transition scales with n. It does not -- it depends on
(n, L) jointly, because what matters is whether sum(t) can reach n in L
levels. At n=24 the window sat on the rising limb and deferred was infeasible
throughout, so the arm measured nothing. The two-stage locate-then-test
protocol had been established one step earlier and was skipped.

**Warm-up as waste.** The (0,0) prefix was called waste; it is necessary list
growth and removing it costs capacity (FINDINGS 9).

All three are the same error in different clothes: a pattern named before its
mechanism was instrumented. The mechanism test that settled it took eight
seconds and 48 cells, after roughly an hour spent on statistics that were
individually correct.

## 18. The working clone was shallow with no fetch refspec (2026-12-19)

Claude's container clone had `--depth=1` and no `remote.origin.fetch`, so
`origin/main` never existed locally and every `git fetch` was a silent no-op.
Consequences, none of them visible until a push was rejected:

- divergence from the remote went unnoticed until the user's own push failed
- `analysis/closedform.py` and `analysis/budgetterm.py` were authored on the
  user's machine and never entered the repo: the `git add` for them no-opped
  in the container behind a `2>/dev/null`, so the strongest result in the
  project rested for several hours on scripts that existed on one laptop
- the user's accidental commit is what surfaced it

Fixed by setting the refspec and `--unshallow`. The lesson matches 1-17: the
failure was invisible because nothing checked, and a suppressed error stream
hid the one signal there was.

## 19. The tracer reimplemented the thing it was tracing (2026-12-19)

`analysis/trace.py` imported only `level_t` and carried its own inline copy of
the collimation logic. So `bench/benchmark.py`, which traces through it, was
pinning the tracer's private copy rather than `src/sieve_modes.py`.

Three real perturbations of the production collimate -- removing the bucket
size-weighting, an off-by-one in the interval range, masking an extra bit --
all reported "byte-identical behaviour". The harness built to catch behaviour
changes was structurally blind to them.

Fixed by deleting the duplicate: `collimate` now takes an optional `stats` dict
and reports its own bucket counts, so there is one code path. Re-recording the
golden file produced identical traces, which means the two copies had agreed --
luck, not design.

Same shape as 18: a second implementation nobody was comparing.

## 20. The deficit estimator failed calibration and was gated (2026-12-19)

Replacing max-over-seeds (a biased estimator of a supremum with no stopping
rule) with extrapolation of the deficit tail. Calibration:

    n=36 L=12 b=18   estimated 2.7e-02   truth 1.56e-02    1.7x high   PASS
    n=32 L=8  b=64   estimated 4.0e-02   truth <7.5e-04   >53x high    FAIL

Cell B had 0 solves in 4,000 brute-force trials and the estimator claimed "25
seeds for a success". The difference: cell A had d=1 observed; cell B's lowest
deficit was 2, so its extrapolation crossed two steps from an innermost ratio of
1.14x -- a nearly flat tail, which reads as reachable when there is a hard edge
above 0.

The first version was worse still: averaging ratios across the whole tail
included the rising part (the distribution is humped, mode near d=2) and
over-predicted by 16x.

Extrapolation is now REFUSED unless d=1 is observed, which is close to the case
where it was not needed. Otherwise the rule-of-three bound is reported: no
model, no fitted constant, no assumption about tail shape.

Worse than the estimator it replaced, because it was confidently wrong rather
than merely slow.

## 21. Three exact optimisations, verified by the benchmark (2026-12-19)

1.35x to 1.56x faster with the golden traces byte-identical:

- `% M` -> `& (M-1)`, valid because every modulus in both modes is a power of
  two -- verified across both modes and two configurations, not assumed
- the bucket key was a lambda costing a Python call per element (7.1% of
  runtime by profile); inlined, and `// S` became `>> log2(S)`
- for arity 2 the tensor and the bucketing are fused, so the m^2 intermediate
  list is never built

Element order within buckets and key insertion order are preserved, so
`rng.choices` and `rng.sample` draw exactly as before. The benchmark staying
green is the proof the change is exact rather than plausible.

Not applied: choosing a bucket with probability proportional to its size is
identical to picking a uniform element and taking its bucket, O(1) instead of
building cumulative weights. It changes RNG consumption, so it needs a
distribution test and a deliberate re-baseline -- a different kind of change,
not mixed into a batch labelled exact.

`remote/dst_run.py` carries its own copy of the simulator by design (one file,
no dependencies). Verified behaviourally identical to the production module:
zero mismatches on (solved, sum_t) across 240 trials, six cells, both modes,
both carry rules, arities 2 and 3.

## 22. The interrupt path discarded the result it was interrupting (2026-12-19)

`remote/dst_run.py` installed a SIGINT handler in the parent only. Ctrl-C
reaches pool workers too, since they share the process group, so `p.map` raised
and propagated out of the `with Pool(...)` block before the CSV row was
written. The L=15 run at n=72 -- 3,600 seeds, 0 solves, ceiling frozen at 67 --
survived only in the log, and the teardown emitted one BrokenPipeError
traceback per worker: 950 lines for 28 workers.

Fixed: workers install SIG_IGN for SIGINT so the parent handles it alone, and
the batch loop catches KeyboardInterrupt, abandons the in-flight batch and
breaks so the completed portion is recorded. Verified: zero traceback lines and
a persisted row (`800 seeds, 0 solves, best 41, status=interrupted`).

The defect only appears on interrupt, which is exactly the path that was never
exercised before being relied on.

## 23. The distribution test's threshold was hair-trigger (2026-12-19)

`mask_fast` reorders RNG consumption, so `bench/benchmark.py` is silent on it
and a distributional test was needed. The first version compared total-variation
distance between modes against 3x a single same-mode estimate of the same
distance. That threshold collapses wherever the schedule is near-deterministic:
at high budget two mask samples agree almost exactly, the "floor" goes toward
zero, and any multiple of it goes with it.

It flagged n=24 b=22 L=9 at TV 0.0044 against a floor of 0.0013. Five
independent mask arms gave same-mode distances of 0.0003, 0.0011, 0.0011,
0.0017, 0.0018, 0.0020, 0.0020, 0.0023, 0.0031, 0.0034 -- and three mask_fast
arms gave 0.0014, 0.0038, 0.0051. The flagged value is unremarkable against that
spread. The threshold was the defect, not the mode.

Replaced with a two-sample chi-square on the per-level t distribution, run with
three arms per cell: the claim (mask vs mask_fast), a control (mask vs mask,
null true by construction), and a canary (mask vs a deliberately wrong bucket
rule that draws uniformly over keys instead of weighted by size). The run fails
if the claim fires OR if the canary does not.

The canary is the point. CHANGELOG 15 recorded two "BENCHMARK OK" lines that
certified nothing because the perturbations they were meant to catch had
silently never applied. A test that cannot demonstrate its own sensitivity
proves nothing by passing. Measured: claim p 0.770-0.984 across five cells,
control p 0.523-0.998, canary p 5.9e-38 to 5.9e-84.

## 24. The memory claim was measured at the wrong scope (2026-12-19)

Reported as "32x less memory per collimation, the difference between fitting in
64 GB and not". The first half is measured and correct (185.5 KiB -> 5.7 KiB at
n=72, m=64, t=6). The second half does not follow: whole-trial peak improves
only 1.1x to 1.6x, and the ratio shrinks as n grows. The bucket dict is the peak
inside one collimation, not the peak of a run.

Per-level instrumentation put the real peak at the level where the budget cap
first binds while the pool is still wide -- level 3 of 13 in the measured case,
5.18 MiB against 899 KiB for the leaf pool. See FINDINGS 23.

## 25. The first peak-memory formula was wrong in a way that looked right
    (2026-12-19)

Proposed `peak = budget * 2^(L-k)` with `k = min j such that 2^(2^j) > budget`,
checked against one cell (budget 128, L 13) where it was exact, and stated as a
law. Across budgets 16 to 512 it fails by exactly 2x at 16 and 256 while
remaining exact at 32 and 128 -- the agreement at 128 was a coincidence of that
budget, not evidence.

`k` was defined as the first capped level, but the peak can sit at the last
UNCAPPED level instead, depending on whether squaring or halving dominates at
the crossing. Corrected to `max over j of 2^(L-j) * min(2^(2^j), budget)`,
which is exact in 15 of 18 cells and a tight upper bound in the rest.

Checking a closed form against the single cell that motivated it is not a test.

## 26. A hypothesis that could not have been wrong (2026-12-19)

Tested "L_min = ideal levels, +1 only when the ideal schedule has zero
bit-slack" against eight measured points and scored 5/8, reading it as a near
miss worth refining.

It was not a near miss. `level_t` caps `t` at `M.bit_length() - 1`, so the
best-case `sum_t` at the first depth that reaches n bits is exactly n at every
n. The bit-slack the hypothesis turned on is identically zero by construction.
The predictor reduced to "ideal + 1 always", which is the hypothesis it was
meant to improve on, and it scored identically because it WAS that hypothesis.

Printing the quantity being tested is what exposed it: a column of +0 at every
row. A discriminator that takes one value across the whole sample discriminates
nothing, however plausible the score it produces.

## 27. Scale-curve points were declared from 64 seeds by max-over-seeds
    (2026-12-19)

`analysis/scalecurve.py` takes L_min as the first depth at which any of 64 seeds
solves. That is max-over-seeds with no confidence attached -- the estimator
replaced for the ceiling work in FINDINGS 14, still in place here -- and 64
seeds are blind to rates below roughly 4.7e-2, the band the curve's own
transitions live in.

Re-measurement vindicated every point: solve rates at L = ideal are either 0.47
to 1.00 or below 1e-3, with nothing between, so 64 seeds separated them. The
points were right; the method could not have known that.

Added `analysis/sensitivity.py`, which records the seed count and seed base with
every row, and re-measured all eight cells. Fixed sensitivity is now on record
rather than reconstructable.

## 28. remote/dst_run.py was outside version control (2026-12-19)

The runner that produced every n=72 figure in `results/` lived in
`~/math/remote/`, one directory above the repository, and was never committed.
Results recorded in the repository were not reproducible from the repository.
Copied to `remote/`, verified byte-identical to the copy that ran.

The n=72 L=15 row now carries 3,600 seeds (bound 8.33e-04), replacing an
800-seed interrupted row and a 600-seed re-run. `results/README.md` records that
the row was transcribed from the dst console rather than copied from dst's own
CSV, and gives the scp command to replace it with the authoritative file.

## 29. The scale-curve threshold was presented as a model parameter (2026-12-19)

FINDINGS 25 reported `L_min = ideal(n)` or `ideal(n) + 1` on a threshold near
0.37 as a one-parameter model against a two-parameter fit, without checking how
the threshold quantity behaves as n grows.

It is bounded. `spare = (2 - n) mod 6` exactly (verified n=16 to 512), while
productive levels grow like n/6, so spare per level falls monotonically to zero
and the threshold is crossed once and never recrossed. For all n >= 80 the rule
is `L_min = ideal(n) + 1` with no parameter at all, and the threshold only
separates n = 16, 24, 40.

Also corrected the normalization: counting full-rate levels rather than all
productive levels widens the class gap from 1.21x to 1.38x on the same points.
Both give identical predictions through n=257, so the choice affects confidence
in the threshold, not any prediction.

## 30. The cliff was a budget-64 artefact (2026-12-19)

FINDINGS 25 reported solve rates at L = ideal as either 0.47-1.00 or below 1e-3,
"four orders apart with no measured point between", and built both the threshold
and the argument that 64 seeds had been sufficient on that gap.

The gap is specific to budget 64. At budget 128, n=48 L=10 solves at 0.020 --
inside the supposed empty band -- and the 2.33 threshold predicts it does not
solve. The threshold is too strict there, and the dichotomy that justified cheap
classification does not hold at that budget.

Consequence: the sensitivity argument in CHANGELOG 27 is narrower than written.
It establishes that the budget-64 points were safe, not that max-over-64-seeds
is safe in general. At budget 128 the method would have classified n=48 L=10 by
coin flip (P(0 solves in 64 | rate 0.02) = 0.274).

The arithmetic results are untouched: `spare = (c - n) mod log2(budget)` with
`c` derived, spare bounded, and `L_min = ideal(n) + 1` asymptotically at every
budget. Only the classifier and the claimed ease of classification are affected.

## 31. Loss was measured against the wrong baseline (2026-12-19)

The per-level shortfall was measured as `2*log2(budget/m)`, charging every
capped level for the gap between its survivor count and the full budget. But the
ideal schedule's own `m` at the first capped level is 16, not the budget -- that
is the `0, 0, 2` prefix that sets the cadence. So every run was charged a
constant 4 bits for the ideal schedule's own design.

Mean total loss 6.79 bits against a mean deficit of 0.46 bits, a 15x gap, of
which 4 bits was the baseline. Re-measured against the ideal schedule's per-level
`m`, mean loss at n=40 b=64 L=10 falls from 6.788 to 2.788.

With the baseline fixed, the accounting closes exactly:
`deficit = loss + carry_final - spare`, max residual 0.000 over 250 seeds in each
of four cells. See FINDINGS 26.

Two further errors fall out of the same fix. The independence convolution of
per-level losses was wrong because `loss` and `carry_final` are anti-correlated
(-0.38 to -0.88), so the sum is much more concentrated than independence
predicts, and the model compressed every rate toward the middle. And the ratio
loss/deficit was reported per cell as if it were a conversion factor (5.97, 9.69,
0.54, 1.29, 36.64); it is not, because deficit is censored at zero for runs that
solve, so the ratio diverges exactly where the cell is easy.

## 32. A bounded quantity was generalised into an asymptotic law (2026-12-19)

FINDINGS 25a reported `L_min = ideal(n) + 1` for all n >= 80 with no free
parameter, on the grounds that spare per level falls to zero as n grows. The
discriminating cell, n=80 at budget 64, was measured on dst at 600 seeds:
L=17 gives 0 solves with best sum_t 77/80, L=18 solves at 0.562. L_min is
ideal + 2, so the rule fails where it was claimed to be parameter-free.

The mistake is structural rather than arithmetic. `spare` is bounded in
0..log2(budget)-1 by construction; total loss is about 0.9 bits per level and
grows linearly with depth. The derivation treated spare as the quantity
absorbing shortfall, which holds while loss is a few bits and fails once loss
exceeds the bound. Spare governs small n; loss governs the asymptotics.

Measured slope across n = 16 to 80 is 0.1875 levels per bit, i.e. 5.333 realised
bits per level against 6.000 ideal. `floor(3n/16)+3` therefore has a derivable
slope, `n / (log2(budget) - net loss per level)`, and was never two arbitrary
parameters -- the fit encoded the quantity the derivation omitted.

Three claims in FINDINGS 25a are withdrawn: the asymptotic +1 rule, its
budget-independence, and the framing of the threshold as a one-parameter model
beating a two-parameter fit. The threshold's local predictions stand, including
the confirmed positive at n=72 L=14 budget 128 (0.805).

## 33. The lambda growth fit compared schedules, not depths (2026-12-19)

FINDINGS 27 fitted lambda against productive level count across six cells,
got 0.0487*L, and concluded total loss is quadratic in depth -- which implies a
ceiling on n at fixed budget.

The per-level profile shows the fit is confounded. Loss at level 3 is 1.28 bits
at n=40 and 0.29 bits at n=24, so each cell has its own schedule and comparing
lambda across cells mixes the depth effect with the schedule effect. Within a
single run the lossy-level envelope DECLINES with depth (1.28, 0.75, 0.47,
0.23), which points toward lambda saturating rather than growing.

The quadratic, its discriminant, and the predicted wall at n ~ 187 are
therefore unsupported pending a profile at depth. The L_min predictions it
produced were accurate to within 0.8 levels across nine points, so the form may
still be right; the evidence offered for it was not.

Instrument added rather than another fit: `dst_cells.py --loss` records loss by
level index. The aggregate hid the alternation entirely.

## 34. Each form was extended past its range, then the extension's failure was
    recorded as a defect in the form (2026-12-19)

A pattern across FINDINGS 25 through 28 rather than a single error.

The spare threshold classified eight cells correctly and was reported as a
one-parameter model beating a two-parameter fit. The quadratic predicted L_min
to within 0.8 levels at nine points including n=80. The Poisson form gives the
solve rate to within 0.03 wherever the mean deficit is under about 1 bit. Every
one of those is a real result over a measurable range.

Each was then extended -- the threshold to all n, the quadratic's mechanism to
all depths, the cheap-classification argument to all budgets -- and each
extension failed. The failures were logged as defects in the ideas, which
understates what held and overstates what broke. FINDINGS 29 restates them as a
regime map with the dispersion gate deciding which applies, and the gate is
measurable from the same seeds that measure the rate.

The substantive corrections stand: the asymptotic +1 rule is false (CHANGELOG
32), the lambda-growth evidence is confounded (CHANGELOG 33), and cheap
classification is budget-64-specific (CHANGELOG 30). What changes is the
framing of what those corrections cost.

## 35. Every L_min in the project was measured under one carry policy
    (2026-12-20)

`analysis/scalecurve.py` hardcodes `deferred`, and `remote/dst_cells.py`
defaults to it, so the scale curve, the n=72 bounds and the n=80 discriminating
cells are all L_min under deferred carry. No comparison against greedy was run
at any of them.

Deferred then lost by 26x at n=48 b=128 L=10, 0.0232 against 0.6092 over 4,000
seeds each. A policy difference of that size invalidates any cell recorded as
unsolvable on deferred evidence alone, including n=80 L=17 (0 of 600) and
n=72 L=15 (0 of 3,600).

FINDINGS 29's dispersion gate took that same cell as its main evidence and is
reduced from a classification of cells to a description of distributions.

Not yet known whether the curve moves: n=32 b=64 L=8 resists greedy as well
(0 of 2,000, minimum deficit 1). The decisive cell is n=80 L=17.

RESOLVED 2026-12-20: n=80 L=17 gives 0 of 600 under greedy and under adaptive
theta=+4, best sum_t 78/80 against deferred's 77/80. L_min(80) = 18 under both
policies, so the curve does not move at that n and the CHANGELOG 32 refutation
stands. The policy difference remains real at n=48 b=128 (26x) but changes the
rate within a level rather than which level is first to solve. The lineage is
still deferred-only and verified against greedy at one n.

## 36. Three explanations offered for the same offset, two refuted (2026-12-20)

The one-level offset between the mechanism's predicted L_min and the measured
value was explained three times in one sitting.

First as a constant, from deficit censoring: the mean trajectory reaching n
leaves half the runs short, margin is needed, margin is sub-level, levels are
indivisible, so the correction is exactly one. Refuted by the margin table --
two of nine cells need no correction at all, so it is not constant.

Then as conditional on margin at the root, which separates the classes cleanly
and gives 9/9. That part holds, as a fit.

Then as the dispersion gate of FINDINGS 29, on the theory that the extra level
drops the mean deficit below it. Refuted: predicted mean deficit at the root
overlaps completely between the two classes, 0.00-9.82 against 0.64-6.96. The
quantity was also built wrong -- `f(p)` already subtracts loss and carry, so
adding spare double-counts and the result is zero at the root by construction,
which is the CHANGELOG 26 error again.

What stands is the margin rule as an empirical correction with no derivation.
Recorded as such. The pattern worth naming is not any one of these: it is
treating each successive fit as the explanation rather than as one update to
the signal, which is what produced three stories for one offset.

## 37. A predicted OOM was run anyway (2026-12-20)

FINDINGS 23 gives peak live elements as
`max over j of 2^(L-j) * min(2^(2^j), budget)`, measured and exact in 15 of 18
cells. A loss profile at n=108 L=23 with `--procs 27` needs 67 GiB by that
formula against 64 GB of RAM, and was queued without the formula being applied.
It died with BrokenPipeError in every worker, which is the OOM killer taking the
parent.

The formula was derived in this project, recorded in this document, and not
consulted when sizing the run that it predicts the failure of.

n=98 L=21 did not print either, at a nominal 17 GiB for 27 workers, so 40 B per
element underestimates real usage: it counts pool elements and not the
per-collimation bucket dict or Python object overhead.

`remote/dst_cells.py` should refuse a cell whose predicted peak times the
process count exceeds available memory. Not yet implemented.

## 38. A better estimate inside a wrong decision rule (2026-12-20)

`carry_mode="adaptive"` computes `slack = levels_left * per - bits_remaining -
theta`, where `per = floor(log2 budget)`. The first term assumes every remaining
level delivers `per` bits with no loss. Lambda is measured, so the honest
capacity is `levels_left * (per - lambda)`: the correction is `levels_left *
lambda`, which scales with levels remaining rather than being one constant.
`carry_mode="gradient"` implements that, with lambda supplied by `--lam`.

It is a strictly better estimate of slack and it loses. At n=28 budget=16 L=11,
800 paired seeds, the cell where `lambda/per` is largest at 0.135 and therefore
the most favourable cell the measured lambda values offer:

| policy | rate | +/- |
| --- | --- | --- |
| deferred | 0.580 | |
| gradient (lam=0.0689) | 0.655 | |
| adaptive (theta=0) | 0.655 | |
| gradient (lam=0.5399) | 0.6525 | 0.0168 |
| greedy | 0.7600 | 0.0151 |

greedy - gradient = +0.1075 +/- 0.0226, a 4.8 SE gap. Confirmed at the other two
cells of the same family against gradient at 4,000 seeds: L=10 gradient 0.0650,
L=12 gradient 0.8900, with greedy ahead at both.

**Every policy that ever defers loses to the one that never does.** The ordering
is monotone in how often the policy banks the carry. Replacing the optimistic
capacity term with the measured one moved gradient from adaptive's 0.655 to
0.6525 -- no improvement -- because the quantity being estimated is not what
costs. What costs is the `slack > 0 -> consider deferring` branch itself, and a
more accurate slack makes that branch fire more correctly, not less often.

The defect is the inference, not the code: a term in the rule was known to be
wrong, was corrected, and the correction was expected to help on that basis
alone. No measurement supported the step from "this term is inaccurate" to
"fixing it improves the outcome". The policy ranking at this cell was already
measured and already said that deferring loses.

Two correctness properties do hold, and were checked: gradient reduces exactly
to adaptive as lambda -> 0 (131/200 identical at lam=0.0689), and the mode is
recorded as `gradient:<lam>` so the resume key separates lambda values -- the
same key collision that was fixed once for `--theta` and recurred here.

Scope: budget 16 only, n=28 only, arity 2, mask. The result is not claimed at
large n or large budget, where lambda is not yet measured. If lambda at n=136
really is near 1.43 against per=10, `lambda/per` there is 0.143 -- above this
cell's 0.135 -- and the comparison is worth repeating rather than assumed to
carry.

## 39. The seed-count argument assumes the gap it relies on (2026-12-20)

`remote/dst_cells.py`'s module docstring justifies classifying cells at a few
hundred seeds: measured rates at L = ideal are "either 0.47-1.00 or below 1e-3,
with nothing between", so "seeing zero solves at a true rate of 0.4 has
probability 1e-44 at 200 seeds."

The arithmetic is right and the premise is false. At n=28 budget=16 L=10, 1,500
seeds:

| policy | solves | rate |
| --- | --- | --- |
| deferred | 18/1500 | 0.0120 +/- 0.0028 |
| greedy | 103/1500 | 0.0687 +/- 0.0065 |
| gradient (lam=0.5399) | 260/4000 | 0.0650 +/- 0.0039 |

All three sit inside the band claimed to be empty: 12 to 69 times above 1e-3 and
far below 0.47. This is the second budget at which the band is populated --
CHANGELOG 30 found n=48 budget=128 L=10 at 0.020 after the cliff was declared
budget-64-specific.

The argument is circular. The relevant failure is not missing a rate of 0.4, it
is missing a rate of 0.012, and `(1-0.012)^200 = 0.089`: a cell in this band
reads as zero solves about one time in eleven at 200 seeds, and about three
times in ten at 100. The 1e-44 figure is computed at a rate the band's inhabitants
do not have, so it bounds nothing about them. Low seed counts are safe only
where the gap holds, and the gap is what they were used to establish.

This also explains a wrong statement made while measuring it: deferred at this
cell was read as 0.000 from 0/100 seeds and described as failing outright where
greedy solves. At a true rate of 0.0120 that observation has probability 0.30.
The conclusion drawn from it -- that L_min is policy-dependent at this cell --
was wrong; L_min is 10 under both, with greedy 5.7x the rate.

What is NOT affected: cells measured at 600+ seeds, and the 0/600 results at
n=80, which bound the true rate under 0.005 and remain decisive. What IS
affected: any cell classified at 200 seeds or fewer whose true rate could lie
between 1e-3 and 0.05. The docstring's claim should be narrowed to the seed
counts that support it, and `--seeds 200` should not be used to call a cell
unsolvable.

Standing items 35 (every L_min measured under deferred) and 30 (the cliff is
budget-specific) are both downstream of the same habit: a classification taken
as structural when it was a summary of where measurements had been taken.

## 40. A structural shortfall was charged to the loss relation (2026-12-20)

The frontier run tested n=136 at budget 1024 with L=16 and got 0/200 with best
sum_t 120/136. That was read as evidence against the predictor, and the deficit
was converted into an implied lambda of 1.43 or more at p=14 -- three to seven
times what any additive or multiplicative reading of the measured lambda gives.
A budget-1024 lambda rising with n, against small-n measurements showing it
falling with budget, was then treated as the open puzzle and drove two further
runs.

The schedule's loss-free capacity at budget 1024 with L=16 is 126 bits. n is 136.
**The cell is ten bits short before any loss exists**, so its null says nothing
about lambda, and no lambda would have made it solve. Capacity reaches 136 at
L=17 and 146 at L=18.

The measured profile confirms it: n=136 L=17 budget 1024 gives lambda 0.1849 over
14 productive levels, total loss 2.59 bits. The inferred 1.43 was wrong by nearly
eightfold. Lambda does not rise with n at high budget.

The arithmetic needed was four lines and existed implicitly in `ideal_m_seq`,
which `remote/dst_cells.py` already calls on every loss run. It was not applied
when choosing the cell, and the resulting gap was attributed to the quantity
under study rather than to the choice of cell -- the same shape as CHANGELOG 37,
where a memory formula derived in this project was not consulted before queueing
the run it predicts the failure of.

Downstream: FINDINGS' closing claim that the frontier cell is the terminal
evidence piece is amended, since the cell that was run is not that cell. The
replacement is n=136 at budget 1024 L=18. At 27 procs it needs about 45 hours
for 200 seeds and about 7 for 30, and 30 suffices if the rate is as high as the
margin suggests.

What came out of it is in FINDINGS 39: capacity arithmetic reproduces all nine
measured L_min at budget 64 and 8 of 9 cells elsewhere, with none of
`predict.py`'s four budget-64 constants. The defect produced a simplification,
which does not make the inference less wrong.

## 41. A shape was called depth-invariant from cells all on one side of a
## saturation (2026-12-20)

FINDINGS 30 concluded that the loss profile is "one subsystem stretched over the
available depth, not a new regime at depth," from three cells at L = 15, 16 and
18 whose normalised envelopes collapse to a mean spread of 0.103 bits. The
collapse is real. The conclusion drawn from it is not.

All three cells sit past a saturation. Measuring budget 64 at L = 6, 7, 9, 10
and 12 gives first-lossy-level losses of 0.132, 0.302, 0.882, 1.222 and 1.860
against the 2.000 that holds from L=15 on. The quantity rises monotonically and
pins at a ceiling the budget sets. Three samples taken above the ceiling cannot
distinguish a constant from a saturating function, and the same note recorded
"level 3 is exactly 2.0000 in all three cells" as evidence of invariance when it
was evidence of saturation.

The alternation was generalised the same way. At L=6 and 7 the off-parity levels
carry 0.278 and 0.341; by L=12 they are 0.0006 to 0.0109. The clean alternation
is a deep-cell property.

Cost: the two-subsystem decomposition built on this treated the first term as a
per-budget constant. It is not -- budget 256 gives 0.4523 at L=9 and 1.0064 at
L=13 -- and a total-loss form using it overshot every measured total by +0.15 to
+0.46, one-sided, before the shallow cells were run.

The shallow cells cost 21 seconds on four cores. The deep cells they correct
cost 528 seconds on 27. Nothing prevented running them first except that the
question was framed as "does the shape hold deeper" rather than "where does it
start."

## 42. The loss metric hardcoded arity 2 (2026-12-21)

`remote/dst_cells.py` measured per-level loss as
`2 * (log2(ideal_m) - log2(observed_m))`. The factor is the arity, not 2.
`level_t` takes `want = log2(m**arity / budget) = arity*log2(m) - log2(budget)`,
so a shortfall of `delta` in `log2(m)` costs `arity * delta` bits.

Identical at arity 2, so **every profile measured before this stands** -- all of
them were arity 2. The one affected measurement is the arity-3 cell run on
2026-12-21, which under-reported by 3/2: lambda 0.5039 should be 0.7559 and
total loss 2.52 should be 3.78.

The correction strengthens rather than weakens the arity finding. Net gain per
level goes 5.815 at arity 2 to 11.244 at arity 3, still close to double, and the
corrected lambda ratio is 4.092 where `(r-1)^2` predicts 4.000.

What that curve implies, if it holds: `net = (r-1)*log2(b) - lambda_2*(r-1)^2`
is quadratic in `(r-1)` with an interior maximum at `r-1 = log2(b)/(2*lambda_2)`,
which is r = 17, 29 and 74 at budgets 64, 256 and 1024. Lambda therefore does not
limit arity anywhere reachable; the `b^r` enumeration in `collimate` does, at
1.1e12 elements per merge for arity 4 at budget 1024.

It rests on two points and one free parameter with no residual, which is the
failure mode of CHANGELOG 26 and 33. Arity 4 at budget 64 is 16.8M elements per
merge and gives the third point; queued as proof.sh stage `arity4`.

The defect is narrow and the habit is not: a constant was written where the
equation has a parameter, in an instrument whose whole purpose is measuring that
equation. It went unnoticed because every run until now used the value that makes
the constant correct.

## 43. RETRACTED. The loss profile does not understate; the comparison was
## mistyped (2026-12-21, retracted same day)

**This entry was wrong.** `capacity - sum_t` is not the bits lost to loss: it
equals `loss + carry`, exactly, residual 0.000 over four cells at two reserve
sizes. The identity follows from `deficit = loss + carry - spare` plus
`spare = capacity - n`, and from `t` being clamped once `M` reaches 1, so a
solving run has `sum_t = n` exactly.

The 1.57 to 1.83x "understatement" was the mean carry: 1.716, 3.602, 1.240 and
1.509 at the four cells, which reproduces every ratio. The profile instrument is
correct. The defect was comparing it against a quantity of a different type --
the same error this entry accused the instrument of making.

What it cost: FINDINGS 39, 41 and RESULTS result 6 were all amended to say the
rule's margins are thinner than stated. They are not. Those amendments are
withdrawn below.

The original entry follows, kept because the reasoning in it is the error worth
reading.

### Original entry, incorrect

`remote/dst_cells.py --loss` measures per-level loss as
`arity * (log2(ideal_m) - log2(observed_m))`: the shortfall in SURVIVORS. The
depth rule compares `capacity(L) - n` against that figure. They are not the same
quantity.

`t = floor(want + carry)` discards a fraction at every level. The carry banks it
and spends it when it reaches a whole unit, but it does not recover all of it, and
what is never recovered is bits not cleared -- invisible to a metric that looks
only at survivor counts.

Measured, deferred carry, budget 64:

| cell | capacity | mean sum_t | bits lost | profile | ratio |
| --- | --- | --- | --- | --- | --- |
| n=40 L=10 | 44 | 39.45 | 4.55 | 2.77 | 1.64 |
| n=48 L=12 | 56 | 48.00 | 8.00 | 4.37 | 1.83 |
| n=64 L=15 | 74 | 63.95 | 10.05 | 6.41 | 1.57 |

One-sided in all three, by 1.57 to 1.83.

It surfaced at n=136 L=17 budget 1024, where capacity is 136 and the best sum_t
over 60 seeds is 130. The best of 60 lost 6 bits where the profile's mean is
2.59; the best should lose LESS than the mean, not more than twice it. Over 14
productive levels, a floor discarding half a bit each and a carry recovering half
of that accounts for the gap.

Consequence. Every L_min the capacity rule gets right, it gets right with a loss
term low by about 1.7x. The nine-of-nine at budget 64 and the eight-of-nine
elsewhere are therefore partly compensation: the rule's threshold is crossed at
the right L while the quantity crossing it is wrong. FINDINGS 41's L=17 verdict
is unaffected (zero spare fails on any positive loss) and so is L=18 (spare 10
exceeds a corrected 4.4), but every margin stated in FINDINGS 39 and RESULTS
result 6 is thinner than written.

The fix is not a multiplier. `deficit = loss + carry - spare` is exact with
residual 0.000 (FINDINGS 26), so the identity already accounts for the carry --
the profile instrument does not, and the rule consumes the profile. Either the
instrument should measure `capacity - sum_t` directly, or the rule should take
its loss from the identity. Not yet done.

## 44. --sweep silently ignored the mode flags (2026-12-21)

`main()` dispatched `--sweep` to `_run_cells` unconditionally, before the
`--loss` and `--deficit` checks. A swept `--loss` or `--deficit` run therefore
measured solve rates instead, with no error and no sign in the output beyond the
wrong columns.

Fixed: the sweep now dispatches to the runner the flags ask for.

Third time a flag combination has silently measured the wrong thing in this file
-- after the resume key omitting the carry policy, and the arity hardcoded in the
loss metric. The pattern is a dispatch or key that was written when the file had
one mode and not revisited when it gained others.

## 45. A policy was written before its branch condition was checked (2026-12-21)

`carry_mode="absorb"` was added to target loss-carry coupling directly, deferring
only when no loss had just been taken: `m >= budget` as the no-loss test, since
`m = min(len(v))` and the steady-state ideal is the budget.

It is byte-identical to greedy on every measured column -- rate, correlation,
Fano and mean loss, to three decimals, under both collimation rules. `m` reaches
the budget only before the cap first binds, and at those levels `want` is zero or
the product is under the budget, so the deferral clause cannot fire regardless.
From the binding level onward the branch is greedy by construction.

Two lines of arithmetic on the branch condition would have shown this before any
seeds were spent. It is the same shape as CHANGELOG 26 -- a hypothesis whose
discriminating quantity was identically inert -- and the same shape as the
gradient in CHANGELOG 38, where a policy was built on the expectation that a
better estimate must help.

The mode is kept, documented as reducing to greedy, because the fact that greedy
already maximises absorption in this family is the result (FINDINGS 42).

## 46. The phase diagnosis was right about the symptom and wrong about the cure (2026-12-21)

The parity-gated composition (FINDINGS 44) landed the totals at RMS 0.268 bits
while its per-level profile sat at 0.979, with its heavy levels on even indices
against the measured odd ones. The diagnosis was an off-by-one: `_loss_one`
records `m = min(len(v) for v in pool)` as the *input* to each level, so a
shortfall created at level j is logged at j+1, while the composition charges it
at j.

That reading was stated with more confidence than it earned, and the repair
failed. Flipping the gate's start bit and relabelling each level's loss to j+1
left per-level RMS at 0.981 and the heavy levels still on 4, 6, 8, 10, 12, 14
against the measured 3, 5, 7, 9, 11, 13, 15. Refitting `DUTY` under the shifted
phase moved it from 0.1267 to 0.2112 and blurred the contrast rather than
aligning it.

The gate's beat is not a free phase. It is locked to which levels have a product
above the budget, and that sequence follows from the dynamics. A one-line change
could not move it, and the off-by-one -- which is real in the instrument -- is
not what misaligns the profile. A pure index shift also cannot explain a 1.7x
total, which was visible before the attempt.

This is the fourth mechanism prediction in this line of work to be stated ahead
of the measurement and refuted by it (CHANGELOG 33, 38, 45). The pattern is
specific: a shape is read off one summary, a cause is named for it, and the fix
is written before the cause is tested against a second summary. Here the second
summary -- the per-level profile -- was already in hand and would have shown that
no shift aligns an alternation whose period matches but whose peaks do not.

The gate is kept, documented in `predict.py` as an envelope fit and not a
mechanism, because what it does -- extrapolate total loss across budgets on one
parameter where lambda needs two and still fails -- is the result.

## 47. The coverage gate was testing a quantity nothing quotes (2026-12-22)

`analysis/test_estimators.py` had reported two failures since entry 16:
coverage 0.887 and 0.845 against nominal 0.95. The failure was honest --
`point +- 1.96 SE` really does not cover -- but section 15 had already
established why, and had already moved the project's own reporting to
percentile intervals (`analysis/remeasure.py`, and `regress.py`'s
`percentile-coverage` gate). The gate went on failing for two sessions against
a quantity nothing quotes any more. Nothing was wrong with the number it
printed; it was aimed at the wrong estimator.

Reproduced first, on an independent RNG stream, 4,000 replicates per curve:

    logistic              0.900    mean bias -0.003    mean SE / rms 0.98
    kinked (as measured)  0.844    mean bias +0.047    mean SE / rms 0.82

which confirms section 15 against entry 16: on a correctly specified curve the
SE magnitude was never the defect. The mechanism, measured rather than argued:

- **62%** of the error variance on the logistic curve is BETWEEN bracketing
  pairs, not within one. Each pair carries its own conditional offset -- -0.119
  for 17-18 and +0.047 for 18-19 -- which is interpolation bias, not noise, and
  the delta formula describes only the within-pair binomial part.
- **corr(|error|, quoted SE) = -0.53**, on both curves. The SE is computed from
  the chosen pair's own counts, so it is smallest exactly where the bracket
  lands worst. No scale factor repairs an interval anti-correlated with the
  error it has to cover, which is why none of them did.

Entry 16's "SE low by ~1.15x" and "~1.38x" are recoverable as the k for which
`|err| <= k*SE` covers 0.95: measured k = 2.40 and 2.70, which are 1.23x and
1.38x times 1.96. They were coverage-calibrated factors reported as SD ratios.
The measured SD ratios are 1.03 and 1.24. So the restatement of
`budget50 = 18.06 +- 0.09` as `+- 0.11` applied exactly the inflation factor
entry 16 itself ruled out in the sentence that prescribed the bootstrap.

### Four further defects in the same file, each found by running it

a. `sys.path.insert(0, "/home/claude/analysis")` hardcoded one container's
   path. Dead rather than fatal -- Python puts the script's own directory on
   `sys.path` anyway -- but it sits AHEAD of that directory, so anywhere that
   path exists it shadows the real `fitlib`. `bootcheck.py` beside it already
   used its own directory.

b. **Test 4 ranked the grid, not the estimators.** It ran at the single truth
   b50 = 18.06. The kinked curve's steep core is +-0.0286 in log2(b) and one
   grid step at b=18 is 0.0780, so the core spans 0.73 of a grid step and the
   bias of a local interpolator is a function of WHERE the crossing sits
   between grid points. Swept across that interval, 600 replicates each:

       b50     frac    strict      band    window   least bias
       18.00   0.00   +0.0015   +0.0091   +0.0282   strict
       18.06   0.06   +0.0501   +0.0217   +0.0322   band
       18.25   0.26   +0.1117   +0.0420   +0.0422   band
       18.35   0.36   +0.1041   +0.0363   +0.0362   window
       18.50   0.51   -0.0061   -0.0295   -0.0325   strict
       18.80   0.80   -0.1090   -0.0419   -0.0949   band

   `strict` runs from +0.0015 with the crossing on a grid point to +0.1117 a
   quarter of the way along, and the least-biased estimator changes three times
   across the interval. One offset cannot rank them, and 18.06 is one offset.
   This is also why `band` scored best on synthetic data and worst on real:
   section 16's "+0.044 and IRREDUCIBLE on an integer grid" is true AT 18.06,
   and is a statement about that offset rather than about the estimator.

c. Test 4 called `window_crossing(pts)`, whose `log_x` **defaults to False**,
   against `strict` and `band`, which default to True. So it compared a fit in
   budget units with two fits in log2(budget) units, which adds about +0.068 to
   window's apparent bias at every offset measured. Now passed explicitly.

d. **Test 3 never compared two grids.** Its coarse grid, (12, 16, 20, 24, 28),
   spans a rate gap of about 0.6 and is refused by `strict_crossing` on every
   draw of both curves -- 0 of 200 accepted, each -- whereupon the test printed
   "refusing a bad grid is correct behaviour  PASS". The refusal is correct
   behaviour and deserves a test, but it had been standing in for the agreement
   test, and the agreement was never once run. Exactly the shape of 19 and 23: a
   check that could not fail.

### What the gate does now

Test 2 asserts the **bootstrap percentile** interval, which is what the project
quotes. The delta-SE and bootstrap-SE coverages are still printed, because they
are in the record, but as diagnostics beside the mean SEs and the empirical
rms, so the "SE magnitude was never the defect" conclusion is visible in the
output rather than only in this file. The mechanism numbers -- between-bracket
share of variance, corr(|err|, SE), bias as a fraction of rms -- are printed
too. Test 3 is split into 3a refusal and 3b agreement against (14, 16, 18, 20,
22), accepted 200 of 200 on both curves. Test 4 is the sweep above. A new test
0 checks the gate's own instruments before anything is concluded from them.

Draws now use `random.binomialvariate` (Python 3.12+) rather than summing `t`
Bernoulli trials: same distribution, measured 65x faster, which is what buys
1,200 replicates where section 14 showed 400 was underpowered. Test 0a checks
it against the exact binomial and against Bernoulli sums; test 0c checks this
file's resampler against `bootlib.boot` itself (mean |endpoint difference|
0.015 at B=200). **`bootlib` is deliberately untouched**: it is on the
reporting path for `remeasure.py`, and changing its RNG consumption would
silently re-baseline every interval the project has published (entry 21).

### Verification

Ten seeds, 1,200 replicates each, all passing, 7 s per run:

    logistic  0.950 0.944 0.952 0.959 0.960 0.943 0.951 0.951 0.953 0.953
    kinked    0.900 0.892 0.912 0.896 0.904 0.876 0.894 0.887 0.905 0.878

`regress.py`'s ten gates still pass, 0 failed, 0 known-broken.

The kinked band is two-sided and labelled `PASS (KNOWN RESIDUAL, not nominal)`
in the output, so nobody can read it as nominal coverage. The +0.049 bias is
about 0.57 rms and drags coverage below 0.95 however the interval is built; no
interval construction repairs a biased estimator.

### Two thresholds of mine that were hair-trigger first

Recorded because they are entry 23 over again. The first band, 0.84..0.91, came
from section 15's single 600-replicate figure of 0.873 and failed on seed 11 at
0.912. The second, 0.866..0.936, came from five seeds and the binomial SE of one
run and left seed 41 at 0.876 only 1.2 SE clear of the floor. The band in the
file is the seven-seed mean +- 4x the **between-seed** sd (0.0112), which is
measurably wider than one run's own binomial SE (0.0088). A threshold drawn from
one run, or from a dispersion estimate narrower than the thing it bounds, is
hair-trigger whatever its nominal justification.

### A correction to section 15 falls out of this

Section 15 gives kinked percentile coverage as 0.873 from one 600-replicate run.
Re-measured at 8,400 replicates across seven seeds: **0.896**, between-seed sd
0.0112, so a single run's 0.873 is about 1.7 SE low. Section 14 is the entry
that catches exactly this, one section earlier, about this same quantity. The
residual's existence and its attribution to bias are unchanged; only the figure
moves.

## 48. 40 B/element was wrong in a way no constant could fix (2026-12-22)

CHANGELOG 37 ended "`remote/dst_cells.py` should refuse a cell whose predicted
peak times the process count exceeds available memory. Not yet implemented."
It is implemented now, and the figure it needed was measured rather than
replaced with a better guess.

`analysis/memcal.py` is the instrument: one child process per cell runs one
trial and reports its own peak RSS, with a child that does nothing giving the
baseline. 29 cells, n 40-272, L 5-23, budget 64-1024, arity 2 and 3, CPython
3.12.16 x86_64; the table is `results/memcal.csv`. One seed per cell is enough
because peak RSS is set by the pool's shape, not by the values in it.

Three things the 40 B figure leaves out, each measured separately:

| what | measured |
| --- | --- |
| live copies of the pool at the peak level | 1.5, not 1 |
| per element, by n | 64 B at n=40, 88 B at n=98, 112 B at n=272 |
| the bucket dict of one collimation | 61.5 MiB at budget 1024, L-independent |

The 1.5 is `collimate` building `out` while `pool` is still referenced: `out`
holds npool/arity vectors of up to m elements, so half the pool again. The
n-dependence is a list slot plus a Python int rounded up to pymalloc's 16 B
size class -- 40, 56, 72 B as n crosses 30-bit digit boundaries -- which is why
no constant can express it and why the correction is not a safety factor. The
third term scales with m^arity and not with L at all, so it is invisible at
budget 64 (0.3 MiB) and dominant at budget 1024. `mask_fast` does not pay it:
2.2 MiB against `mask`'s 61.5 MiB at the same cell, which is the first
independent check of the claim in `collimate_fast`'s docstring that it builds
no dict. The gate is therefore mode-dependent.

Model: `(1.5 * elem + 4) * peak_elements + copies * (elem + 6) * budget^arity +
16 MiB`, with `elem` the rounded int size, `copies` 1 at arity 2 and 1.5 above
it (arity > 2 also holds the full product tensor), and `peak_elements`
FINDINGS 23's `max over j of 2^(L-j) * min(2^(2^j), budget)`. Over the 29 cells
it lands between 1.025x and 1.273x of measured RSS -- always above, which is
the only direction a refusal gate may err in. Lowest margin at the largest cell
measured, n=98 L=21: 1,424 MiB predicted, 1,389 MiB measured.

On CHANGELOG 37's own cells, at 27 workers against 64 GB: n=108 L=23 needs
148.9 GiB, not the 67 GiB the 40 B figure gave (that figure is reproduced
exactly as 2^26 elements x 40 B x 27, so 37's number was right about its own
arithmetic and wrong about the constant). The gate refuses it and reports that
11 workers would fit.

**n=98 L=21 is not explained.** It needs 1.39 GiB a worker, 37.6 GiB at 27 --
under 64 GB, and the gate as written would let it run, yet CHANGELOG 37 records
that it did not print either. So either dst had under 60% of its memory
available when the run was queued, which `MemAvailable` would have caught and
total RAM would not, or something outside the pool and the bucket dict is
involved. The model is not claimed to cover that cell's failure, and this is
left open rather than absorbed into a larger safety factor, which would have
hidden it.

What the gate does: computes the per-worker peak before anything is created,
prints a table of every requested cell, and drops the ones whose peak times
`--procs` exceeds memory. Memory is `MemAvailable` from /proc/meminfo, not the
machine's size, since 37's 64 GB was the size. A refused cell is not run and
not recorded -- a row saying "refused" would be a measurement that was never
made, and CHANGELOG 18's no-op-that-reports-success is the failure mode being
avoided. The exit code is 1 when anything was refused, so an unattended queue
notices; `--force-memory` runs it anyway and `--ram` overrides the detection.

Verified, since a gate that passes for the wrong reason is worse than one that
fails honestly:

- it refuses n=108 L=23 at 27 procs against 64 GiB, exits 1, and leaves no CSV
  behind;
- it accepts the same cell at exactly the 11 workers that fit and refuses it at
  12, so the arithmetic is checked on both sides;
- a cell that fits (n=28 L=9 budget 16, 2 procs) runs, and its CSV row is
  identical to the unpatched script's on the same seeds in every field but the
  timestamp and the wall clock -- the gate changed nothing about what is
  measured;
- a mixed list runs the fitting cell, refuses the other, and still exits 1;
- `--force-memory` overrides and records;
- budget 1024 at 27 procs with 2 GiB is refused under `mask` and accepted under
  `mask_fast`, which exercises the mode-dependent term.

The first four and the last are a regression gate, `memory-refusal` in
`regress.py`; `memory-model` re-checks the model against `results/memcal.csv`
and fails if it ever under-predicts or over-predicts by more than 1.30x. Twelve
of twelve gates pass.

Scope. The constants are CPython's allocator behaviour, measured on x86_64
CPython 3.12.16, and are not portable to another interpreter or to a build with
a different `PyLong` layout -- `bytes_per_element` reads `sys.getsizeof` at run
time, so the n-dependence follows the interpreter, but the 1.5 and the 16 MiB
do not. Arity > 2 rests on three cells. No multi-worker RSS was measured: that
each of `procs` workers pays the whole per-process cost is assumed, not shown.

`analysis/feasible.py` is left alone on purpose. Its `BYTES_PER_ELEM = 40` with
`SAFETY = 3.0` gives 120 B/element, which covers the measured 64-112 at arity 2,
and changing it would move every row of a frontier table that was published
under the old numbers. Its docstring now points here.


## 49. The bias test measured the curve it was given, and three more gates
## passed for the wrong reason (2026-12-22)

FINDINGS 8 recorded test 4 of `analysis/test_estimators.py` as "not yet
trustworthy": on the synthetic kinked curve `band` scored best (-0.003) and
`strict` carried +0.041, the opposite of the real data, where `band` showed
+0.28 and `window` +0.55 against the validated reference. CHANGELOG 47 fixed
half of it -- the verdict had been read off one crossing offset, which ranks the
grid rather than the fits -- and left the other half: `kinked_rate`'s slopes
(21, 4, 10) are FINDINGS 4's measured sequence, but its segment WIDTHS, 0.6 and
1.0 logit units, were invented, and the curve is symmetric about the crossing
while the measured curve is not. A symmetric curve exerts no asymmetric pull on
a wide fit, which is why wide fits looked cheap on it.

**Calibration.** `analysis/slopecal.py` (new) measures the project's own local
logit slopes from `data/v3b.csv`, the only sweep on a consecutive-integer grid:
every pair of adjacent integer budgets, over every swept cell, whose two rates
are both informative. 29 pairs over 7 cells (n = 24, 28; L = 10..13). Median
slope 14.48, range 1.95 to 35.70, and 10.3% of intervals below slope 5 -- the
near-flat steps FINDINGS 4 describes. Of the observed variance 48.42, the
sampling error of 400-seed rate estimates accounts for 18.26, so the curve's own
slope sd is 5.49 and not the raw 6.96. Three slope sets come out of this and all
three are carried, because the ranking must not depend on which is picked:

| set | how | band/strict | window/band | P(\|err\| >= 0.28) band | P(\|err\| >= 0.55) window |
| --- | --- | --- | --- | --- | --- |
| `MEASURED_SLOPES` | as measured | 2.907 +- 0.119 | 1.578 +- 0.069 | 0.062 | 0.017 |
| `CAL_SLOPES` (primary) | each slope shrunk by its own sampling variance, the set then rescaled to the noise-corrected variance | 1.923 +- 0.217 | 1.405 +- 0.060 | 0.074 | 0.019 |
| `CAL_SLOPES_UNIFORM` | one shrinkage factor for all | 2.851 +- 0.093 | 1.699 +- 0.066 | 0.016 | 0.0013 |

Per-point shrinkage is primary because uniform shrinkage pulls the two flat
steps -- measured to +-1.3, and the pathology itself -- in as hard as the two
noisiest slopes, whose SEs are 9.8 and 10.3; its slope floor is 4.56 and no flat
step survives it. The last two columns are why that matters: under the uniform
set the real-data figures are tail events at p = 0.016 and 0.0013, against
0.062..0.067 and 0.017..0.021 under the other two. A curve on which the thing
the real data showed is nearly impossible is not calibrated to it.

**The curve the test now draws from** is the shape the data shows: piecewise
linear in logit with breakpoints AT THE INTEGER BUDGETS -- where the carry
schedule changes, which is what makes the real curve piecewise -- and one slope
per interval drawn from the measured set. Each replicate draws a fresh profile
and a fresh crossing, uniform across one grid step, so neither the shape nor the
offset is this file's choice. Test 0d checks the generator before anything is
drawn from it: `rate(b50)` is 0.5 to 0 ulp and every interval's recovered local
slope matches the slope it was given to 1e-13.

**What test 4b finds.** Offset-averaged MEAN bias is ~0 for all three fits
(largest +-0.007), which is the point: over a symmetric offset distribution the
single-offset biases cancel, so mean bias at one offset was never a measure of
anything, and FINDINGS 16's "+0.044 and IRREDUCIBLE" is a fact about b50 = 18.06
on an uncalibrated curve. The cost of a wider fit is in rms error, and there the
ordering is the real-data ordering under every calibration: 1200 replicates x 7
seeds x 4,000 trials per budget give rms(strict) 0.0752 +- 0.0079, rms(band)
0.1434 +- 0.0091 and rms(window) 0.2012 +- 0.0084 on the primary set. The
MAGNITUDES move with the calibration -- band/strict runs 1.92 to 2.91 -- so each
calibration carries its own band rather than one shared number, and the bands
are wide where the dispersion is wide: band/strict on the primary set is
1.14..2.63, which is its seven-seed mean +- 4 sd and nothing tighter.
`strict` refuses 0.2% of
draws on the primary set and 3.5% on the raw one; `window` never refuses.

Test 4a keeps the CHANGELOG 47 sweep, demoted to a diagnostic: it is the
evidence that one offset ranks the grid and not the fits, and it still fails
honestly if that grid dependence ever disappears.

**Three more gates were found passing for the wrong reason** while this was
measured. Each is fixed here with its own verification, and each threshold comes
from BETWEEN-SEED dispersion, never from one run:

- **Test 3b (grid agreement)** compared one coarse draw against one fine draw at
  a 3-SE threshold. On the kinked curve the two grids carry a real systematic
  offset of +0.0528 (600 draws, z = 23.4) -- they bracket on different pairs and
  each pair has its own bias on a curve that is not logistic -- while the
  per-draw spread of the difference is 0.0553. The threshold was wider than the
  effect it was meant to catch, so the test instead fired at random, on 3.0% of
  kinked draws and 1.2% of logistic ones over 500 draws of each. It now averages
  40 draws and tests the mean: band -0.048..+0.036 for the logistic (seven-seed
  mean -0.0060, sd 0.0105) and +0.011..+0.084 for the kinked (+0.0476, sd
  0.0092). The kinked band EXCLUDES ZERO, because the disagreement is real; a
  band centred on zero there would be a gate the project knows to be false.
- **Test 1 (recovery)** asserted `|err| < 3 * se` on one draw. On the kinked
  curve the bias is +0.047 and the SE 0.032, so three SEs is 1.5 biases: over 60
  draws the test failed at random on 10%. It now averages 20 draws against bands
  measured the same way: -0.041..+0.035 logistic, +0.025..+0.073 kinked, the
  latter centred on the known bias.
- **Test 0c (fast_boot vs bootlib)** used a 0.02 threshold that was chosen, not
  measured. Seven seeds give mean |lo diff| 0.0162 +- 0.0027 and |hi diff|
  0.0126 +- 0.0031 at 12 replicates, so 0.02 sits below mean + 2 sd and fired on
  2 of 9 seeds. Now 0.030, above mean + 4 sd. What it must exclude is a
  SYSTEMATIC difference between the two resamplers, of the order of the
  interval's own width (~0.19); two bootstraps of 200 resamples differ by this
  much from Monte Carlo error alone, and the detection floor is stated with the
  threshold.

All three were the CHANGELOG 23 defect in a new place: a threshold narrower than
the dispersion of the thing it bounds. They had passed ten seeds in CHANGELOG
47's verification only because the RNG stream happened to align; changing an
earlier draw shifted it and all three began firing. A gate whose verdict depends
on where a shared RNG stream is standing has not been verified by ten passes.

One correction inside this entry, since the sequence is the evidence: the
primary set was first written into the test file from a prototype that rescaled
about the raw mean, 14.32, while `slopecal.py` rescales about the shrunk set's
own mean, 13.96. The two differ by about 0.06 in every slope. The constants in
`test_estimators.py` are now the script's output verbatim, checked equal tuple
by tuple for all three sets, and the band/strict figure above moved from 1.884
to 1.923 -- inside the band either way, but the file and the script must agree or
neither can be re-derived.

**Verification.** The whole suite passes on twelve seeds -- 20261219, 7, 11, 23,
31, 41, 53, 5, 99991, 20260101, 777, 131 -- exit code 0 on each, 9 s a run. The
test 4b bands were set from the first seven and then checked on three held out,
99991, 20260101 and 5: every ratio lands inside every band. `regress.py` is
unchanged in behaviour and its twelve gates pass in 10 s.

**Scope.** The slopes come from one sweep file, at 400 seeds a point, over cells
at n = 24 and 28 and L = 10..13. The family assumes slopes are independent
between intervals, which the real schedule is not -- a budget that dumps a bit
into one level starves the next (FINDINGS 4), so real flat steps should
correlate with their neighbours. That is not modelled, and it is the next thing
to measure if the ranking is ever leaned on harder than it is here. What is
claimed is the ORDERING rms(strict) < rms(band) < rms(window) under the measured
pathology, which is the real-data ordering, and not the magnitudes.

`kinked_rate` is kept, unchanged and uncalibrated, with its defect named in the
file: CHANGELOG 47's coverage bands were measured against it over seven seeds,
and recalibrating the curve under test 2 would void them. `regress.py`'s
`kinked-bias` gate keeps locking the same +0.044 at the same single offset -- as
a change-detector for that curve, which is all it ever was; its description now
says so instead of calling the figure irreducible.

Files: `analysis/test_estimators.py`, `analysis/slopecal.py` (new),
`regress.py` (one gate description), `FINDINGS.md` section 8.

## 50. The two dead `grow` L10 cells were the entry 14 defect, one budget short (2026-12-22)

`analysis/REMEASURE.tsv` carried two cells that had returned "0.5 not
bracketed" since 2026-12-19: `grow` at L10, base 20M and base 30M. Entry 14
had named the mechanism on a different pair of budgets and said "needs three
points in that case"; `remeasure.py` already deepened three (the locate
bracket `range(lo, hi + 1)` is 16, 17, 18 at L10), so a third point was not
the fix. What happens is one step further on.

**Reproduced first**, with the script as it stood, on the two cells alone
(`--levels 10 --variants grow`, same seeds; the rows are in the TSV at
03:33Z). Both refuse. The locate pass at 500 seeds puts budget 18 at 0.514
(20M) and 0.508 (30M), 0.6 and 0.4 of its own SE (0.022) above 0.5, so the
bracket is 16..18. The deep pass at 2,000 seeds puts 18 at 0.484 and 0.483,
1.4 and 1.5 SE (0.011) below. Every deepened budget is then on one side of
0.5 and `strict_crossing` refuses, correctly: nothing in 16..18 brackets. The
crossing is between 18 and 19 -- a diagnostic run of budgets 16..20 on the
deep seeds gave 19 at 0.573 and 0.570 and b50 = 18.175 and 18.191 -- and the
locate pass, the coarser instrument, had placed it one integer low. This is
entry 14's case exactly: the crossing within the locate estimate's noise of a
grid budget, so which side of 18 it falls on depends on which pass is asked.

**The fix is an extension pass**, not a wider bracket. After the deep pass,
any cell that `strict_crossing` refuses as "0.5 not bracketed" with every deep
rate on one side gets the next integer on the far side deepened on the same
deep seeds, and is looked at again, up to `--max-extend` times (default 3).
Only that refusal, with that pattern, triggers it. A grid whose deep rates are
mixed about 0.5 -- a rate at or above 0.5 at a smaller budget than one below
it -- is noise around the crossing, not a missing point; it stays refused with
its rates recorded. A cell still unbracketed at the cap is recorded as refused,
with the budgets that were added. Cells that bracket at depth never enter the
pass and run the code they ran before. The TSV's note column now carries, for
every refused or extended cell, the deep rates it saw; the params column
carries `extend=N`; `--max-extend 0` is the pre-50 script.

Deepening one wider from the start would have hidden the same thing at the
next integer, cost 2,000 trials per budget for every cell, and said nothing
about why. The extension costs 2,000 trials for the cells that need it and
writes down that they did.

### Verification

`analysis/test_remeasure.py` (new) runs `remeasure.main()` against a synthetic
trial whose rate is a logistic in log2(budget) at the measured median slope
(14, entry 49), with one curve for the locate seeds and another for the deep
seeds so that the locate bracket misses the deep crossing on purpose. Six
scenarios, sixteen checks, all pass in 1.2 s: crossing just above the bracket
(one budget added above, b50 within 0.3 of truth), just below (one added
below), far above (three added, then refused, note names them and the cap),
deep rates mixed about 0.5 (nothing added, refused, rates recorded),
`--max-extend 0` on the first curve (the pre-50 refusal), and a crossing
inside the bracket (no extension; b50, interval, c and se_c identical with
the cap at 3 and at 0).

On the real cells, the two 2026-12-19 commands were re-run unchanged with the
new script (03:40Z rows). The six cells that had bracketed reproduce to the
last digit of b50 and c -- same seeds, same code path. The two dead cells each
extend once, to 19, and bracket on 18/19:

    base 20M  grow L10  deep 16:0.068 17:0.363 18:0.484 19:0.573   b50 18.175   c 7.184
    base 30M  grow L10  deep 16:0.075 17:0.349 18:0.483 19:0.570   b50 18.191   c 7.185

`grow`'s spread L9 -> L10 is +0.470 (20M) and +0.466 (30M), beside `blind`'s
+0.475 and +0.464 from the same runs: the FINDINGS 2 direction now holds for
both variants under the refusing estimator, at the same size. FINDINGS 2
carries the table. `regress.py`: twelve gates pass, 10 s. No cell that worked
changed; no gate changed.

### Found, not fixed

- `remeasure.py` seeds its bootstrap from `hash((variant, level)) & 0xffff`.
  Python randomises `str` hashes per process, so that seed is a different
  number every run (three processes gave 5239, 42696, 52708) and the
  percentile intervals in REMEASURE.tsv are not reproducible: the 03:40Z
  `blind` L10 base-30M row has 18.014..18.309 where the 2026-12-19 row has
  18.007..18.299, with b50 equal to the last digit. A fixed seed (a CRC of
  the cell's name, say) would make them reproducible from here on; it would
  also make every re-run's interval differ from the recorded ones once,
  which is why it is not done in this entry. Left for a decision.
- REMEASURE.tsv's header names columns 6 and 7 `se` and `se_infl`. The
  18:30Z rows of 2026-12-19 hold the delta-method SE and its 1.24x inflation
  there; every row from 18:47Z on holds the 2.5% and 97.5% bootstrap bounds
  of b50, and `se_c` holds (c_hi - c_lo)/3.92. The script's docstring now
  says so; the record's header is left as written.
- The `remeasure.py` docstring still described the delta-method SE and the
  1.24x correction as what it reports; corrected to the percentile interval
  it has reported since FINDINGS 15.

Files: `analysis/remeasure.py`, `analysis/test_remeasure.py` (new),
`analysis/REMEASURE.tsv` (ten rows appended by the runs above: two
reproductions, eight re-measurements), `FINDINGS.md` section 2.

## 51. The behaviour pin was red for a reason that was not behaviour (2026-12-22)

`bench/benchmark.py` has been exiting 1 since the interpreter moved to CPython
3.12. The project standardised on 3.12 some time before entries 48-50 -- 48's
memory calibration is recorded as "CPython 3.12.16 x86_64", and 49's coverage
study depends on `random.binomialvariate`, which is 3.12+ -- while `golden.json`
carries `"python": "3.10.12"`. Every run in that window printed

    BENCHMARK CHANGED: 1 difference(s)
      python 3.10.12 -> 3.12.16   (RNG internals may differ; ...)

and returned 1. **No trace differed.** The 12 traces and all 80 levels are
byte-identical under both interpreters: sha256 of the serialised `cells` object
is `e5977d58bc891137` for the golden file and for a fresh collect under 3.12.16,
and `diff(old, new)` returns exactly one line, the version line.

The mechanism is in `diff()`, which appended the version mismatch to the same
list as the per-level trace differences. The caller then counted the list. So
the instrument whose whole purpose is to say "a change touched the RNG stream"
could not distinguish a changed RNG stream from a changed interpreter with an
identical stream, and in the one case it had to call, it called it wrong. This
is entry 47's shape at one remove: not a gate testing a quantity nothing quotes,
but a gate reporting a difference it had not established was the difference it
exists to find.

Two consequences, both live:

- The pin was not pinning. `regress.py`'s twelve gates are property gates, and
  the README is explicit that a property test cannot see a changed execution
  path that still satisfies the property -- that is what the golden trace is
  for. Entries 49 and 50 each report "twelve gates pass" as their verification.
  Neither ran the benchmark, and the benchmark was the only instrument that
  would have caught a behavioural drift in `trace.run` across that work.
- A failing gate that nobody can act on trains you to skip it, which is the
  same failure as entry 13's guards: an instrument surviving a change that
  invalidated it.

**The fix separates the two axes rather than re-recording.** `diff()` now
returns trace differences only; `python_known()` answers the metadata question
separately. A version mismatch with zero trace differences prints the figures,
names both interpreters, and exits 0; any trace difference exits 1 whether or
not the interpreter also moved, and the trace lines are printed first so the
version line cannot bury them. `golden.json` gains `python_verified`, the list
of interpreters these exact traces have been confirmed identical under;
`python` stays the version they were first recorded with and is never
overwritten. `--accept-python` appends to that list, writes nothing else, and
refuses outright if any trace differs. The 3.10.12 / 3.12.16 identity above is
measured; it enters the file when that flag is run.

Why not `--record` on 3.12, which would also have gone green: it would discard
the fact that the baseline was ever 3.10, and `python3.10` is no longer
installed on dst, so the 3.10 identity could not be re-established afterwards.
The append is strictly more information than the overwrite and matches how the
repo treats the rest of its record -- a correction is a new tag, not a deleted
one (PROVENANCE, README).

### Verification

`bench/test_benchmark.py` (new) stubs `collect()` and runs `main()` against
golden files built in a temp directory, so the real `golden.json` is never
written. Twenty-one checks over seven cases, all pass in 0.7 s: identical
traces at the same interpreter (exit 0, no note); identical traces at a new one
(exit 0, both versions named, the note points at `--accept-python`); one
perturbed level at the same interpreter (exit 1, cell and level named); the
same perturbation at a new interpreter (exit 1, the trace line still shown,
`BENCHMARK OK` absent -- the case the old code got wrong); `--accept-python`
where only the interpreter moved (records it, `python` and every trace
unchanged); `--accept-python` where a trace differs (refused, file unwritten);
and an accepted interpreter thereafter (exit 0, note gone).

Against the real `golden.json` under 3.12.16: `BENCHMARK OK: 12 traces, 80
levels, byte-identical behaviour`, with the interpreter note, exit 0, golden
file unchanged. `regress.py` twelve gates pass, `analysis/test_estimators.py`
and `analysis/test_remeasure.py` pass, unchanged by this entry.

### Found, not fixed

- The benchmark is still not in `regress.py`, so "the gates pass" continues to
  mean the property gates only. Wiring it in as a thirteenth gate costs 0.3 s
  and makes one command the whole verification story; the argument against is
  that `regress.py` is a property runner and the pin is a different kind of
  instrument. Left for a decision.
- `analysis/trace.py` is the only path the benchmark exercises, and it is the
  file CHANGELOG 19 records as having reimplemented collimation. The traces
  being identical across interpreters says nothing about that.

Files: `bench/benchmark.py`, `bench/test_benchmark.py` (new),
`README.md` (the benchmark row, and a row for the self-test),
`FINDINGS.md` section 21 (the limitation paragraph).

## 52. The behaviour pin is in the gate runner, and the README's gate list
## was three short (2026-12-22)

Entry 51 left two things for a decision. This settles the first: `regress.py`
gains a thirteenth gate, `golden-trace`, which runs the pin that entries 49 and
50 reported around rather than through. The argument against -- that
`regress.py` is a property runner and the golden trace is a different kind of
instrument -- is real but costs more than it saves: "the gates pass" is the
sentence every verification section in this file ends with, and for three
entries it did not include the one instrument that sees a changed execution
path. One command is now the whole story.

The gate reports a trace difference and nothing else. It refuses explicitly if
`bench/benchmark.py` predates entry 51 (no `python_known` attribute), because
that version counts an interpreter change as a trace difference and the gate
would fail for the reason 51 exists to stop failing. The interpreter note stays
in `benchmark.py`'s own output: a gate's contract here is binary, and a PASS
line has nowhere to carry a caveat.

**The README's list was separately wrong.** It read "Ten property gates" and
named nine of them. The runner has had twelve since entry 48 added
`memory-model` and `memory-refusal`, and the renaming of `se-coverage` to
`percentile-coverage` in entry 47 never reached the list either. The count was
never load-bearing, but the list is what a reader uses to decide what is
covered, so a reader checking whether the memory closed form was gated would have
concluded it was not. Now thirteen, named as the runner names them.

### Verification

Thirteen gates pass in 10 s, `golden-trace` 0.1 s of it for 12 traces and 80
levels -- cheaper than four of the gates already there. It fails as it should:
with one level of one pinned cell perturbed in a copy of `golden.json`,

       FAIL  golden-trace           0.1s  1 trace difference(s), first: n20_b14_L8_deferred/interval level 3: t 4 -> 3   (bench/benchmark.py prints them all)

and `regress.py` exits 1. Against a pre-51 `bench/benchmark.py`, `relay-52.py`
refuses before writing anything, and the gate itself returns the refusal text
rather than a failure if that version is ever put back.
`bench/test_benchmark.py` 21/21; `analysis/test_estimators.py` and
`analysis/test_remeasure.py` unchanged by this entry.

### Found, not fixed

- `main()`'s `slow` set still reads `{"closed-form", "se-coverage"}`. The second
  name has not existed since entry 47, so `--quick` skips one gate rather than
  two and runs the 5 s coverage gate it was meant to skip. Correcting it changes
  what `--quick` does, which is a behaviour change and not this entry's; it is
  named here so the next `--quick` run is not a surprise.
- Entry 51's second item stands: the pin exercises `analysis/trace.py` alone,
  the file CHANGELOG 19 records as having reimplemented collimation. A
  thirteenth gate does not widen that coverage, it only stops the gate being
  skipped.

Files: `regress.py`, `README.md` (the `regress.py` row).

## 53. Every `Pool.map` ran the batch on one worker of fifteen (2026-12-22)

`_run_cells` passed `chunksize=32`, `loss_profile` `chunksize=16` and
`deficit_stats` `chunksize=32`. `Pool.map` splits the input into chunks and
hands each **whole chunk to one worker**, so any batch at or below the chunk
size was a single chunk on a single core while every other worker sat idle.

The flags that trigger it are the ones a frontier cell needs. `--batch 15
--procs 15` is one chunk of 15: one worker, fourteen idle. The 136:17 run of
2026-12-21 (`~/proof/discrim.log`, 60 seeds at `--batch 200 --procs 27`) became
chunks of 32 and 28, so two workers of twenty-seven did the whole job and took
42,427 s. One seed per task would have run it in three waves of 27, about
1.1 h rather than 11.8.

Nothing measured was wrong, only slow. `Pool.map` returns results in input
order whatever the chunksize, every task is seeded from its own arguments
(`base + s`), and the per-worker globals the carry policies read are set
identically in every worker by `_worker_init`. Which worker runs a seed
therefore cannot reach a recorded field. The before/after below is the check,
not the argument.

Fixed: `chunksize=1` at all three call sites. One seed per task is the right
granularity here regardless of batch size — a trial at the frontier costs
tens of minutes, so the per-task dispatch overhead this parameter exists to
amortise is nine orders of magnitude below the work it schedules.

This is the fourth defect in this file to come from a parameter that was right
when it was written and never revisited as the file grew — after the resume key
that omitted the carry policy, the arity hardcoded in the loss metric, and
`--sweep` dispatching before the mode flags (entry 44). `chunksize=32` is
defensible for the 200-600 seed sweeps the file was built for. It became wrong
when `--batch` arrived and nothing connected the two.

A fifth of the same shape sits in the memory gate and is worth stating because
it ran the other way. The gate bills `procs x per-worker peak`, which assumes
every worker is at peak together; under the old chunking only one or two ever
held a peak pool, so the gate over-demanded by up to 15x. It could refuse a
cell that would have fitted; it could not admit one that would not. With
`chunksize=1` its arithmetic is now the real footprint for the first time.

### Verification

Cell 72:16, budget 64, `--seeds 30 --batch 15 --procs 15 --ram 64` — the
target launch's flags on a cheap cell — run against the pristine file and the
fixed one, all three code paths, with an external `/proc`-sampler recording
per-worker CPU. Evidence under `~/proof/chunksize_72_16/`.

    path      rows identical apart from       workers busy      wall
    rate      utc, secs (1 row)               2 of 15 -> 15     111.0 s -> 12.2 s
    loss      utc (14 rows)                   2 of 15 -> 15     111.0 s -> 12.8 s
    deficit   identical, byte for byte        1 of 15 -> 15     115.3 s -> 12.7 s

The rate row's only moving columns were `secs: 110.8 -> 12.1` and `utc`;
`solves`, `rate`, `bound95` and `best_sum_t` are unchanged. Per-worker CPU on
the rate path went from `55.3, 55.1, 0, 0, ...` (thirteen zeros) to
`11.8, 11.5, 11.3, 10.8, 10.7, 10.7, 10.7, 10.3, 9.7, 9.4, 9.1, 7.5, 7.5, 7.5,
7.5` — fifteen busy, none idle. Speed-up 9.1x on 15 workers; the shortfall from
15x is the two workers the old path already used.

Confirmed on the frontier cell itself: n=136 L=18 budget 1024 launched
2026-12-22T18:49:43Z with 15 workers, every one at 24:45 CPU after 24:49 wall,
a duty cycle of 0.997.

### Found, not fixed

`--ram 64` was passed to a machine whose `MemTotal` is 62.2 GiB and whose
`MemAvailable` at launch was 55.6 GiB. It changes nothing here — the cell needs
21.77 GiB of a 44-worker allowance — but it is the pattern `available_bytes()`
was written to warn about, and now that `chunksize=1` makes `procs x peak` the
true footprint, `--ram` is the only remaining margin assumption. Prefer
`--ram 0`, which reads `MemAvailable`.

The 136:18 attempt of 2026-12-21 (`~/proof/confirm.log`, `confirm.csv`) wrote
its header and the cell line and no data row. Under the old chunking its
`--seeds 30 --batch 200` was one chunk of 30 on one worker: roughly 22 h of
serial work for what now takes two waves of 15. The run was not infeasible, the
dispatch was. Those two files are left as they are.

## 54. A run log carries a pre-registered prediction's input and its verdict four lines apart (2026-12-22)

`_run_cells` writes two different kinds of thing to one stream. Per-batch
progress lines carry seeds done, elapsed seconds and a rate; the closing
`=> n=... L=...` line carries the verdict. A cell's timing and a cell's result
therefore live in the same file, a few lines apart.

That is fine until a cell is measured against a prediction registered before
the measurement. Then the previous cell's log is simultaneously the best
available input for the new run's ETA and a thing the operator must not read.
Sizing the n=136 L=18 run meant taking the per-trial time from the adjacent
136:17 cell, which is in `~/proof/discrim.log` — four lines above that cell's
verdict.

It was read as

    grep -E '^ +[0-9,]+ seeds' ~/proof/discrim.log | awk '{print $1,$2,$8,$9}'
    grep -E '^host=|^budget=' ~/proof/discrim.log

which returns the timing and not the verdict, and the blind held. But that is a
property of how carefully the file was opened, not of the file. `tail`,
`less`, a wildcard `grep`, or an agent told to "read the log for timings" all
return the verdict with it. The instrument puts the burden on the reader's
discipline where it could carry it in the layout.

Recording it as a defect in its own right because the near miss is not the
point: a blinded protocol that depends on every future reader grepping
precisely is not blinded, it is lucky. The same file will be the sizing input
for every deeper cell at this budget, and each of those is a cell with a
prediction.

Noted and not hidden: the operator reading it was this session's assistant,
which disclosed the exposure rather than being caught at it. The disclosure is
evidence the discipline worked once. It is not evidence the layout is safe.

### Found, not fixed

No fix is landed. Three options, in increasing order of how much they change:

1. Keep the verdict out of the log. `_run_cells` already writes every field of
   the verdict to the CSV; the console line is a convenience. Writing it to
   `<name>.verdict` instead makes the log purely operational and greppable
   without care. One line moves; nothing about the measurement changes.
2. Keep the timing out of the verdict file. The inverse, and worse — timing is
   what gets tailed while a run is live.
3. Leave both and gate the reading: a `--timings-only` flag on a small reader
   that prints the progress columns and cannot print a verdict. More code, and
   it only helps readers who know to use it.

Option 1 is the one to take, and it should land with the run that next needs
sizing, not before — moving the verdict out of the log while a frontier run is
in flight would change the file the live run is writing.

The same question applies to `results/*.csv`, which `.gitignore` deliberately
un-ignores as evidence. A CSV holding a verdict for a cell whose prediction is
still sealed has the same shape of problem, with the mitigation that nobody
greps a CSV for timings.

## 55. An environment that mutated under a re-measurement invalidated the comparison (2026-12-22)

A recorded measurement was contradicted by a re-measurement that had silently
acquired a credential between the two, and the contradiction was reported as a
correction rather than as a difference of environment.

At 2026-12-22T18:52Z, establishing whether the project's GitHub remote could be
reached from this machine:

    git ls-remote https://github.com/youp211/collimation-sieve
    remote: Repository not found.
    fatal: Authentication failed

Between then and 19:04:09Z the repository was cloned to
`~/claude-science/math/repo-clone/collimation-sieve`. The clone was preceded at
`12:03:33.218073110 -0700` by `gh auth login` writing
`~/.config/gh/{hosts,config}.yml`, and 8 ms later by `gh auth setup-git`
writing `~/.gitconfig` — a file containing nothing but
`helper = !gh auth git-credential` for `github.com` and `gist.github.com`.
Nothing about the repository changed; the machine's ability to authenticate to
it did.

A subsequent agent re-ran the probe with `GIT_TERMINAL_PROMPT=0` and
`GIT_ASKPASS=/bin/true`, obtained exit 0 and thirteen refs, and reported at its
highest severity that the repository is public, that no token or key is needed,
and that the earlier measurement was false. Every part of that is wrong, and
the probe is why: those two variables suppress an interactive prompt and an
askpass program. Neither touches a credential **helper**, and the helper had
not existed when the first measurement was taken.

Controlled retest, nulling the configuration the probe inherited:

    GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null \
    GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=/bin/true \
    git ls-remote --heads --tags https://github.com/youp211/collimation-sieve.git
    remote: Repository not found.
    fatal: Authentication failed                            exit=128

    gh api repos/youp211/collimation-sieve
    visibility=private  private=true

The original measurement was correct. The repository is private, every remote
read here depends on that helper, and the "thirteen refs" was twelve tags plus
`refs/heads/main` counted together.

The defect is not the wrong answer, it is the shape of the comparison. Two
measurements of the same quantity differed in two variables — the probe's flags
and the credential configuration that had appeared between them — and only the
first was controlled. A re-measurement that does not pin the environment it
inherits is not a re-measurement of the same quantity, and when it disagrees
with the record the disagreement carries no information about which is right.

This matters here beyond one probe. Re-measurement is most of this project's
verification: `analysis/remeasure.py`, `analysis/recheck.py`,
`analysis/sensitivity.py` and `regress.py`'s gates all re-run an earlier
measurement and compare. Entry 51 is the same hazard one layer down — the
golden-trace benchmark counted an interpreter change as a trace difference
because it compared across an environment that had moved. The variables that
move without being noticed are credentials, `PATH`, installed tool versions,
the interpreter, and config files written as a side effect of unrelated work.
`gh` itself was reported missing earlier in the same session for no reason but
`PATH`.

### Verification

The controlled retest above is the verification, and it is what the original
measurement lacked too: the first probe was right by luck of a clean
environment, not by pinning one. Three independent readings now agree that the
repository is private — the nulled-config `ls-remote` (exit 128), the API's
`visibility` field, and the fact that every working remote operation on this
machine resolves credentials through `~/.gitconfig`'s helper.

Provenance conclusions drawn under the contaminated probe were re-derived and
stand: 12 of 12 tags `GOODSIG`, 10 of 10 `PROVENANCE.tsv` commits present, 9 of
10 stored tag objects matching the clone, the tenth being the malformed `0.6`
that `VERSIONING.md` says to delete and which is absent from the remote.

### Found, not fixed

1. A probe that claims to be unauthenticated must null the configuration it
   inherits — `GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null` — not
   merely suppress prompting. `GIT_TERMINAL_PROMPT` and `GIT_ASKPASS` are not
   sufficient and reading them as sufficient is what produced this.
2. A re-measurement that contradicts a recorded one should record the
   environment delta between the two before the contradiction is accepted. No
   convention in this repository asks for that.
3. The `.params` convention records host, kernel, CPU, python version and file
   hashes. It does not record `PATH`, credential helpers, or the versions of
   tools invoked as subprocesses. For a compute measurement that is adequate;
   for anything that touches a network or an external tool it is not.

Responsibility is recorded rather than attributed outward: the faulty
re-measurement was produced by a subagent dispatched by this session, under an
instruction set this session wrote, and that instruction set did not require
environment pinning for any probe it asked for.


## 56. Eight claims in the record were corrected before release (2026-12-23)

Eight corrections, drafted across the December 22-23 sessions and landed here in
one pass. Nothing measured changed; what changed is what the prose claims the
measurements mean. Each is traceable to the work that found it.

1. **`RESULTS.md`, "It scales `2^(n/4)`".** The exponent is
   `n/log2(budget)`; `2^(n/4)` is the budget-18 row. Measured slopes of
   `L_min` against `n`: 0.3750 at budget 16, 0.2500 at 32, 0.1786 at 64,
   0.1429 at 128 -- i.e. `1/log2(budget)`, the capacity floor. One thing a
   reader following this into the code will hit: `analysis/remeasure.py`,
   `analysis/analyze.py` and `analysis/lawfit.py` still reduce their reported
   constant `c` against a fixed `- n/4`, and `analysis/REMEASURE.tsv` is their
   output. That is a reference line chosen once so that figures stay
   comparable across those tables, not a claim about the exponent. It is left
   as it is deliberately: changing it would silently rebase every recorded `c`
   in this repository.
2. **`RESULTS.md`, "every curve here is a line of slope 0.25".** Every curve
   here is a line because every curve here was measured at a *fixed* budget.
   The slope is `1/log2(budget)`, and 0.25 is the budget-16 value.
3. **`RESULTS.md`, "not of the sieve family".** Overstated. The
   `2^O(sqrt(n))` time-memory curve traced when the budget is grown as
   `2^sqrt(n)` is shared with Wagner-type classical k-tree algorithms, and the
   collimation rule does not move it, so the cost function is necessary but
   not sufficient for sieve membership -- it excludes nothing either. Replaced
   with the positioning statement now in Scope.
4. **`README.md:4` and `README.md:93`,** the same `2^(n/4)` claim, same fix.
5. **FINDINGS 19, "Raising the budget changes the slope and not the shape".**
   The measurements stand; the inference does not. The comparison cannot
   produce a bend, because Result 4's capacity floor fixes the shape at any
   fixed budget. Corrected in place at that entry rather than silently.
6. **`RESULTS.md`, the naming gate.** Restated against the rows Peikert
   actually simulated (Figures 2-3 of eprint 2019/725, on a real group order)
   instead of the extrapolated Figure 1. Figure 1 reproduces from the paper's
   own stated relations with no simulator at all -- QRACM exactly at all five
   CSIDH-512 rows, queries within 0.4 bits, depth exactly -- so reproducing it
   establishes nothing about this model, and the gate as previously written
   was clearable by arithmetic. The restated gate carries no requirement for a
   streaming evaluator: that obstruction is a property of `level_t`, which is
   itself one of the divergences the gate asks to remove.
7. **The word "law", repo-wide.** Forty-seven uses naming one of this
   project's own results now read "relation" where the quantity is fitted and
   "closed form" where it is exact; "identity" for the solve condition. Ten
   uses stay, where the word is the subject rather than the claim: "power law"
   as a mathematical form, one quoted verdict string, and the sentences that
   refuse the status or name the error. The last three statuses are stronger
   than "law", not weaker, and were not downgraded. Verified on the patched
   tree before landing: 13 of 13 gates, golden trace byte-identical across 12
   traces and 80 levels.
8. **The slack constant `c` was transcribed with an extra exponentiation.**
   `RESULTS.md` and FINDINGS 25b wrote `c = 2^p - log2(budget) mod
   log2(budget)` with `p` overloaded. Read literally that gives 256 - 6 at
   budget 64, where the value tabulated and verified in the same entry is
   8 - 6 = 2. The quantity is `c = (p - log2(budget)) mod log2(budget)` with
   `p` the *exponent* of the first squared vector length exceeding the budget,
   equivalently the least power of two strictly greater than `log2(budget)`.
   Stated that way it reproduces every verified row, and the capacity closed
   form `capacity(L) = (p - log2(budget)) + (L - 1 - j*)*log2(budget)` built on
   it matches all 371 cells of the three frontier sweeps with zero mismatches.
   `spare` is unaffected, because the outer reduction absorbs the difference;
   the published formula was wrong, the arithmetic behind it was not.

What the sequence has in common: six of the eight are a measurement regime
mistaken for a property of the object, and the other two are a transcription
and a word. None was found by a failing gate, because no gate reads prose.

## 57. The release pass: two paths from another machine, and twenty-two
       `Pool.map` call sites entry 53 never reached (2026-12-23)

Not a defect found by a gate either. This entry records what the release pass
changed in the code, so a reader diffing this commit can tell the cosmetic
changes from the two behavioural ones, and records two findings it made but
deliberately did not act on.

**`analysis/scan_ops.py` could never have run, in two independent ways.** It
opened with `sys.path.insert(0, "/home/claude/sieve")` and wrote to
`OUT = "/home/claude/data/scan_ops.csv"` -- both paths inside a sandbox on a
different machine, neither of which has ever existed here. So the script could
not import `src/` and, had it imported, could not have written its output. It
is cited by nothing and no gate covers it, which is why nothing caught it. This
is the entry 47a defect in a second file: the same hardcoded container path,
found the same way, by running the thing. Both are now resolved relative to the
script, the output into `results/`, which is where this repository keeps run
records. These two lines are the only executable lines this pass changed.

**Entry 53's fix reached three call sites of thirty-four.** That entry diagnosed
`Pool.map` handing a whole chunk to one worker and fixed `chunksize=1` at
"all three call sites" -- `loss_profile`, `deficit_stats` and `_run_cells`,
all three of them in `remote/dst_cells.py`. Counted across the tree by parsing
every module there are thirty-four `map`/`imap`/`starmap` call sites on a pool:
six at `chunksize=1` (the three above, plus `remote/dst_run.py:161`,
`analysis/curves.py:36` and `analysis/deficit.py:98`), six that pass no
chunksize and take the default, and **twenty-two that still pass a value
between 2 and 64** -- sixteen in `analysis/`, five in `src/`, one in
`archive/`. The largest are `scan_ops.py`, `sensitivity.py` and `stage2.py` at
64 and `disttest.py` at 48; `src/deferred.py`, `src/probe.py` and
`src/zeros.py` sit at 16, which means the simulator's own sweep drivers carry
it too.

Nothing measured moves. Every task is seeded from its own arguments,
`Pool.map` returns in input order whatever the chunksize, and the per-worker
globals the carry policies read are set identically in every worker -- exactly
as entry 53 established, and the reason it recorded "nothing measured was
wrong, only slow". The cost is wall time, and on any run whose batch is at or
below the chunk size it is the whole difference between one core and all of
them. **Left as it is**, and recorded here rather than fixed, because a pass
whose warrant is that it cannot move behaviour is the wrong pass in which to
change twenty-two scheduling parameters. It is the largest single item left
open by this commit.

**Comments, in sixteen files.** Every function in `src/` and `analysis/`, and
every `g_*` gate in `regress.py`, now opens with what it does and -- for the
gates -- what it would catch. Verified mechanically rather than by eye: each
touched file was parsed and compared by `ast.dump` against its previous
version with docstrings stripped. Thirteen files differ at all, eleven of them
only by a removed import, and the remaining two are `lawfit.py`'s printed
string (entry 56 item 7) and `scan_ops.py` above.

Three things the comments record rather than fix, because fixing any of them
moves behaviour:

  - `src/sieve_modes.py`: `collimate`'s docstring sits *after* the `mask_fast`
    early return, so `collimate.__doc__` is `None`. Moving it changes the AST.
  - `src/sieve_modes.py`: `sched_unbalanced` raises `NotImplementedError`
    unconditionally while `"unbalanced"` is still listed in `VARIANTS`, so a
    sweep naming that variant yields no rows and no error.
  - `src/csieve2.py`: `run` still takes the level modulus and carry from the
    last pair -- the entry 2 defect. It is the superseded v2 simulator and is
    kept as the record of that defect; `src/sweep3.py` is the fixed one.

**Eleven unused imports removed**, across ten files in `analysis/` and `src/`.
Each was confirmed unreferenced by walking the module's syntax tree, not by
grep, and confirmed not re-exported. Nothing else was deleted: six uncited
one-off probe scripts and the `.ots.bak` receipts were kept, because deleting
them is a judgment about what the archive is for and not a fact about the code.

**`.gitignore`.** `*.csv` and `*.log` are ignored repo-wide, with one
deliberate exception for `results/*.csv` on the ground that run records are
evidence rather than regenerable output. `data/` now carries the same
exception, for the same reason: `writeups/release/` footnotes every figure it
states to a file in there, so without the exception the package would commit
its claims and ignore its sources.

## 58. The twenty-two `Pool.map` call sites entry 57 counted and left
       (2026-12-24)

Entry 53 diagnosed `Pool.map` handing each whole chunk to one worker and fixed
`chunksize=1` at three call sites, all three of them in `remote/dst_cells.py`.
Entry 57 parsed the tree and found twenty-two more still passing a value
between 2 and 64 -- sixteen in `analysis/`, five in `src/`, one in `archive/`
-- and left them where they were, on the ground that a pass whose warrant was
that it could not move behaviour was the wrong pass in which to change
twenty-two scheduling parameters. It called them the largest single item that
commit left open. This entry closes it.

**Fixed: `chunksize=1` at twenty-one of the twenty-two.** The twenty-second is
`archive/querylaw.py:36`, under "Found, not fixed" below.

Each site was checked on its own rather than swept, and the answer is the same
at all of them for the reason entry 53 gave: the parameter exists to amortise
per-task dispatch, and the task here is a whole trial. Per-task dispatch on
this machine is 53 us, measured as 20,000 no-op tasks across 8 workers at
`chunksize=1` (1.061 s) against the same at 64 (0.018 s). The cheapest trial in
the tree is `querylaw.trial` at n=20 budget 13 L=8, 2.94 ms; `sieve_modes.trial`
at budget 64 costs 38 ms at n=32 L=8, 112 ms at n=40 L=10 and 219 ms at n=56
L=12; a frontier trial costs tens of minutes. So the work a chunk would
amortise over sits between three and seven orders of magnitude above the
dispatch it saves, and no site in the tree has a task small enough for a chunk
to pay for itself.

It does not even pay on the large fixed sweeps, which was the case for leaving
them. `scan_ops.py`'s shape -- 4,800 jobs of the cheapest trial, 8 workers --
runs in 1.37, 1.42, 1.38 s at `chunksize=1` against 1.47, 1.43, 1.46 s at 64.
Chunking is 4% slower there, not faster: the master's dispatch overlaps the
workers' compute, so the 53 us is not additive, while a chunk of 64 still
quantises the tail of the batch.

Where it bites hard is the sites whose batch size is set at the command line
and can fall at or below the chunk: `disttest.py` at 48, `sensitivity.py` and
`stage2.py` at 64, `modecmp.py` and `recheck.py` (twice) at 16 and 32, and
`scalecurve.py` at 2 -- all of them `--seeds`-driven. Two more have a batch
that is not under anyone's control: `remeasure.py`, whose job list is whatever
the window and the deepening leave it, and `sweep3.py`, whose
`imap_unordered` list is what a resumed sweep has not already written. On any
of those a batch at or below the chunk size is one chunk on one core.

Nothing measured moves, and the reason is entry 53's unchanged: every task is
seeded from its own arguments, and `Pool.map` returns in input order whatever
the chunksize. `sweep3.py`'s `imap_unordered` promises no order, but it never
did -- the sweep writes each row as it arrives and keys it by
`(variant, n, budget, levels, seed)` -- so there the chunksize reaches the
order rows land in the CSV and the granularity of the progress counter, and
nothing else. The cost was wall time. The check below is the check, not the
argument.

### Verification

Rehearsed on a clone of `1c15f0b`, python 3.12.16, 8 cores. Evidence under
`~/proof/landing-chunksize/`.

**The diff is the literal and nothing else.** Nineteen files, 28 insertions
and 29 deletions. Each changed file was parsed and compared by `ast.dump`
against its committed version, docstrings stripped and every `chunksize=`
literal in the old text normalised to 1: all nineteen are identical, so no
statement moved except the constant. The one deliberate prose change is
`remeasure.py`'s `run` docstring, which stated in so many words that the value
was "left as it is" and would have been false the moment it was not.

**All five gates hold, and the golden trace is byte-identical.**

    gate                          before           after
    regress.py                    13/13 PASS       13/13 PASS
    bench/benchmark.py            BENCHMARK OK     BENCHMARK OK
    bench/test_benchmark.py       ALL PASS         ALL PASS
    analysis/test_estimators.py   ALL TESTS PASS   ALL TESTS PASS
    analysis/test_remeasure.py    ALL PASS         ALL PASS

`benchmark.py` reports "12 traces, 80 levels, byte-identical behaviour" both
sides and `bench/golden.json` is untouched:

    md5  b49ad9d8cb05c814067fcc53023ec522  bench/golden.json

Four of the five gates print output identical byte for byte before and after;
`regress.py` differs only in its per-gate wall-clock seconds.

**The gain, measured.** `analysis/sensitivity.py --cells 56:12 --seeds 64
--procs 8` is the clean case: 64 tasks against a chunksize of 64 is exactly one
chunk, so the whole batch ran on one worker of eight. Three runs each side,
same seeds, same machine, nothing else running.

    path                 recorded row          cpu          wall
    sensitivity 56:12    identical but `secs`  99% -> 695%  14.07, 13.98, 14.35 s
                                                            -> 2.17, 2.11, 2.13 s

Mean 14.13 s to 2.14 s, a speed-up of 6.6x on 8 workers. The row written to
`results/sensitivity.csv` is identical across all six runs in every column --
`n, budget, levels, seeds, base, solves, rate, bound95, best_sum_t` -- and
`secs` is the only one that moves, 14.0 to 2.0. The shortfall from 8x is pool
start-up and the tail of the last wave, fixed costs both paths pay once.

### Found, not fixed

`archive/querylaw.py:36` keeps `chunksize=32`. It is a frozen copy of
`analysis/querylaw.py` differing in two lines, and the second of those is
`sys.path.insert(0, "collimation-sieve/src")` -- a path relative to the
repository's parent, so the file cannot import `src/` from anywhere inside the
tree and has never been runnable here. It is cited by no document and covered
by no gate. Changing a parameter that cannot execute would edit the archive's
record of what was archived and buy no wall time, so it is counted here rather
than changed: twenty-one fixed, one recorded, twenty-two accounted for.

Files: `analysis/budgetterm.py`, `analysis/closedform.py`,
`analysis/disttest.py`, `analysis/extrap.py`, `analysis/mech.py`,
`analysis/modecmp.py`, `analysis/querylaw.py`, `analysis/recheck.py`,
`analysis/remeasure.py`, `analysis/scalecurve.py`, `analysis/scan_ops.py`,
`analysis/sensitivity.py`, `analysis/stage2.py`, `analysis/tbar.py`,
`analysis/warmup.py`, `src/deferred.py`, `src/probe.py`, `src/sweep3.py`,
`src/zeros.py`, `CHANGELOG.md`.

## 59. The public-release pass: a licence, a script that edits the reader's
       shell, and a package four revisions behind its own corrections
       (2026-12-29)

Not a defect found by a gate. This entry records what the pass that prepared
the repository to be made public changed, and what it deliberately did not.

**No `LICENSE` had ever existed.** Forty commits, 169 paths ever committed on
any ref, and not one of them a licence file -- checked over every commit, not
only at head. Without one the default is all rights reserved, so a reader
could see the work and could not use it, which is the opposite of what
archiving it is for. It is now **BSD 3-Clause**, the licence on Peikert's own
`CollimationSieve` repository, which this project is measured against.
Copyright Mason Bramer, 2026.

**`fix-gpg-signing.sh` is removed.** It is a top-level executable that appends
to whichever of `~/.zshrc`, `~/.zprofile` or `~/.bash_profile` it finds and
runs `brew install`. In a private repository that is a convenience; in a
public one it is a script that edits the shell configuration of anyone who
runs it, and it has nothing to do with what this repository is for. Nothing in
the tree refers to it: `git grep` over head and over every commit finds the
string only in the script's own usage header, lines 4 and 5, so the removal
needs no other change. Three byte-identical copies sit outside the repository
(md5 `1285093564971ceae7a1b5d6b38c3af2`), one of them dated 2026-12-21 and so
older than the copy committed here, and this pass leaves a fourth beside them.
It also stays in history at every commit up to this one, which is where anyone
looking for it will find it: taking a file out of the tree is not taking it
out of the record, and it was not meant to be.

**The release package's own documents were four revisions behind.** Entry 56
landed `writeups/release/` as four documents. On 29 December four independent
readings went through them, each by a reader with no sight of what the
previous one had done, and each found things the one before it had not; the
corrected documents land here. The substantive findings, in the order they
came up:

- **The element-ops/s rate the documents told a reader to size runs with was
  never measured.** `writeups/release/repro/stream_collimate.py` has no
  operation counter: a run records `n`, budget, `L`, `sum_t`, `solved`, peak
  elements, peak RSS and wall seconds, and nothing else. The three "5.7e7 to
  6.7e7 element-ops/s" figures were hand-computed from `2 * 2^L * budget` and
  then divided back into the documents' own `ops ~ 2^L * budget`, which drops
  that factor of two and under-predicts the one measured wall time by exactly
  it: 2,076 s against the n=257 run's 4,152.8 s. An instrumented copy of the
  script counts real element-touches at 0.54 to 0.57 times `2^L * budget` --
  the join is linear in the sum of the two input lengths, not their product --
  and puts the notional pair count at 29 to 30 times the same form. Three
  quantities within a factor of sixty, and the documents were dividing one of
  them by another. Replaced by a ratio against the one cell that has a
  measured time, stated as the one-point calibration it is.
- **A correction appended underneath the thing it corrects is not a
  correction.** Three places still carried "use 5.7e7 when sizing" as a live
  instruction in bold with its retraction in the paragraph below. A reader
  skimming for a number takes the bold one. Replaced in place, not annotated.
- **The margin bins hold under leave-one-budget-out refitting and not under
  the published constants.** Refit: no solve in 7,860 trials over 131 cells
  below margin -2. Under `3.684` and `-1.862`, which is what anyone applying
  the relation actually uses: 11 solves in 8,280 trials, all from two budget
  `2^6` cells, at margins -2.05 (9 of 60) and -2.28 (2 of 60). Both scorings
  are now stated. The trial count had also been transcribed as 7,740; 131
  cells at 60 seeds is 7,860.
- **`data/budget-depth-frontier-2026-12-23.csv` ships 24 n=512 rows** carrying
  the cost figures this project withdrew -- 4.53 PiB and 1,504 single-core
  days at its cheapest such row. No document quotes them, but the file is
  reachable by source key and had nothing in front of it, where the identical
  case in `data/stream-vs-eager-2026-12-23.csv` was already flagged. It is
  flagged now, and all thirteen shipped CSVs were swept: only those two carry
  any row past n = 257.
- **The README and `01-harness.md` sections 8 and 9 still said that nothing
  was committed and the eight record corrections unlanded.** Entry 56 landed
  them, and the package itself has been in the tree since `1c15f0b`. All three
  places now state the repository state as it was read, including that the
  committed copies of the four documents were the uncorrected first version --
  which this commit is what fixes.

**Six evidence notes under `notes/` gain a dated scope header**, bodies
unchanged, which is the retract-in-place practice the package itself sets out.
They withdraw the n = 512 cost figures, the 7,740 count, the reading of a
margin bin as "about 98%" for one cell, four uses of "law" of this project's
own results that entry 56's pass never reached, and
`budget-lever-measured`'s "n = 257 remains the live target, blocked by ~580
GiB of RAM ... not by time and not by the algorithm" -- which the n=257
streaming run falsified for schedule reach while leaving it standing for
recovery.

**`AUTHORS.md` claimed an attribution convention the history does not show.**
"Commits are authored by Mason with a `Co-Authored-By` trailer for Claude":
exactly one commit of the forty carries that trailer, `880b8c6`, which is the
commit that added the sentence. Corrected to what the DAG shows. The sixteen
commits authored `Claude <noreply@anthropic.com>` stay as they are -- the work
was real, the record of it is accurate, and rewriting would orphan fifteen
signed tags and their OpenTimestamps receipts.

### Found, not fixed

**The three eager-memory rows of the streaming ladder were traced, and the
convention behind them cannot be read off any code that still exists.**
`02-results.md` section 5 notes that n=130, 160 and 190 differ from the
closed-form eager peak by -2.9%, +0.4% and -0.2% while n=100 and n=257
reproduce it exactly, and says the script has not been re-read. It has now
been read, and it does not contain the column: `stream_collimate.py` returns a
peak *element count* and a solved flag, writes no file, and converts nothing
to bytes. No file on the machine outside the CSV itself, this commit's own
patch and the documents contains the strings `eager_peak_bytes` or
`stream_peak_bytes`, so the driver that wrote
`data/stream-schedule-ladder-2026-12-23.csv` is gone. What the numbers show
instead: dividing the eager column by the closed-form peak gives exactly
145.00 B/element at n=100 and n=257 and 140.80, 145.60 and 144.77 at the other
three, and the two suspiciously round values are what back-computing bytes
from an already-rounded human figure produces. That reads as a presentation
artefact rather than a second memory model, but it is an inference from five
numbers and not a reading of code, so the document's "unverified" stands as
written and the column stays marked computed rather than measured.

**And one the trace turned up.** The same section says of the streaming column
that "divided by 145 B it returns the recorded peak element counts, including
1,361,067 at n=257". That holds for the row it names, exactly. It does not
hold for the other four: n=190's 23,279,861 B over 145 is 160,550.8 elements,
and n=100's figure is a round 1.0 MiB where `L * budget` at that cell is about
14,336 elements, or 2.0 MiB at the same convention. The sentence is true of
its example and overstated as a column-wide check. Recorded here rather than
patched, because the documents in this commit are the ones four independent
readings have already been through, and a fifth edit made after the last of
them has not been checked by anyone.

### What this pass did not change

No `.py` file in the tree, no data file, no gate and no golden trace. The
whole of it is one new licence file, one deleted script, four documents, six
note headers and one sentence of `AUTHORS.md`.

Files: `LICENSE` (new), `fix-gpg-signing.sh` (deleted), `AUTHORS.md`,
`writeups/release/README.md`, `writeups/release/01-harness.md`,
`writeups/release/02-results.md`, `writeups/release/03-mathematics.md`,
`notes/budget-lever-measured-2026-12-23.md`,
`notes/collimation-sieve-scaling-evidence-2026-12-22.md`,
`notes/n512-cheapest-setting-2026-12-23.md`,
`notes/scheduling-rule-comparison-2026-12-23.md`,
`notes/solve-frontier-sweep-2026-12-23.md`,
`notes/subsample-fat-level-2026-12-23.md`, `CHANGELOG.md`.

## 60. The front page never carried the claim boundary, and the repository
had no citation file (2026-12-31)

Found while preparing the archive for a citable DOI record, by checking the
two things the release plan calls non-negotiable before publishing rather
than assuming them.

**The required claim-boundary text was nowhere in the repository.** Not in
`README.md`, not in `RESULTS.md`, not in `FINDINGS.md`. The front page does
open with a scope note -- that this is not a faithful model of Kuperberg's
collimation sieve, and that nothing measured here is evidence about
collimation sieves, CSIDH or isogeny-based cryptography -- and that note is
accurate and stays first in substance. But it is a statement about the
*object*, and the boundary that actually governs how every number here reads
is a different one: `solved` means the schedule cleared `n` bits, not that a
key was recovered. The nearest statements of it were page-deep, in
`writeups/release/README.md` and `writeups/release/01-harness.md`, which a
reader meeting this repository through an archive record would reach long
after forming an impression. This entry puts the text immediately under the
title, ahead of the scope note, in the words the release plan fixed.

Nothing in the claim changed. The 0.00 recovery figures it quotes were
measured on 23 December and are in `writeups/release/02-results.md` §6:
fabricating the fat level, or keeping 50%, 25% or 10% of it and refilling the
count, each completes the schedule and recovers nothing, because a final
survivor yields the secret only if its entire lineage to the leaves is real.

**There was no `CITATION.cff`.** An archive reads licence and author metadata
from `.zenodo.json` first and `CITATION.cff` second, and GitHub renders a
"Cite this repository" button from the latter; the repository had neither. The
new file states BSD-3-Clause, the version, and a title and abstract that
describe the object rather than advertising a result -- deliberately, since an
abstract is the first thing a reader meets and so the cheapest place to make
the boundary unmissable. No `.zenodo.json` was added: for an upload whose
metadata is filled in by hand, the form's own fields win.

### What this pass did not change

No `.py` file, no data file, no gate, no golden trace, and no figure or claim
anywhere in the record. Thirteen gates, zero failed, before and after.

Files: `README.md`, `CITATION.cff` (new), `CHANGELOG.md`.
