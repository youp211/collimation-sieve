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

## 40. A structural shortfall was charged to the loss law (2026-12-20)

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

## 51. The behaviour pin was red for the interpreter, not for the behaviour
## (2026-12-22)

`bench/benchmark.py` is the project's one BEHAVIOUR pin; the gates in
`regress.py` are property gates. Its `diff()` compared the interpreter
version recorded in `golden.json` with the running one and appended the
mismatch to the SAME list as the per-level trace differences; `main()` then
printed `BENCHMARK CHANGED` and exited 1 whenever that list was non-empty.
So on any interpreter but the one that recorded `golden.json` the benchmark
was red before a single trace had been compared, and its exit code said
nothing about the traces.

Reproduced first, with `bench/benchmark.py` as committed at entry 50 and the
real `golden.json`, on CPython 3.13.18:

    $ python3 bench/benchmark.py; echo exit=$?
    BENCHMARK CHANGED: 1 difference(s)

      python 3.10.12 -> 3.13.18   (RNG internals may differ; see the module docstring)

    If the change is intended, re-record and commit the golden.json diff
    so the behaviour change is reviewable in the history.
    exit=1

One difference, and it is not a trace. The traces are byte-identical: the
first 16 hex digits of a sha256 over the `cells` object as canonical JSON,
`json.dumps(cells, sort_keys=True, separators=(',', ':'))`, are
`e1ee3944728a35be` for `golden.json` (recorded on 3.10.12) and for a fresh
`collect()` on 3.13.18 alike; the command is under Verification. The exit 1
was the interpreter line alone.

How long it had been so, from the history. `golden.json` was recorded at
62db030 (2026-12-19 19:54 -0700, which is 2026-12-20 02:54Z) with
`"python": "3.10.12"`, and no later commit has touched it. Entries 47-50 all
first appear in efdef86 (2026-12-22), where `golden.json` still says 3.10.12
and `benchmark.py` still puts the version into `diff()` (its lines 58-60).
Which interpreter produced them: entry 48 states CPython 3.12.16, where its
memory constants were measured; entry 47 moved `test_estimators.py` to
`random.binomialvariate`, which exists from Python 3.12, and entry 49 ran
that suite on twelve seeds, so neither ran on 3.10; entry 50 carries no
interpreter record of its own. Each of 48, 49 and 50 reports "twelve gates
pass". Those are `regress.py`'s property gates, which the benchmark's own
docstring and FINDINGS 21 say "cannot see a changed execution path that
still satisfies the property"; the benchmark was not among them (entry 52),
none of 47-50 mentions it, and on 3.12 it would have exited 1 whatever the
traces did. So over exactly the window in which 49 rewrote
`test_estimators.py` and 50 rewrote `remeasure.py`, the one instrument built
to notice a changed execution path could not have said so with its exit
code. A reader who went past the first line would still have found the trace
lines printed under the interpreter line; no entry quotes such a run.

### The fix

- `diff()` reports trace differences and nothing else: NEW or MISSING cell,
  `solved`/`sum_t`, six of the eight per-level fields (`t`, `carry`,
  `minlen`, `buckets`, `chosen`, `M_bits`; `lvl` is the level's position and
  the per-level `sum_t` the running total of `t`, and neither is compared,
  as before), the level count. The interpreter is not a trace and no longer
  appears in its output.
- `python_known(old, version=None)`: true iff the version (default: the
  running interpreter) is the one `golden.json` was recorded with or is in
  its `python_verified` list; tolerates an absent `python` key and an absent
  or null list.
- `main()` decides on the traces first, then on the interpreter:

      traces differ, any interpreter      BENCHMARK CHANGED: N trace           1
                                          difference(s), up to 40 lines; if
                                          the interpreter differs too, ONE
                                          note line after them saying the
                                          trace lines are the finding
      identical, recording interpreter    BENCHMARK OK (wording unchanged)     0
      identical, in python_verified       BENCHMARK OK ... (python X, in       0
                                          python_verified; recorded on Y)
      identical, interpreter unknown      BENCHMARK OK ... on python X         0
                                          (recorded on Y; not yet in
                                          python_verified -- run
                                          --accept-python to record it)
      no golden.json                      message on stderr, nothing written   2

  `BENCHMARK OK` is never printed when a trace differs.
- `--accept-python`, after the same trace comparison: appends the running
  interpreter to `python_verified`, rewrites the file with the same
  `json.dump(indent=1, sort_keys=True)` as `--record`, and changes nothing
  else -- `python`, `seed` and `cells` are byte-identical before and after.
  It refuses, writes nothing and exits 1 if any trace differs. If the
  interpreter is already listed or is the recording one it prints the
  `BENCHMARK OK` line the plain check would print, so its output says the
  traces were compared, then "nothing written", and exits 0; it is mutually
  exclusive with `--record`.
- The docstring's original paragraphs are kept, since FINDINGS 21 paraphrases
  them, with one parenthetical added to the first: "the gates in regress.py
  check properties" stops being the whole truth once entry 52's
  `golden-trace` gate runs this pin from inside the runner. With the
  parenthetical in place, "every one of them passed" would count
  `golden-trace` among the gates that passed while the claims were wrong, and
  it did not exist then, so that clause now reads "every one of those
  property gates passed". FINDINGS 21 carries the same parenthetical and the
  same clause. A new paragraph states the verdict rule.
- `architecture.md`'s benchmark paragraph, exact when written (104 lines,
  `--record` the only flag), now states the exit semantics, `--accept-python`,
  and the file's length as measured here, 166 lines.

Why append rather than re-record on the new interpreter. `--record` on 3.13
also goes green, and it discards that the baseline was recorded on 3.10,
which cannot be re-established once no 3.10 is to hand. The list is strictly
more information -- the traces, the interpreter that made them, and every
interpreter since found to reproduce them -- which is how the rest of this
record is kept. `python` stays the recording interpreter for the same reason.

Built and verified in a container on CPython 3.13.18 against main at entry
50. The session that found the defect on the pc reports the same identity
on CPython 3.12.16; that is reported from there, not measured here.

### Verification

`bench/test_benchmark.py` (new) drives `main()` through `sys.argv` with
`collect()` replaced by the recorded trace itself, perturbed where a case
needs a difference, and `GOLDEN` pointed into a temporary directory, so the
real `golden.json` is only read -- for the fixtures, and for the sha256 taken
before and after -- and never written. Fourteen cases: same, other, verified,
perturbed, both, accept, refuse, missing, known, diff, cap, record, flags,
untouched.

    $ time python3 bench/test_benchmark.py; echo exit=$?
    ...
    ok    untouched: bench/golden.json sha256 unchanged (f8a6eb1deccf0f36)

    62 checks over 14 cases pass

    real	0m0.124s
    user	0m0.049s
    sys	0m0.036s
    exit=0

The instrument first, since a self-test that also passes against the old
code has tested nothing: the same file against `bench/benchmark.py` as
committed at entry 50, in a scratch copy of the repository, ends

    28 of 53 checks FAILED over 14 cases:
      other: exit 0
      ...
      perturbed: one trace difference
      both: the count is 1: the interpreter is not counted as a difference
      ...
      accept: rerun prints the OK line first: the traces were compared
      ...
      flags: both flags: argparse exit 2, file untouched
    exit=1

(53 rather than 62 because the `python_known` truth table is skipped when
the function is absent.) The session that wrote the self-test reports that
its first version raised instead of failing on two of those checks -- the
ordering check through `str.index`, the `known` case through an attribute
error -- and that both now fail as checks; the guards are in the file.

The traces, and the benchmark itself, real `golden.json`, this interpreter,
from the repository root. The first line of output is `golden.json`, the
second a fresh `collect()`, the third their equality:

    $ python3 -c "import hashlib, json, sys; sys.path.insert(0, 'bench')
    import benchmark as b; h = lambda o: hashlib.sha256(json.dumps(o['cells'],
    sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:16]
    g = json.load(open(b.GOLDEN)); n = b.collect()
    print(h(g), g['python']); print(h(n), n['python']); print(h(g) == h(n))"
    e1ee3944728a35be 3.10.12
    e1ee3944728a35be 3.13.18
    True

    $ python3 bench/benchmark.py; echo exit=$?
    BENCHMARK OK: 12 traces, 80 levels, byte-identical behaviour on python 3.13.18 (recorded on 3.10.12; not yet in python_verified -- run --accept-python to record it)
    exit=0

`--accept-python` on a scratch copy of the repository, twice (the copy's
path is shortened to `...` below; nothing else is edited):

    $ python3 bench/benchmark.py --accept-python; echo exit=$?
    BENCHMARK OK: 12 traces, 80 levels, byte-identical behaviour on python 3.13.18 (recorded on 3.10.12)
    recorded python 3.13.18 in python_verified of .../c_accept/bench/golden.json: ['3.13.18']
    exit=0
    $ python3 bench/benchmark.py; echo exit=$?
    BENCHMARK OK: 12 traces, 80 levels, byte-identical behaviour (python 3.13.18, in python_verified; recorded on 3.10.12)
    exit=0
    $ python3 bench/benchmark.py --accept-python; echo exit=$?
    BENCHMARK OK: 12 traces, 80 levels, byte-identical behaviour (python 3.13.18, in python_verified; recorded on 3.10.12)
    python 3.13.18 already in python_verified of .../c_accept/bench/golden.json; nothing written
    exit=0

The copy's `golden.json` differs from the real one by exactly three added
lines, `"python_verified": ["3.13.18"]` after the `python` line; `python`,
`seed` and `cells` compare equal; its sha256 after the second run equals its
sha256 after the first. The real `golden.json` is unchanged throughout,
sha256 `f8a6eb1d...617e8`. `regress.py`: 13 of 13 pass in 13 s (entry 52
has the run).

### Found, not fixed

- The benchmark traces through `analysis/trace.py`'s `run()`, not through
  `src/sieve_modes.py`'s `trial()`, which README says everything else
  imports. Entry 19 removed the tracer's private copy of `collimate` ("there
  is one code path"); the level loop around it is still the tracer's own,
  beside `trial()`'s -- `trial()` has an `if not out: break` that `run()`
  lacks, for one. Identical traces across interpreters say nothing about
  whether the two loops agree; that comparison has not been written down.
- `python_verified` lists only interpreters on which someone has run
  `--accept-python`. The real `golden.json` in this change lists none:
  recording 3.12.16 (the pc) and 3.13.18 (this container) is a deliberate
  run per machine, left for Mason. Until then the benchmark's OK line on
  those machines ends "not yet in python_verified", which is the truth.

Files: `bench/benchmark.py`, `bench/test_benchmark.py` (new), `README.md`
(benchmark row, new self-test row), `FINDINGS.md` section 21 (limitation
paragraph, and the parenthetical on the property gates), `architecture.md`
(benchmark paragraph).

## 52. The property runner never ran the behaviour pin, and its README row
## was stale (2026-12-22)

Two facts about `regress.py` that the record did not state.

The benchmark sat outside the runner. `regress.py` had no gate for
`bench/benchmark.py`; it is a separate script with its own exit code, and
nothing ran it. So "twelve gates pass" in entries 48, 49 and 50 was true of
twelve property gates and said nothing about the one behaviour pin -- which,
by entry 51, would have exited 1 on their interpreter in any case. The two
defects covered for each other: inside the runner the pin would have been
red on every 3.12 run; outside it, nothing required it to be run, and none
of entries 47-50 mentions it.

The README row was wrong on its own terms. Written at 62db030 (2026-12-20
02:54Z), it read "Ten property gates (determinism, bit accounting,
feasibility, closed form, estimator recovery, grid refusal, coverage, bias,
bracket agreement)":
ten counted, nine named (`mechanism` missing), and not the names `--list`
prints. The history behind it, from `git log -S`: `se-coverage` was in the
first commit of `regress.py`, 6307922, and was renamed `percentile-coverage`
eight minutes later at f8852f6 (both 2026-12-19, before the row was
written); `kinked-coverage` became `kinked-bias` at 204699a the same day;
entry 48 (efdef86, 2026-12-22) added `memory-model` and `memory-refusal`,
making twelve, and the row stayed at ten. Entry 47's "regress.py's ten gates
still pass" was the right count for its time, and 48-50's "twelve" likewise;
README never moved.

`architecture.md` says the same in its own words: "Property gates
(`regress.py`, 227 lines) assert ten properties", ten counted and the ten
names `--list` printed then, and "`bench/benchmark.py`, 104 lines" with
`--record` as its only flag. Written at 4f99923 (2026-12-20 04:44Z, under
two hours after 62db030), it was exact for that commit -- `git show
4f99923:regress.py | wc -l` is 227 and the benchmark 104 -- and it, too,
never moved: at entry 50 `regress.py` was 330 lines with twelve gates.

### What changed

A thirteenth gate, `golden-trace`, directly after `bracket-agreement`. It
imports `bench/benchmark.py`, loads `golden.json`, calls `collect()` and
`diff()`, and reports trace differences and nothing else:

    FAIL  golden-trace  <s>  N trace difference(s), first: <cell> level <l>: <field> a -> b

If `benchmark.py` lacks `python_known` -- the pre-51 file -- the gate does
not run the comparison; it FAILS with "bench/benchmark.py predates CHANGELOG
51 (no python_known): the gate would fail on the interpreter line, not on a
trace". A gate that could fail for the reason entry 51 exists to stop would
be entry 51 over again, one directory up.

The gate loads `bench/benchmark.py` by path
(`importlib.util.spec_from_file_location`), so the file it ran is the one
beside `regress.py` whatever `sys.modules` holds. That file does `from trace
import run`, meaning `analysis/trace.py`, which shadows the stdlib `trace`
module by `sys.path` order alone. Were the stdlib module already imported in
the runner's process -- no gate does so today -- the import would raise, and
the gate would FAIL on an ImportError rather than on a trace. It checks
`sys.modules` first and says so instead; both FAIL lines are under
Verification.

The gate carries no interpreter note on PASS. A PASS line has nowhere to put
a caveat, and a caveat printed on every run is not read; the note stays in
`bench/benchmark.py`'s own OK line, which says whether the running
interpreter is in `python_verified`. So running `python3 bench/benchmark.py`
directly is still worth doing on a new machine, until `--accept-python` has
been run on it once; after that the gate and the benchmark say the same
thing.

README's `regress.py` row now reads thirteen gates -- twelve property gates
and `golden-trace`, which runs the behaviour pin -- and lists the names
`regress.py --list` prints; the `bench/benchmark.py` row states the exit
semantics from entry 51; a row for `bench/test_benchmark.py` follows it.
`architecture.md`'s gates paragraph reads twelve properties, names the
thirteenth gate as the benchmark's trace comparison, and gives the file's
length as measured here, 370 lines; its benchmark paragraph is under entry
51. A count of "thirteen property gates" would file `golden-trace` under the
heading both entries distinguish it from, so neither document says that.

The same document's simulation paragraph gave `src/sieve_modes.py` as 242
lines, exact at 4f99923 (`git show 4f99923:src/sieve_modes.py | wc -l` is
242) and stale since; it now reads 320, as measured here, and the four names
it says the file exports (`collimate`, `collimate_fast`, `level_t`, `trial`)
are still its four top-level `def`s. With that, every length
`architecture.md` states was re-measured for entries 51 and 52:
`bench/benchmark.py` 166, `regress.py` 370, `src/sieve_modes.py` 320,
`analysis/disttest.py` 152, each equal to `wc -l` here.

### Verification

    $ python3 regress.py --list | wc -l
    13

with `golden-trace` the last line, after `bracket-agreement`, locking
"CHANGELOG 51: the 12 golden traces (80 levels) in bench/golden.json
reproduce byte-identically; an interpreter change alone is not a
difference". The full run, CPython 3.13.18, nothing else running:

    $ python3 regress.py; echo exit=$?
       PASS  determinism            0.0s
       PASS  bit-accounting         0.9s
       PASS  mechanism              0.9s
       PASS  feasibility            1.2s
       PASS  closed-form            5.5s
       PASS  estimator-recovery     0.0s
       PASS  memory-model           0.0s
       PASS  memory-refusal         0.0s
       PASS  grid-refusal           0.0s
       PASS  percentile-coverage    3.6s
       PASS  kinked-bias            0.5s
       PASS  bracket-agreement      0.1s
       PASS  golden-trace           0.1s

      0 failed, 0 known-broken, 0 unexpectedly passing   (13s)
    exit=0

The gate fails for a trace, measured on a copy of the repository (never the
real `golden.json`) with one field of one pinned level changed,
`n24_b22_L9_deferred/mask` level 5 `minlen` 13 -> 14, the only line by which
the copy's `golden.json` differs from the real one (`diff` shows `827c827`);
an audit hook on the copy's run, on the `exec` and `open` events, lists
exactly one `benchmark.py` executed and one `golden.json` opened, both under
the copy's path:

       FAIL  golden-trace           0.2s  1 trace difference(s), first: n24_b22_L9_deferred/mask level 5: minlen 14 -> 13

      1 failed, 0 known-broken, 0 unexpectedly passing   (12s)
    exit=1

(`diff()` prints recorded -> fresh, so the perturbed value comes first.) The
copy's `bench/benchmark.py` on the same file: `BENCHMARK CHANGED: 1 trace
difference(s)`, the same line, then the one interpreter note, exit 1. The
gate refuses the pre-51 `benchmark.py`, measured on a copy with that file
restored from entry 50's commit and everything else as here:

       FAIL  golden-trace           0.0s  bench/benchmark.py predates CHANGELOG 51 (no python_known): the gate would fail on the interpreter line, not on a trace

      1 failed, 0 known-broken, 0 unexpectedly passing   (11s)
    exit=1

The stdlib `trace` hazard, forced by importing that module before the runner
starts, from the repository root; the PASS lines are elided and the
repository's own path is shortened to `...`:

    $ python3 -c "import trace, runpy
    runpy.run_path('regress.py', run_name='__main__')"
    ...
       FAIL  golden-trace           0.0s  stdlib trace already imported (/usr/local/lib/python3.13/trace.py); bench/benchmark.py's `from trace import run` needs .../analysis/trace.py

      1 failed, 0 known-broken, 0 unexpectedly passing   (12s)
    exit=1

The same command against a copy whose `regress.py` gate imports `benchmark`
by module name, with no check, is the failure that line exists to name:

       FAIL  golden-trace           0.0s  ImportError: cannot import name 'run' from 'trace' (/usr/local/lib/python3.13/trace.py)

      1 failed, 0 known-broken, 0 unexpectedly passing   (11s)
    exit=1

The real `golden.json`'s sha256 is
`f8a6eb1deccf0f36972322ca61f9e340ea017143f7189d1fddf5f95f83a617e8` before
and after every run above.

### Found, not fixed

- `main()`'s slow set still reads `{"closed-form", "se-coverage"}`.
  `se-coverage` has not existed since f8852f6 (2026-12-19), so `--quick`
  skips one gate rather than two and runs the coverage gate it was written
  to skip. Measured, three `--quick` runs after the full run above: each
  prints `SKIP  closed-form` and skips nothing else; `percentile-coverage`
  runs in them at 6.7 s, 3.5 s and 4.6 s (3.6 s in the full run), the whole
  at 13 s, 7 s and 9 s against the full run's 13 s. Correcting the name
  changes what `--quick` does, so it is recorded here rather than folded in.

Files: `regress.py`, `README.md`, `architecture.md` (gates paragraph, and
the `src/sieve_modes.py` length in the simulation paragraph).
