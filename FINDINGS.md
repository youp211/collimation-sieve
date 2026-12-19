# Findings

All results are about the simulator in `src/`, which is **not** a faithful
model of Kuperberg's collimation sieve (see README scope note). Figures are
from runs on 2026-12-19 totalling roughly 800,000 trials.

## Signal, reviewed 2026-12-19

Sixteen sections. Six are about the simulator, six are about measuring it, four
are superseded, seven more claims are retired outright. The honest accounting:

| | count | what it is |
| --- | --- | --- |
| Zero-parameter results | 2 | the closed form; infeasibility iff max sum(t) < n |
| Measured and bounded | 4 | policy nulls, correctness requirements, curve shape, time-memory direction |
| Method results | 6 | constraints on all future measurement, not overhead |
| Superseded | 4 | true as measured, subsumed later |
| Retired | 7 | wrong |

**The one pattern worth carrying out of this.** Every durable result is exact
and integer-valued -- a ceiling, a sum of bits, a count of levels. Every
retracted result came from fitting a continuous model to a quantized system:
the power laws, the `T x M^k` invariants, `A = n`, the `n/t_bar + c` query law,
two inflation factors fitted to a defect that was not in the scale, and a
+0.044 bias that turned out to be grid spacing. Not one of them failed because
the statistics were done badly. They failed because a continuous fit was the
wrong instrument for a system that moves in whole bits.

That also explains the method half of the list. Half the day went to learning
how to measure rather than what is true -- and the measurement findings are the
ones that transfer, because they say which instruments can be trusted on an
integer grid and which cannot.

**What is actually load-bearing right now:** sections 12 and 9. Everything else
is either support for them, a constraint on how to look, or a record of what
not to try again.

## Strength of evidence, reviewed 2026-12-19

Reviewed against what was measured, not against what was claimed when it was
measured. Sections below are kept in their original order; demoted claims
carry an inline note rather than being moved or deleted.

**Tier 1 — zero free parameters, mechanism instrumented**

| Claim | Basis | Section |
| --- | --- | --- |
| `L_min = ceil(n / floor(log2 budget)) + growth`, and deferred attains it exactly | 29 of 30 cells, n 16-36, bits/level 4, 5 and 6 | 12 |
| Infeasible exactly when max `sum(t) < n` | 48 of 48 cells, two problem sizes | 9 |

**Tier 2 — measured, bounded, mechanism known**

| Claim | Basis | Section |
| --- | --- | --- |
| Policy variants indistinguishable | ~500k trials, Bonferroni p=1.00, under-dispersed, bounded under 0.04 levels | 1 |
| Carry must accumulate; levels must be atomic | Each verified by the defect it caused and the fix that removed it | 3 |
| Greedy is non-monotonic in budget, deferred is not | Out-of-sample replication at 5,000 seeds/cell; deferred's decrease bounded under 0.0017 | 16 (CHANGELOG) |

**Tier 3 — stands, but restated or qualified**

| Claim | Qualification |
| --- | --- |
| `budget50` at n=28, L=10 | **18.11 [18.01, 18.30]**, percentile. Three independent runs gave 18.06, 18.109, 18.266, all inside it. The symmetric +-SE form was the defect; see section 15. |
| Time-memory product not conserved | Direction robust across every run. But the figures come from the windowed estimator, which section 7 measures as +0.55 biased. A slope-dependent bias does not cancel in an L9-L10 difference, so the magnitudes are suspect even though the sign is not. Re-measure with `strict_crossing` before quoting any number. |

**Not established, and should not be cited**

- Anything in Retired below.
- Sections 5 and 6 as originally worded (see their inline notes).
- The query law in the form `L_min = n/t_bar + c` (sections 10, 11) -- superseded by 12, and partly an arithmetic identity.
- Any claim about collimation sieves, CSIDH or isogeny cryptography. Every result here is about this simulator.

## Provenance

Commits, as recorded by git:

| Commit | Recorded | Contents |
| --- | --- | --- |
| `41d2d76` | 2026-12-19 10:06 | first validated crossing |
| `d884ab3` | 2026-12-19 10:51 | validation suite; SEs understated |
| `955b4ec` | 2026-12-19 17:46 | floor is arithmetic, 48/48 |
| `a0d3ee5` | 2026-12-19 17:53 | query law, slope measured |
| `9fba4e5` | 2026-12-19 17:55 | t_bar drift; law partly definitional |
| `16b815a` | 2026-12-19 18:05 | closed form, 29/30, zero parameters |

**Gap in the record.** Tags `v0.3` and `v0.4` both point at `41d2d76`. Every
result in Tier 1 -- the strongest evidence in the project -- is committed but
**neither tagged nor timestamped**. Signing a tag over `16b815a` is the
outstanding provenance action.

## Established: results about the simulator

### 9. The floor is arithmetic, and the carry finding is mechanistically explained

Solving requires the cleared bits to sum to n across the available levels.
Instrumenting the per-level `t` schedule (analysis/mech.py) shows that
"never solves" coincides with "max achievable sum(t) < n" in **48 of 48
cells** across n=20 and n=24 -- no statistics required.

    n=24 L=8   deferred ceiling 23, target 24  -> dead at every budget
    n=20 L=8   deferred ceiling 18 at b<=15, 20 at b>=16
               floor sits exactly where the ceiling crosses n

This demotes finding 5 (deferred carry). Deferred refuses to overshoot, so
its schedules are flat by construction -- it can never take a 5 where greedy
can. Monotonicity is not emergent, it is what the rule does; and the lower
ceiling is what the rule costs. Stated with the schedules visible, "deferred
buys monotonicity and pays with a floor" is close to tautological. The
statistics and the replication were sound; what they measured is arithmetic
about a bookkeeping heuristic of ours, not a property of collimation sieves.

Greedy's non-monotonicity (finding 7 / CHANGELOG 16) has the same
explanation: mean sum(t) runs 19.79 / 19.56 / 19.87 at budgets 16 / 17 / 18,
so the solve-rate dip tracks a dip in bit accumulation.

#### The warm-up hypothesis, refuted

Every schedule begins (0, 0) because lists start at length 2 and collimation
cannot begin until they reach budget size. This was initially called waste.
It is not. Holding total queries fixed at 256 and trading leaf-count for
leaf-length (analysis/warmup.py):

    k=2   256 leaves  8 levels   n=20 b=18 greedy 0.877
    k=4   128 leaves  7 levels                    0.837
    k=8    64 leaves  6 levels                    0.073
    k=16   32 leaves  5 levels                    0.000  (infeasible)

Productive levels hold at ~6 across k=2..8; the growth levels sit on top of
them rather than displacing them. Buying leaf-length removes levels
one-for-one from the total and loses productive capacity. There is no free
lunch in initialization: the binding constraint is total queries, which is
the algorithm's own cost metric. At 256 queries n=28 is infeasible under
every split and budget tested.

#### Open: the query law

The mechanism suggests max sum(t) ~ (productive levels) x (bits per level),
with productive levels ~ log2(Q) - c, hence Q ~ 2^(n / t_per_level + c).
At n=20, b=18 this predicts ~223 queries against 256 observed. Untested.


### 12. Closed form: deferred hits the arithmetic bound exactly

Findings 10 and 11 fitted a continuous curve to a quantized quantity.
L_min is an integer count of levels, and bits cleared per level is
floor(log2 budget), also an integer. The closed form is therefore a ceiling,
with NO free parameters:

    L_min = ceil(n / floor(log2 budget)) + growth        growth: greedy 2, deferred 3

Measured at the two decisive levels per cell (the prediction must succeed and
one below it must fail), over n in {16..36} and budgets spanning
floor(log2 b) = 4, 5 and 6:

    deferred    29 of 30 exact
    greedy      17 of 30

The budget term is exercised, not assumed: at n=36 deferred needs L = 12, 11
and 9 as bits-per-level steps 4 -> 5 -> 6, which is exactly
ceil(36/4)+3, ceil(36/5)+3, ceil(36/6)+3.

#### Why the earlier fits failed

t_bar was measured at 3.2-3.9, which is a MEAN over levels including
truncated ones. The underlying per-level t is exactly floor(log2 budget) = 4
in the unconstrained regime. Fitting the mean of a quantized variable is why
no log constant worked -- the residual was an averaging artifact, not a
missing term. Quantizing correctly removes both free parameters.

#### The inversion

This reverses the morning's framing twice. Deferred -- the conservative rule
-- achieves the arithmetic bound on levels exactly. Greedy does not: despite
clearing MORE bits on some levels, its opportunistic carry spending
overshoots and starves the next level, so it fails to reach the bound in 13
of 30 cells, concentrated at budgets where the fractional part of
log2(budget) is small (18) or where bits-per-level is highest (70).

So the finding is not "deferred buys monotonicity and pays with a floor".
It is: **deferred is optimal in levels and greedy is not.** Greedy is one
growth level cheaper when it works, and unreliable about working.

The single deferred miss (b=48, n=36) is the formula over-predicting by one,
i.e. conservative, not a failure of the bound.

#### Scope, unchanged

These are still our two carry heuristics in a model that scales 2^(n/4)
against the real sieve's 2^O(sqrt n). The closed form describes this
simulator. Nothing here transfers.


### 1. Policy variants are statistically indistinguishable

Three scheduling policies — `blind` (no free growth), `grow` (keep all sums
while the tensor product fits the budget), `paired` (pair vectors by
complementary dominant low-bit residue) — show no measurable difference.

Across 120 matched cells per comparison, every pairwise Bonferroni-corrected
p-value is 1.00, and the z-distributions are *under*-dispersed: 2 cells above
|z| > 1.96 against a chance expectation of 6.0, none above 2.58 against 1.2.
Aggregate differences in the threshold measure are bounded under ~0.04 levels
at 95%.

Under uniform random labels, residue pairing is a relabeling of which vectors
meet, so an identical output distribution is the expected result rather than a
surprising one.


### 3. Two correctness requirements of the model

- **Fractional bit accounting must carry.** Computing `t = floor(log2(product /
  budget))` independently per level discards the fractional bit every time.
  Powers of two are the only budgets where that fraction is identically zero,
  so every other budget bleeds 2-3 bits across a run and fails to clear `n`.
- **Levels must be atomic.** Pairs within a level can have different survivor
  counts, hence different products, hence different `t`. Taking the modulus
  from one pair lets the pool go moduli-inconsistent while the code treats it
  as uniform.


### 4. The solve curve has two regimes

Monotone in budget but not logistic: measured local slopes of `logit(rate)`
against `log2(budget)` run 21, then 4, then 10 across one transition. Below the
transition the system is capacity-limited (steep); above it, lumpiness-limited
(shallow plateau). The rate can *fall* as budget rises -- 0.900 at b=16 to
0.787 at b=17 -- because `log2(16)` is exactly 4, so the carry is zero and the
schedule is smooth, while b=17 dumps an extra bit into one level (3,5,1,4,4,3).
Clearing 5 bits starves the next level, which then manages 1.

Budget is therefore a confounded axis: it sets capacity and warm-up length at
once. Mean warm-up levels move non-monotonically with budget -- 1.25 at b=8,
peak 3.23 at b=10, 2.05 at b=16, 2.40 at b=17, flat 2.00 above b=25.


### 2. The time-memory product is not conserved

`c = levels + log2(budget50) - n/4` rises with the level count in every run,
every variant and every n. Representative, n = 28, windowed estimator:

| variant | c at L9 | c at L10 | spread | verdict |
| --- | --- | --- | --- | --- |
| blind | 6.759 | 7.288 | 0.529 | not conserved, z 28.3 |
| grow | 6.742 | 7.258 | 0.516 | not conserved, z 30.6 |

Measured spreads range 0.5 to 2.3 against a known grid bias of 0.086, so the
direction and existence are robust. Memory is worth strictly more than queries:
trading queries for budget costs total work.

> **Re-measured 2026-12-19 with `strict_crossing`** (analysis/remeasure.py),
> two-pass, 2,000 seeds per deepened budget, seeds disjoint from everything
> above:
>
> | variant | c at L9 | c at L10 | spread |
> | --- | --- | --- | --- |
> | blind | 6.716 | 7.191 | **+0.475** |
> | grow | 6.714 | refused | -- |
>
> The direction is confirmed with the estimator that refuses coarse grids.
> The original spread of 0.529 was ~11% high, so the windowed bias partly
> cancelled in the difference after all -- the claim was imprecise, not wrong.
>
> `grow` at L10 was REFUSED: the deepened window 16-18 failed to bracket 0.5.
> No cross-level comparison for `grow` exists yet.
>
> **Do not quote the intervals.** See the note below.


## Established: results about measuring it

These cost roughly as much of the day as the ones above and constrain
every future measurement, so they are findings, not overhead.

### 16. The crossing bias is a grid artefact, and the grid cannot be refined

Two predictions, fixed before running (analysis/biasprobe.py), both held.

**BCa does not fix it.** The bias-correction term comes out at z0 = +0.010 --
indistinguishable from zero. Resampling preserves the kink, so every bootstrap
replicate carries the same bias, and the bootstrap cannot see a bias it also
has. BCa coverage 0.843, no better than the plain percentile interval. No
resampling-based correction can work here, which rules out the method that
section 15 named as the remedy.

**The bias is entirely grid spacing.** Shrinking the grid step on synthetic
data, where fractional budgets are possible:

    step 1.000   bias +0.0440
    step 0.500   bias +0.0056
    step 0.250   bias -0.0072
    step 0.125   bias -0.0008

It is not a property of the estimator. It is interpolation across a one-unit
bracket that spans the kink.

#### The consequence is structural

Real budgets are list sizes, hence integers. **The grid cannot be refined
below step 1.** So on every real cell the crossing carries an irreducible
**+0.044** bias, and neither a better interval nor a bias correction touches
it. It is a systematic to be declared, not removed.

Materiality, which is the saving grace:

- Section 2 is unaffected. A +0.044 shift at b50 ~ 18 moves log2(b50) by
  0.0035 and the L9-to-L10 difference by ~0.001, against a spread of +0.47.
- The validated crossing is affected at the margin: 18.11 [18.01, 18.30]
  should be read as pointing nearer 18.07 once the bias is subtracted.

#### What this settles about method

Crossings were the instrument for the fitted laws, every one of which is now
retired. The surviving Tier 1 results -- the closed form and the exact zeros --
are integer-valued and need no interpolation at all, which is precisely why
they have no free parameters and no bias term. The lesson is not that the
estimator is bad; it is that a quantity which has to be interpolated off a
coarse integer grid should not be the primary instrument when an exact
integer quantity is available.

Use crossings only where nothing exact exists, and quote them with the
declared +0.044.


### 15. It was never a scale problem. It was the interval's shape.

The bootstrap was built to recover bracket-selection variance that the delta
method was assumed to miss. It recovers none:

    curve                 delta SE   boot SE   ratio
    logistic                 0.097     0.093   0.957
    kinked (as measured)     0.071     0.071   0.993

600 replicates. So the hypothesis behind CHANGELOG 16 and section 13 -- that
the frozen bracket hid variance -- is **wrong**. The magnitude was right all
along, which is why no inflation factor worked: 1.24x, then 1.15x, both fitted
to a defect that is not in the scale.

What is wrong is the SHAPE. The sampling distribution of the crossing is
skewed, because the bracket quantizes it, so a symmetric `+-1.96 SE` interval
misses on both tails unevenly. Percentile intervals fix it:

    curve                 delta    boot SE   boot percentile
    logistic              0.895      0.897   **0.945**
    kinked                0.830      0.832     0.873

#### Confirmed on the real cell

Three independent two-pass measurements of `blind`, n=28, L=10, on disjoint
seeds: **18.06**, **18.109**, **18.266**. The percentile interval from the
newest run is **[18.007, 18.299]** -- asymmetric, -0.10/+0.19, and it contains
all three.

Section 13 is therefore resolved, and resolved against my reading of it. The
measurements never conflicted. The intervals were the wrong shape, and a
symmetric interval centred on any one of them excluded the others.

#### The residual, and its name

On the kinked curve percentile coverage reaches only 0.873. That is not
variance either -- it is the **+0.048 bias** already measured in section 8,
about 0.68 SE, which drags coverage to roughly 0.88 regardless of how the
interval is built. No interval construction fixes a biased estimator. The
named remedy is a bias-corrected and accelerated (BCa) bootstrap, or a grid
fine enough that the kink stops dominating the local slope. Neither is done.

Real curves are kinked, so this residual applies to every real cell.

#### Restated

    blind n=28 L=10   budget50 = 18.11  [18.01, 18.30]
    c spread L9->L10  +0.47, direction certain; run-to-run dispersion in c is
                      ~0.016, so quote +-0.015, never the +-0.007 the script
                      prints from one run's percentiles

The 1.15x inflation factor is retired. `analysis/remeasure.py` now quotes
percentile intervals.


### 14. The coverage figure itself was one underpowered run

The 1.24x SE understatement quoted all session came from a single 400-replicate
study. Re-measured across seeds:

    400 reps, seed 7     0.907 +- 0.014
    400 reps, seed 11    0.907 +- 0.014
    400 reps, seed 23    0.943 +- 0.012
    1200 reps, seed 31   0.911 +- 0.008

True coverage is about **0.911**, so the understatement is **1.15x**, not 1.24x.
The original 0.887 was within ~1.7 SE of 0.911 -- noise, reported as a
measurement. Every figure derived from 1.24x is slightly overstated: the
validated crossing restates as 18.06 +- 0.104, not +-0.11.

**This sharpens section 13 rather than softening it.** If the interval is only
1.15x too narrow, then two measurements of one cell differing by 0.21 is even
less explicable as variance. Bracket selection looks systematic, not noisy.

And the synthetic harness cannot reproduce it. A gate drawing logistic data
with two grids that bracket different integer pairs finds fewer than 3 of 40
pairs disagreeing -- it passes. Real curves are kinked, so synthetic draws
understate the estimator's pathologies, the same failure already recorded for
the band-fit comparison in section 8. The bracket gate has been re-scoped to
claim only what it tests.

**Missing gate.** Reproducing section 13 needs two independent full two-pass
measurements of one real cell, compared against their own intervals. That is
minutes of compute, not seconds, and belongs in a slow tier. It does not exist.


### 13. Two measurements of one cell disagree beyond their intervals

The re-measurement of section 2 put `blind`, n=28, L=10 at **18.266 +- 0.074**
(0.085 after the 1.15x coverage correction of section 14). Section 7's validated figure for
the same cell is **18.06 +- 0.11**. Both used `strict_crossing`, both two-pass,
on disjoint seeds.

    difference 0.21, combined SE ~0.14, z ~ 1.5

They are not statistically incompatible, but the gap exceeds either interval
alone, and the cause is identifiable rather than random: the two runs bracketed
different integer pairs (17-18 versus 18-19), and section 7 already records
that SE depends on the local slope at the bracketing pair. So the coverage
problem of CHANGELOG 16 is **not repaired by any inflation factor** -- that factor
was itself estimated at this cell, and independent measurements here still
disperse by more than it allows.

Consequence for section 2: the reported `SE(c)` of 0.003-0.007 is not
credible. Propagating a realistic +-0.2 on b50 gives roughly +-0.016 on c, so
the L9-to-L10 spread is about **+0.475 +- 0.023**. The direction survives
comfortably; the |z| of 59.6 that the script printed does not mean anything.

**This is the strongest argument yet for the bootstrap.** Two honest runs of
the same protocol on the same cell differing by 0.21 is exactly what an
understated interval looks like from the outside, and no inflation factor
fitted at one cell will fix it. The bootstrap must resample and recompute the
whole two-pass procedure, bracket selection included, or it will keep
measuring the wrong variance.


### 8. Validation gate (known-failing)

`analysis/test_estimators.py` draws synthetic binomial data from a known
crossing and checks the estimators against it. Four tests: recovery, SE
coverage, grid agreement, comparative bias. Exit code is nonzero while
anything fails, so it works as a gate before any future claim.

Current state: 2 of 4 pass.

- recovery  PASS  (18.120 +- 0.042 against true 18.06; 18.131 +- 0.031 kinked)
- coverage  FAIL  (0.887 and 0.845 against nominal 0.95 -- see CHANGELOG 16)
- grid      PASS  (coarse grid correctly refused)
- bias      not yet trustworthy, see below

The coverage failure is recorded rather than fixed because the fix should
land with its own verification; a gate that passes for the wrong reason is
worse than one that fails honestly.

Test 4 cannot yet be relied on. On the synthetic kinked curve `band` scores
best (-0.003) and `strict` carries +0.041 -- the opposite of the real data,
where band showed +0.28 against the validated reference. So the kink model
does not reproduce the real pathology: the segment widths put the bend
somewhere different relative to the grid. Until that is calibrated against
the measured logit slopes, the real-data comparison is the better evidence.

Note on tag ordering: v0.3 points at 41d2d76, which predates this entry. The
snapshot it attests to carries 18.06 +- 0.09, now restated as +- 0.11.


### 7. First validated crossing, and the protocol

n=28, L=10: **budget50 = 18.06 +- 0.11** (printed +-0.09 before the
coverage study of CHANGELOG 16 corrected it). Three independent measurements agree
within one SE (fine grid 17.951 +- 0.115 at 600 seeds; coarse scan 17.978 +-
0.134 at 150; two-pass deep 18.060 +- 0.090 at 4,000 per budget). Deep against
fine is z = 0.75.

Protocol: coarse scan to locate, then put the remaining seeds on the integer
budgets that bracket it. Widening the fit is worse -- measured bias +0.55
(window) and +0.28 (band) against the reference, because the curve is not
logistic. If the scan's estimate lands within its own SE of an integer b,
deepen b-1, b and b+1; two points only when it sits cleanly between integers.

Caveat: SE does not scale as 1/sqrt(seeds). A 6.7x rise in effective trials
predicted 2.6x tightening and delivered 1.28x, because SE depends on the local
slope at the bracketing pair. The fine grid bracketed 17->18 (rate gap 0.168),
the deep run 18->19 (gap ~0.09) -- half the slope. Where the integer grid falls
relative to the crossing is not controllable and sets a floor.


## Superseded

Kept in full. Each was true as measured, and has been subsumed or demoted
by a later section; the inline notes say which.

### 5. Deferred carry is a real policy effect, sign depends on operating point

> **Demoted (2026-12-19).** There is no sign flip. The apparent reversal is
> the edge of a dead zone: deferred solves 0.000 below its floor. See 9, and
> 12 for the inversion -- deferred is optimal in levels, not merely different.

Spending the carried bit only when survivors would still fill the budget
smooths the schedule (variance 3.5 -> 2.5). n=20, L=8, 300 seeds:

| budget | greedy | deferred | delta | z |
| --- | --- | --- | --- | --- |
| 15 | 0.533 | 0.000 | -0.533 | 14.8 |
| 17 | 0.717 | 0.890 | +0.173 | 5.3 |
| 19 | 0.803 | 0.953 | +0.150 | 5.6 |

Worse on the 50% crossing, better at the 95% level (greedy needs b~21, deferred
b~18). The first policy here with both a measurable effect and a mechanism.


### 6. Deferred's capacity is a step function

> **Superseded (2026-12-19) by section 12, which it anticipated.** The
> reasoning here -- `floor(log2 b)` bits over the saturated levels -- is the
> closed form, found this morning and then rediscovered the long way via two
> fitted laws that were abandoned. Worth remembering as an argument for
> following a mechanism when it first appears.

Deferred at b=13,14,15 returns exactly 0.000 over 900 seeds with max cleared
bits = 18 at all three, against a target of 20. Derivable: `floor(log2 b) = 3`
for all three, over 6 saturated levels. At b=16, `log2 16 = 4` exactly, capacity
becomes 24, rate jumps to 0.678. A reproducible exact zero is a deterministic
boundary with no interpolation error -- a better anchor than a fitted crossing.


### 10. The query law: supported at n=32, over-predicts at n=36

Feasibility needs no solve rates, so the minimum query count is cheap to
locate: sweep L, take the smallest where max sum(t) >= n.

    L_min = n / t_bar + c

`t_bar` is the mean bits cleared per productive level, measured from the
schedules themselves, NOT fitted -- only `c` is free. Fitted on n in
{16,20,24,28}:

    greedy   b=22  L_min = n/3.48 + 1.19     residuals within +-0.22
    greedy   b=26  L_min = n/3.61 + 1.41     residuals within +-0.16
    deferred b=22  L_min = n/3.47 + 2.15     residuals within +-0.23
    deferred b=26  L_min = n/3.49 + 2.20     residuals within +-0.22

greedy at b=18 fits worst (residuals +0.51, -0.66) -- the same budget where
its schedule shows the overshoot pattern (0,0,3,5,0,...). Coherent, not noise.

#### Extrapolation, predictions frozen before the run

Applying those fits to n=32 and n=36 (analysis/extrap.py):

    n=32   4 of 4 exact hits
    n=36   1 of 4; all three misses over-predict by exactly one level

5 of 8 overall. The miss structure is one-directional -- the law never
under-predicts -- so the functional form is slightly wrong rather than the
law being wrong: something makes large n cheaper than linear-in-n implies.
The obvious candidate is that `t_bar` drifts upward with n, since more levels
let lists fill more completely, making n/t_bar(n) with a frozen t_bar
overestimate. Untested; measuring t_bar at n=36 would settle it in seconds.

#### Cost comparison, now stated in queries

Deferred needs strictly more queries than greedy at every (n, budget) tested
-- typically exactly one level, i.e. 2x the queries. That is the price of its
flat schedule, stated in the algorithm's own cost metric rather than as a
solve-rate difference.


### 11. t_bar drifts with n, and the law is partly definitional

The n=36 over-prediction is explained. `t_bar` is not constant: across
n = 20, 28, 36 it rises by 0.25-0.38, and re-predicting n=36 with `t_bar`
measured at the L actually used turns all four misses into exact hits
(4 of 4).

But two things undercut that as a success.

**The mechanism was backwards.** The hypothesis was that more levels let
lists fill more completely, so `t_bar` would rise with L. It falls with L
(mean by L: 3.594, 3.531, 3.433 for greedy b=22) and rises with n (3.391,
3.523, 3.644). The drift is driven by n, not L.

**And the L-direction is close to an identity.** A successful run has
sum(t) = n spread over the productive levels, so t_bar ~ n / productive
levels. More levels therefore means fewer bits each, by arithmetic rather
than by anything about the algorithm. That makes L_min = n/t_bar + c partly
a restatement of "total levels = productive levels + growth levels", and
part of the fit quality in finding 10 is identity rather than content.

**The fix is not predictive.** Using `t_bar` measured at n=36 to predict
n=36 is no longer extrapolation; it imports information from the target
cell. Restoring predictive power requires modelling `t_bar(n, L, budget)`
on its own, which is not done.

What survives as non-trivial: `t_bar` is CAPPED near 3.2-3.9 across every
cell measured, and the cap should come from the budget, since t per level
cannot exceed log2(product/budget). A law resting on that cap rather than
on a fitted t_bar would be predictive. Finding the right form is open.


## Retired

| Claim | Why it fell |
| --- | --- |
| `queries x budget = 2^(n/4 + 7)`, exact | Artifact of power-of-two quantization; only those budgets solved at all |
| `T x M^2` invariant | Spread improves at one n, worsens at two others |
| `T x M^4.6`, slope 0.78/level | Fitted to grid-biased crossings |
| Memory floor at budget ~13 | Log-differences hold steady rather than decaying; no asymptote |
| Variant difference at p ~ 0.00 | Stale bucketing mask plus non-atomic level |
| `A = n` in `log2(b50) = A/L + B` | Coincidence at n=28 with its L=10 cell wrongly excluded; A/n is 1.29 at n=20 |
| Product minimum near `L = sqrt(n)`, implying `2^(2 sqrt n)` | Extrapolated past the model's validity range; at n=20, L=6 solves 0.000 at every budget through 32 where the model predicted a crossing near 26 |

## Open

The capacity model `log2(b50) = A/L + B` is the best local description found:
residuals 0.03 to 0.07 in log2 units against 0.3 to 0.4 for every power law,
with one fewer parameter. But it has two free parameters per n, no cross-n
pattern resolvable from two values of n, and a measured validity boundary --
holds for L >= 8 at n = 20, collapses below, because roughly three levels go to
warm-up regardless of L.

Fitting any exponent requires every `(n, levels)` cell measured on a grid fine
enough to pass `strict_crossing` — a two-pass design, coarse scan to locate
`budget50` then a tight window around it at high seeds. Until then the drift is
characterized only by direction and rough magnitude.

Upstream of that: the model's `2^(n/4)` scaling does not match the real sieve's
`2^O(sqrt n)`. Closing that gap means rebuilding phase vectors as genuine
label-set superpositions and validating against published CSIDH-512 figures
(Peikert, eprint 2019/725). Until that is done, no result here transfers.
