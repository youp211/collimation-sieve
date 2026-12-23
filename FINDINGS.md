# Findings

All results are about the simulator in `src/`, which is **not** a faithful
model of Kuperberg's collimation sieve (see README scope note). Figures are
from runs on 2026-12-19 totalling roughly 800,000 trials.

The sieve literature addresses the dihedral hidden subgroup problem,
equivalently the abelian hidden shift problem, and CSIDH's security rests on the
group action inverse problem, which is an instance of it. Nothing here is a
statement about any of the three: the simulator has no group action, no
isogenies and no quantum state, and its `2^(n/4)` cost is exponential where the
sieve's `exp(O(sqrt(log N)))` is not.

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
the power laws, the `T x M^k` invariants, `A = n`, the `n/t_bar + c` query relation,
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
- The query relation in the form `L_min = n/t_bar + c` (sections 10, 11) -- superseded by 12, and partly an arithmetic identity.
- Any claim about collimation sieves, CSIDH or isogeny cryptography. Every result here is about this simulator.

## Provenance

Commits, as recorded by git:

| Commit | Recorded | Contents |
| --- | --- | --- |
| `41d2d76` | 2026-12-19 10:06 | first validated crossing |
| `d884ab3` | 2026-12-19 10:51 | validation suite; SEs understated |
| `955b4ec` | 2026-12-19 17:46 | floor is arithmetic, 48/48 |
| `a0d3ee5` | 2026-12-19 17:53 | query relation, slope measured |
| `9fba4e5` | 2026-12-19 17:55 | t_bar drift; relation partly definitional |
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

#### Open: the query relation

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
>
> **Re-measured 2026-12-22 (CHANGELOG 50).** The `grow` L10 refusal was the
> CHANGELOG 14 defect one budget on: 500 locate seeds put budget 18 at 0.514
> (base 20M) and 0.508 (30M), so the deep grid was 16-18, and 2,000 deep seeds
> put 18 at 0.484 and 0.483 -- every deepened budget below 0.5. `remeasure.py`
> now extends the deep grid one integer toward the crossing in that case;
> budget 19 measured 0.573 and 0.570 and the pair 18/19 brackets. Same
> commands, same seeds, both bases:
>
> | variant | c at L9 (20M / 30M) | c at L10 (20M / 30M) | spread (20M / 30M) |
> | --- | --- | --- | --- |
> | blind | 6.716 / 6.715 | 7.191 / 7.179 | +0.475 / +0.464 |
> | grow | 6.714 / 6.719 | 7.184 / 7.185 | +0.470 / +0.466 |
>
> The six cells that had bracketed on 2026-12-19 reproduce to the last digit
> of b50 and c under the new script. `grow` is now measured with the refusing
> estimator at the same spread as `blind`, so the direction stands for both
> variants. The refused entry above is kept as written. One more thing about
> the intervals: `remeasure.py` seeds its bootstrap from `hash((variant,
> level))`, which Python randomises per process, so the interval endpoints in
> REMEASURE.tsv differ run to run while b50 does not (CHANGELOG 50, found and
> left for a decision).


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

Crossings were the instrument for the fitted relations, every one of which is now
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


#### Re-measured (2026-12-22, CHANGELOG 47)

The kinked percentile figure of 0.873 above was one 600-replicate run.
Re-measured at 8,400 replicates across seven seeds: **0.896**, between-seed sd
0.0112, so 0.873 sits about 1.7 SE low. This is the error section 14 records,
one section earlier and about this same quantity.

The residual and its name do not change: it is the +0.049 bias, about 0.57 rms,
and no interval construction repairs a biased estimator. What changes is the
figure, and with it the band that `analysis/test_estimators.py` locks.

Two mechanism numbers are added, both measured over 4,000 replicates per curve
and both now printed by that gate:

- 62% of the error variance on the logistic curve is BETWEEN bracketing pairs
  (30% on the kinked curve). Each pair carries its own conditional offset,
  -0.119 for 17-18 and +0.047 for 18-19 on the logistic curve, which is
  interpolation bias rather than noise.
- corr(|error|, quoted delta SE) = -0.53 on the logistic curve and -0.56 on the
  kinked one. The SE comes from the chosen pair's own counts, so it is smallest
  exactly where the bracket lands worst. That, and not the scale, is why no
  inflation factor ever worked.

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


### 8. Validation gate (known-failing as written; see the 2026-12-22 update)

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

**Update 2026-12-22 (CHANGELOG 47 and 49).** Everything above is kept as it
was measured; none of it holds now. The suite is five tests, numbered from 0
because the gate's own instruments are checked first, and it passes on twelve
seeds with exit code 0.

- The coverage failure was a quantity nothing quotes. Since FINDINGS 15 the
  project quotes the bootstrap PERCENTILE interval, and that covers 0.951 on
  the logistic curve and 0.896 on the kinked one, the latter a known residual
  of the +0.049 bias rather than a defect (CHANGELOG 47).
- Test 4's verdict no longer comes from one crossing offset or from an
  uncalibrated curve. `analysis/slopecal.py` measures the project's own local
  logit slopes -- 29 adjacent-integer pairs over 7 cells, median 14.48, 10.3%
  below slope 5 -- and the test draws a fresh slope profile and a fresh
  crossing per replicate. Offset-averaged mean bias is ~0 for all three fits;
  the cost of a wider fit is in rms error, where strict < band < window under
  every calibration, matching the real-data ordering. The +0.041 and -0.003
  above were a symmetric curve with invented segment widths, read at one offset.
- Three gates were then found passing for the wrong reason -- recovery, grid
  agreement and the fast_boot instrument check -- each with a threshold narrower
  than the dispersion of what it bounds, and each is fixed with bands measured
  over seven seeds (CHANGELOG 49). The grid-agreement band for the kinked curve
  excludes zero: the two grids really do disagree, by +0.053.

What is claimed is the ordering of the three fits under the measured pathology,
not the magnitudes, which move with the calibration. The real-data comparison
(band +0.28, window +0.55) is no longer the only evidence, but it remains the
only evidence from the simulator itself.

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
> fitted relations that were abandoned. Worth remembering as an argument for
> following a mechanism when it first appears.

Deferred at b=13,14,15 returns exactly 0.000 over 900 seeds with max cleared
bits = 18 at all three, against a target of 20. Derivable: `floor(log2 b) = 3`
for all three, over 6 saturated levels. At b=16, `log2 16 = 4` exactly, capacity
becomes 24, rate jumps to 0.678. A reproducible exact zero is a deterministic
boundary with no interpolation error -- a better anchor than a fitted crossing.


### 10. The query relation: supported at n=32, over-predicts at n=36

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

5 of 8 overall. The miss structure is one-directional -- the relation never
under-predicts -- so the functional form is slightly wrong rather than the
relation being wrong: something makes large n cheaper than linear-in-n implies.
The obvious candidate is that `t_bar` drifts upward with n, since more levels
let lists fill more completely, making n/t_bar(n) with a frozen t_bar
overestimate. Untested; measuring t_bar at n=36 would settle it in seconds.

#### Cost comparison, now stated in queries

Deferred needs strictly more queries than greedy at every (n, budget) tested
-- typically exactly one level, i.e. 2x the queries. That is the price of its
flat schedule, stated in the algorithm's own cost metric rather than as a
solve-rate difference.


### 11. t_bar drifts with n, and the relation is partly definitional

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
cannot exceed log2(product/budget). A relation resting on that cap rather than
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

### 17. The two collimation rules are NOT equivalent

First reported as equivalent at arity 2 from 120 seeds. Re-measured at 1,000
seeds on the 10 informative cells only -- 30 of 40 were saturated at 1.000 and
carried nothing -- with Bonferroni across the tests:

    n=20 b=16 L=8 deferred   mask 0.714  interval 0.604  delta -0.110  |z| 5.19
    n=24 b=16 L=9 deferred   mask 0.284  interval 0.195  delta -0.089  |z| 4.66

Two of ten cells differ after correction, both favouring mask. The honest
bound is that any true difference is under 0.154 -- a weak bound, not
equivalence.

A single traced run (analysis/trace.py) then showed the mechanism, which the
aggregates could not: the two rules diverge at level 4 or 5 in EVERY cell,
including the ones whose solve rates agreed. The channel is `minlen` -- at
level 5 of n=20 b=16, mask leaves 10 survivors where interval leaves 14.
Survivor count feeds product, which feeds want, which feeds t and the carry,
and from there the runs are on different trajectories.

So the earlier explanation ("they diverge only at budget 16, where the carry
is identically zero") was also wrong: the trace shows the carry at b=16 running
0.00, 0.17, 0.81, 1.63. Divergence is universal; whether it changes the outcome
is cell-dependent.

### 18. Constants read off the schedules, not inverted from L_min

Reading the per-level `t` directly, n=40, arity 2, deferred, 24 seeds a budget:

    budget  log2 b  floor  growth  mean t  modal t  eff/floor
        16    4.00      4    2.00    3.22        4      0.804
        18    4.17      4    2.00    3.10        4      0.775
        24    4.58      4    2.00    3.47        4      0.868
        32    5.00      5    2.00    3.76        5      0.752
        48    5.58      5    2.00    4.44        5      0.889
        64    6.00      6    2.00    4.47        6      0.745
        96    6.58      6    2.00    5.00        6      0.833
       128    7.00      7    2.00    5.51        7      0.787

Three things, two of which correct earlier claims:

- **growth is exactly 2 at every budget**, not budget-dependent and not 3. The
  extra level in the closed form is the PARTIAL FINAL level, not growth.
- **modal t is exactly floor(log2 budget) at every budget.** The nominal rate
  is correct as the mode; only the mean sits below it.
- **the efficiency ratio is not monotonic in budget -- it tracks
  frac(log2 budget).** Sorted by fraction: 0.58 (budgets 24, 48, 96) gives the
  three highest ratios, 0.868/0.889/0.833; integer log2 (16, 32, 64, 128) gives
  the lowest, 0.745-0.804. That is the carry mechanism: a larger fractional
  part accumulates faster and grants more bonus bits, pulling the mean toward
  the mode. At integer log2 the carry never fires and nothing offsets the tail
  of 1s and 2s.

At the high-ratio budgets the gap is about one sub-nominal level per run:
budget 48 is `2:24 4:48 5:144` over 24 seeds x 9 productive levels, so
(P-1)/P ~ 0.89, matching the measured ratio.

Thin: 24 seeds, one n, one L per budget. Budget 48 showing only three distinct
t values across 216 levels is clean enough to want confirming.

**Consequence for modelling.** The constant varies WITH STRUCTURE, as a
function of frac(log2 b), not as noise about 0.8. Fitting a scale factor per
point would reproduce the numbers and erase the structure. Auto-scaling is
right for choosing where a search starts, and wrong inside a relation: a model that
adapts at every point interpolates its own data and stops being falsifiable.

### 19. The scale curve: linear to n=64, unresolved at 72

Fixed budget 64 so the whole sweep is one curve (analysis/scalecurve.py):

    n      16  24  32  40  48  56  64
    L_min   6   7   9  10  12  13  15     +1,+2 alternating per 8 bits of n

`L_min = floor(3n/16) + 3` fits all seven points exactly. It is a two-parameter
FIT, not a law: 3/16 is not derived from anything, and floor(log2 64) would say
1/6. That is a step down in evidential status from the zero-parameter closed
form of section 12.

No bend. Raising the budget changes the slope -- n/4+3 at budget 18, 3n/16+3 at
64 -- and not the shape. Both are straight lines, i.e. exponential with a small
constant, not subexponential.

**Correction (entry 56).** The measurements above stand; this inference does
not. The comparison cannot produce a bend, because the capacity floor of
Result 4 fixes the shape at any fixed budget: at fixed budget the curve is a
line whatever the budget is, and the slope is `1/log2(budget)`. A bend requires
the budget to grow with `n`; grown as `2^sqrt(n)` the same construction does
trace a `2^O(sqrt(n))` curve. "Changes the slope and not the shape" is
therefore a property of the measurement regime, not a finding about the
construction.

Against a sqrt(n) shape anchored at the same right-hand point, ours is FLATTER
through the measured range and crosses it. Extrapolated to n=257 (CSIDH-512):
ours ~2^51 queries, the sqrt(n) shape ~2^30, Peikert's published figure 2^15.7.
Three regimes, indistinguishable at n <= 64. Every measurement in this project
has been taken inside a window that cannot discriminate between them.

**n=72 resolved on dst (i7-14700K, 28 procs):** L_min = 16, which is
floor(3*72/16) + 3 = 13 + 3. The fit now holds at eight consecutive points,
16 through 72, with no bend anywhere.

    L=15   3,600 seeds   0 solves   ceiling frozen at 67 from seed 200 onward
                                    -> rate < 8.3e-4 at 95%, a hard cap
    L=16     200 seeds   2 solves   rate ~1.0e-2

The ceiling jump from L=15 to L=16 is 67 -> >=72, at least 5 bits, consistent
with the ~5.33 effective bits per level of section 18.

**Undersampling, for the third time.** L=16 had been read as "ceiling 71, one
short" from 24 seeds, and called marginal. A 1% rate yields an expected 0.24
successes in 24 draws, so 24 seeds cannot distinguish 1% from 0%. The same
error occurred at n=36 (8 and 32 seeds showed 35, 128 showed 36) and again when
the first scaleout sweep read n=40's ceiling as 37. A sample maximum from a few
dozen draws is not evidence of a ceiling; a frozen maximum over thousands is,
which is what distinguished L=15 from L=16 here.

### 20. Arity, and why its gain mostly cancels

Bits per level scale as (r-1), since vectors sit at the budget so
product = budget^r. Measured growth drops from 2 to 1 as arity rises, which was
not predicted -- the first tensor is 2^r, so at r=4 it reaches 16 immediately
and the warm-up nearly vanishes.

    r   bits/lvl   L_min (n=24 b=22)   queries r^L   ms/trial
    2       4             9               512          7.0
    3       8             5               243         18.6
    4      12             3                64         71.9

Queries fall eightfold; time per trial rises tenfold. In this regime the trade
is close to a wash. It may pay at larger L, where the L^(r-1) classical term is
weighed against a much bigger query count, but that is a claim about a regime
we have not reached.

Both collimation rules give identical query cost at every measured n, so
mask-versus-interval was never going to turn on cost.

### 21. The golden-trace benchmark

`bench/benchmark.py` pins BEHAVIOUR: the exact level-by-level trace of 12 runs
spanning solving, dead, divergent, arity-3 and arity-4 cells, both modes. 80
levels, under a second, `--record` to re-baseline.

The gates in `regress.py` check PROPERTIES, and every one of them passed while
two headline claims were wrong -- a property test cannot see a changed
execution path that still satisfies the property.

Validated against four perturbations: removing the bucket size-weighting (147
differences), an off-by-one in the interval range (99), masking t+1 bits (120).
The fourth, `<` to `<=` in the deferred threshold, produced zero differences --
honestly negative, since that branch only fires when product/2^t equals the
budget exactly, which never occurs in the pinned cells. Recorded as a coverage
gap rather than claimed as coverage.

Limitation: it pins behaviour to this Python's `random` module. `choices` and
`sample` are implementation details, so an upgrade can require deliberate
re-baselining.

An interpreter change is not itself a behaviour change, and the harness could
not tell the two apart: it counted a version mismatch as a difference and
exited 1 across entries 48-50 with all 80 levels identical (CHANGELOG 51). It
now exits 1 on a trace difference only. `python` is the version the traces were
first recorded with; `python_verified` lists every interpreter they have been
confirmed identical under, appended by `--accept-python`. Measured so far: the
12 traces are byte-identical under 3.10.12 and 3.12.16.

`bench/test_benchmark.py` pins that decision -- including a perturbed level
*and* a new interpreter, which must still print the trace difference.

### 22. The mask rule is bitwise-decomposable; the interval rule is not

Five identities, each checked numerically rather than argued:

| # | claim | mismatches |
|---|-------|-----------|
| 1 | `(s - chosen) >> t == s >> t` for survivors | 0 / 200,000 |
| 2 | `s - chosen*S == s & (S-1)` for survivors | 0 / 200,000 |
| 3 | `((a+b) & (M-1)) & mask == ((a&mask)+(b&mask)) & mask` | 0 / 200,000 |
| 4 | interval key recoverable from high bits alone | **24,470 / 50,000** |
| 5 | uniform element draw == size-weighted bucket draw | max abs dP 0.0004 (SE 0.0008) |

Identity 3 is the structural one. The low `t` bits of a sum depend only on the
low `t` bits of the addends, because carries propagate upward only. So bucket
membership can be decided on `t`-bit integers and the full n-bit sum computed
for survivors alone.

Identity 4 is why this is mask-only, and it fails *by construction*: the
interval key is `s // S`, the HIGH bits, which do depend on carries out of the
low bits. There is no corresponding decomposition for Peikert's rule. Any
speed-up from this line of work widens the gap between the two modes' running
costs without touching their statistics -- a reason to keep both measured
separately rather than picking one on speed.

Identity 5 licenses choosing the bucket BEFORE enumerating buckets: drawing a
uniform element of the m^2 product and taking its bucket gives
`P(k) = |k| / m^2`, exactly what `rng.choices(keys, weights=sizes)` gives.

**Ablation at the collimate level** (n varied, m=64, t=6):

```
     n   A current  B pick+low  C pick+full    B/C    A/B
    40      348us       159us        177us    0.89   2.19
    72      321us       151us        196us    0.77   2.13
   256      339us       153us        199us    0.77   2.21
```

Choosing the bucket first is the large effect: 2.2x, flat in n. Identity 3 adds
a further 1.3x, and that part does grow with n (0.89 at n=40, 0.75 by n=96),
saturating once the bignum is wide enough that comparison dominates. Column B
is flat at ~151us from n=72 to n=256.

**End-to-end, whole trials** -- the figure that actually matters:

```
             cell      mask  mask_fast  speedup
  n=20 b=18 L= 8     2.0ms      1.4ms     1.44x
  n=32 b=64 L= 9    22.7ms     11.7ms     1.94x
  n=40 b=64 L=10    44.8ms     24.3ms     1.84x
  n=48 b=64 L=12   182.3ms    101.4ms     1.80x
```

1.8-1.9x at n >= 32, not the 2.9x measured at the collimate level: `trial()`
carries costs the decomposition does not touch. The collimate-level number was
an honest measurement of the wrong scope.

**The relabel identities (1 and 2) are exact but worth nothing in speed** --
measured 0.97x and 1.01x, inside noise. They run over the chosen bucket only
(~budget elements), not the m^2 being bucketed. Retained for the simpler code,
not as an optimisation. They are in `mask` and `mask_fast` both, and the golden
benchmark stays byte-identical across them, which is what "exact" means here.

Implemented as mode `mask_fast`, arity 2 only; `collimate` raises on other
arities rather than silently falling back.

### 23. Where the memory actually goes, and a closed form for it

The 32x memory reduction measured at the collimate level (185.5 KiB -> 5.7 KiB,
from never building the dict of all 2^t buckets) **does not survive to whole
trials**: peak falls only 1.6x at n=32 and 1.1x by n=48, and the advantage
*shrinks* with n. The bucket dict is the peak within one collimation, never the
peak of a run, so the earlier claim that it governs what depth is reachable was
measured against the wrong denominator.

Per-level instrumentation (n=56, budget=128, L=13) locates the real peak:

```
     lvl  vectors  min len  elements  live KiB
       0     8192        2     16384     899.3
       2     2048       16     32768    1354.2
       3     1024      128    131072    5181.0  <- peak
       4      512       81     63779    2548.3
      12        2      128       256      16.4
```

Not the leaf pool and not collimation: the peak is the level where the budget
cap first binds while the pool is still wide. Vector length squares each level
(2, 4, 16, 256...) while the pool halves, so the product climbs until the cap
lands and falls monotonically after.

That makes it predictable:

```
peak elements = max over levels j of   2^(L-j) * min(2^(2^j), budget)
```

Verified against measurement at arity 2, budgets 16 to 512, L = 9, 11, 13:
exact in 15 of 18 cells, and 0.994-0.996 in the budget-64 rows -- always
*under*, so the form is a tight upper bound, exact when the cap binds hard and
slightly loose when real survivor counts fall short of the budget. The predicted
peak level matched the measured one in all 18.

A first attempt used `k = min j with 2^(2^j) > budget`, the first CAPPED level,
and failed by exactly 2x at budgets 16 and 256 while coinciding at 32 and 128.
The peak can sit at the last UNCAPPED level instead; which wins depends on
whether squaring or halving dominates at the crossing, so the max over levels is
required and the single-k form is wrong.

Consequence for planning, at ~40 B/element measured on this build:

```
    budget    128  L=20:      16,777,216 elements   ~    0.62 GiB
    budget   1024  L=20:      67,108,864 elements   ~    2.50 GiB
    budget  65536  L=20:   4,294,967,296 elements   ~  160.00 GiB
    budget  65536  L=26: 274,877,906,944 elements   ~10240.00 GiB
```

Depth is cheap and budget is expensive: L=20 at budget 128 fits in under a
gigabyte. Memory is not the obstacle to deeper runs at the budgets measured so
far, which removes the stated motivation for the bitwise work even though the
speed-up itself stands. Peikert reaches S up to 2^28 under 100 GB, which this
table puts out of reach by four orders of magnitude at L=20 -- the gap is the
eager materialisation of every leaf and level, not arithmetic.

`level_t` reads `min(len(v) for v in pool)`, a realised survivor length, so `t`
at each level depends on that whole level's contents. Depth-first evaluation --
which would hold O(L) vectors instead of O(2^L) -- is therefore blocked from
level 1 onward without changing how `t` is chosen. That is the thing to attack
for large S, and it is untested.

### 24. The schedule arithmetic gives a floor on L_min, not the curve

With budget 64 and arity 2, vector lengths run 2, 4, 16, 256 capped at 64, so
`want` is 0, 0, 2, then 6 at every later level. Running the real `level_t`
against best-case survivors -- no sampling at all -- gives the maximum `sum_t`
any seed could reach at a given depth.

At n=72 that settles two things outright:

```
     n budget   L  ceiling  needed   schedule
    72     64  14       68      72   [0,0,2,6,6,6,6,6,6,6,6,6,6,6]
    72     64  15       72      72   [0,0,2,6,6,6,6,6,6,6,6,6,6,6,4]
```

**L=14 is arithmetically impossible**: the ceiling is 68 against 72 needed, so
no seed can solve it and no amount of sampling is informative. **L=15 has a
ceiling of exactly 72**, which means a solve requires every one of the fifteen
levels to spend its full `want` -- survivors hitting the budget exactly, every
level, no shortfall anywhere. That is the mechanism behind the observed
ceiling: in 3,600 seeds the best `sum_t` was 67 and never moved after seed 200,
five bits short of a flawless run.

Checked as a predictor of L_min across all eight measured points at budget 64,
against the measured values 6, 7, 9, 10, 12, 13, 15, 16 for n = 16, 24, 32, 40,
48, 56, 64, 72:

```
     n  ideal levels  measured L_min  gap
    16         6              6        0
    24         7              7        0
    32         8              9       +1
    40        10             10        0
    48        11             12       +1
    56        12             13       +1
    64        14             15       +1
    72        15             16       +1
```

`ideal <= measured` at all eight, tight at three. So it is a **parameter-free
lower bound** that any description of the curve must respect, and it is not a
derivation of the curve.

Two hypotheses for the remaining gap both failed:

- "L_min = ideal + 1, the +1 being a spare level to absorb a shortfall" -- 5/8,
  wrong wherever the gap is 0.
- "+1 only when the ideal schedule has zero bit-slack" -- also 5/8, and
  **vacuous**: `t` is capped at `M.bit_length() - 1`, so the ceiling at
  L = ideal equals n by construction at every n. The slack is identically zero
  and could not have discriminated anything. The hypothesis was untestable as
  written, which the 5/8 result disguised as a near miss.

The gap is not arithmetic. A flawless run needs every productive level to hit
the budget, and that probability falls as productive levels multiply: four
perfect levels at n=16 is ordinary, fifteen at n=72 is not. Whether L = ideal
is reachable is therefore a rate question at a given seed count, not a property
of the schedule.

Which raises a methodological problem for FINDINGS 19. A cell is recorded as
unsolvable when no solve appears in N seeds, and N has not been constant across
the curve: n=72 L=15 took 3,600 seeds to bound at 8.33e-04, while the small-n
points were declared from far fewer. A cell solving at 1e-4 would read as
solvable at 3,600 seeds and unsolvable at 200. The eight points may therefore
not be measured at comparable sensitivity, and the 0-or-1 gap above could be
partly an artefact of that rather than a property of the sieve. The seed counts
behind each point need auditing before `floor(3n/16)+3` is read as anything but
a description of points gathered at mixed sensitivity.

### 25. The scale-curve audit, and a derivation that later failed

> **Title corrected.** The derivation claimed here is refuted at n=80
> (FINDINGS 33). The audit result -- that the 64-seed points were sound --
> stands, and is separate.

An audit of the seed counts behind FINDINGS 19 found all seven points declared
from **64 seeds**, with L_min taken as the first depth at which any one of them
solves -- max-over-seeds with no confidence attached, the estimator already
replaced for the ceiling work in FINDINGS 14. 64 seeds cannot see a rate below
about 4.7e-2, and a cell solving at 1e-2 survives undetected with probability
0.526. The n=72 L=16 cell solves at about 1e-2, so the sensitivity sat directly
on top of the rates that decide the curve.

The concern was sound and the conclusion was wrong. Re-measuring the solve rate
at L = ideal, replaying the same seed window and extending it:

```
  n=16 L= 6     64/64    rate 1.000
  n=24 L= 7     57/64    rate 0.891
  n=40 L=10     30/64    rate 0.469
  n=32 L= 8      0/20000 rate < 1.5e-04
  n=48 L=11      0/500   rate < 6.0e-03
  n=56 L=12      0/500   rate < 6.0e-03
  n=64 L=14      0/400   rate < 7.5e-03
  n=72 L=15      0/3600  rate < 8.3e-04
```

> **Corrected by CHANGELOG 39.** The band is populated. At n=28 budget=16 L=10,
> 1,500 seeds give deferred 0.0120 +/- 0.0028, greedy 0.0687 +/- 0.0065 and
> gradient 0.0650 +/- 0.0039 -- all between 1e-3 and 0.47. A cell at 0.012 reads
> as zero solves 9% of the time at 200 seeds and 30% at 100, so the
> few-seeds-suffice argument holds only where the gap holds, and the gap was
> what it was used to establish. The paragraph below describes where
> measurements had been taken, not a property of the system.

Nothing in the band 64 seeds is blind to. The rates are either near-certain
(0.47 to 1.00) or below 1e-3, four orders apart with no measured point between,
so separating them takes very few seeds and the original 64 were sufficient by
accident rather than by design. `analysis/sensitivity.py` records the seed count
and seed base with every row so no later reader has to reconstruct this.

**The cliff has a mechanism.** Before the final level is truncated by the
`M.bit_length() - 1` cap, the ideal schedule's `want` sums to more than n. That
excess is the shortfall a run can absorb and still reach n bits. Divided by the
number of productive levels -- the number of independent chances to fall short
-- it orders the eight points exactly:

```
     n  ideal  spare/level  solves at L=ideal
    16      6     1.00       yes, 1.000
    40     10     0.50       yes, 0.469
    24      7     0.40       yes, 0.891
    ----------------------- cliff -----------------------
    64     14     0.33       no,  < 7.5e-03
    48     11     0.22       no,  < 6.0e-03
    72     15     0.15       no,  < 8.3e-04
    32      8     0.00       no,  < 1.5e-04
    56     12     0.00       no,  < 6.0e-03
```

With a single threshold near 0.37:

    L_min = ideal_levels(n)      if spare/level >= 0.37
          = ideal_levels(n) + 1  otherwise

This reproduces all eight measured points with **one** parameter where
`floor(3n/16)+3` needs two, and the parameter is a threshold on a mechanistically
motivated quantity rather than a slope and an intercept. The rate ordering
within the solvable class is not monotone in spare/level (0.891 at 0.40 against
0.469 at 0.50), so the threshold predicts the class, not the rate.

**The two rules agree on every measured point and diverge immediately past
them:**

```
      n  derived  3n/16+3
     80       17       18   <- differs by -1
     88       19       19
     96       20       21   <- -1
    128       25       27   <- -2
    192       36       39   <- -3
    257       47       51   <- -4
```

n=80 is the discriminating measurement: the derived rule says L=17 solves and
the fit says it does not. One cell at a few hundred seeds settles it, since the
classes are four orders apart. If the derived rule holds, `floor(3n/16)+3` was a
two-parameter description of schedule arithmetic plus one threshold, and the
curve stops being an empirical fit.

Caveats. Everything here is at budget 64 and arity 2; the threshold has not been
tested at another budget, and `spare` depends on the budget through the per-level
`want` of 6. The threshold is calibrated on eight points with three in the
solvable class, so 0.37 is bracketed only by 0.33 and 0.40 and any value in
between fits identically. None of this touches the `2^(n/4)` versus
`2^O(sqrt n)` problem in FINDINGS 19's closing note: a better description of the
model's own curve is not evidence the model matches the real sieve.

#### 25a. The threshold is a small-n correction, not part of the relation

> **Partly withdrawn.** The asymptotic rule `L_min = ideal(n) + 1` claimed
> here is false: n=80 fails at L=17 under every carry policy tested, so
> L_min(80) = ideal + 2. See FINDINGS 33 and CHANGELOG 32. The spare formula
> and its boundedness stand; the asymptotic claim built on them does not.

Counting only full-rate levels -- those spending the whole per-level 6 bits,
excluding the partial final one -- is the better cut of the same quantity.
Five normalizations were checked against the eight classified points:

```
  full-6 / spare      solvable 0.75, 1.75, 2.00   NOT 2.75, 4.00, 6.00, inf, inf
  spare / full-6      (reciprocal of the above)
  productive / spare  solvable 1.00, 2.00, 2.50   NOT 3.00, 4.50, 6.50, inf, inf
  spare / productive  (reciprocal of the above)
  ideal levels/spare  DOES NOT SEPARATE: n=24 solvable and n=64 unsolvable
                      both sit at 3.50
```

All but the last separate the classes. The full-6 pair has a gap of
(2.00, 2.75), a margin of 1.38x, against (2.50, 3.00) and 1.21x for the
productive pair -- half again as much room around the threshold on the same
eight points, which is the reason to prefer it. A threshold of 7/3 = 2.33 sits
inside the full-6 gap and outside the productive one.

It makes no difference to any prediction. Thresholds of 2.33 and 2.70, and both
normalizations, give identical L_min at every n from 16 to 257.

The reason is structural. The uncapped schedule adds 6 bits per level after a
fixed prefix of 0, 0, 2, so the excess over n is

```
spare = (2 - n) mod 6
```

verified exactly at every n tested from 16 to 512. **Spare is bounded in
{0, 2, 3, 4} while productive levels grow like n/6**, so spare per level falls
to zero and the threshold, once crossed, is never recrossed:

```
     n  spare  productive  spare/productive
    40      4           8       0.500   solvable at ideal
    64      4          12       0.333   not
    88      4          16       0.250   not
   112      4          20       0.200   not
   160      4          28       0.143   not
   512      0          86       0.000   not
```

So the rule has no free parameter asymptotically:

    L_min = ideal_levels(n) + 1          for all n >= 80

and the threshold exists only to carve out n = 16, 24, 40, where few enough
levels are in play that a flawless run is ordinary (rates 0.47 to 1.00). The
earlier framing of this as a one-parameter model competing with a
two-parameter fit understated it: for everything past the measured range it is
a zero-parameter prediction, and the parameter covers three small-n exceptions
that are themselves explained by a bounded quantity rather than fitted.

This also makes the discriminating measurement robust. At n=80 the derived rule
says L=17 and `floor(3n/16)+3` says L=18, and that disagreement holds for every
threshold in the gap and either normalization -- nothing about the n=80 test
depends on the threshold being right.

Unchanged: all of this is budget 64, arity 2. `spare = (2-n) mod 6` has 6 in it
because the per-level want is log2(budget^2/budget) = log2(budget) = 6 at this
budget, so the modulus should become log2(budget) in general and the prefix
0, 0, 2 should change with it. Neither has been tested at another budget.

#### 25b. Budget 128 breaks the cliff and the threshold

The arithmetic generalises exactly. At every budget tested, verified at every
integer n from 12 to 160:

```
  budget  log2(b)   spare = (c - n) mod log2(b),  c as measured
      16      4        c = 0        spare in {0,1,2,3}
      32      5        c = 3        spare in {0..4}
      64      6        c = 2        spare in {0..5}
     128      7        c = 1        spare in {0..6}
     256      8        c = 0        spare in {0..7}
     512      9        c = 7        spare in {0..8}
```

`c` is derived, not fitted: it is `p - log2(b)` reduced mod `log2(b)`, where
`p` is the EXPONENT of the first squared vector length exceeding the budget
(8 for budgets 16 to 256, 16 for 512) -- equivalently the least power of two
strictly greater than `log2(b)`. Written as `2^p - log2(b)` until entry 56,
which does not reproduce the table above: at budget 64 it gives 256 - 6, where
the tabulated and verified value is 8 - 6 = 2. Spare is bounded by `log2(b) - 1` at every budget
while productive levels grow like `n/log2(b)`, so **spare per level falls to
zero at every budget**. The conclusion drawn from that here --
`L_min = ideal(n) + 1` asymptotically, at every budget -- is **false**: n=80
fails at L=17 under every carry policy (FINDINGS 33, CHANGELOG 32). Spare's
boundedness is correct; it does not bound the gap, because loss accumulates
with depth while spare does not. An earlier step-4 grid in n made spare look constant at
budgets 16 and 256; at step 1 it spans the full residue range.

**The classification half does not survive.** Measured at budget 128, 600 seeds
per cell, same seed base:

```
     n   L  predicted  rate measured
    16   6   solves     1.000      ok
    24   7   solves     1.000      ok
    32   8   solves     1.000      ok
    40   9   solves     0.918      ok
    48  10   NO         0.020      MISCLASSIFIED -- it solves
    56  11   NO         0 in 600 (< 5.0e-03)   ok
    64  12   NO         0 in 600 (< 5.0e-03)   ok
    72  14   solves     0.805                  ok
```

Two things break at once.

The threshold misclassifies n=48 L=10: full-6 per spare is 3.50, above 2.33, so
it was predicted not to solve, and it solves at 2%. The error is in the
direction of the threshold being too strict.

Worse for the framing, **the four-orders-apart dichotomy was a budget-64
artefact**. At budget 64 every measured rate was either above 0.47 or below
1e-3, with nothing between, which is what made 64 seeds sufficient by accident
and what "cliff" described. At budget 128 there is a cell at 0.020, squarely in
the gap. There is no cliff at this budget, only a steep decline.

That revives CHANGELOG 27 rather than settling it. A 2% rate is precisely the
band 64 seeds are blind to -- undetected with probability 0.526 -- so the
original scale curve's method would have classified n=48 L=10 at budget 128 by
coin flip. The audit's conclusion, that the budget-64 points were safe, still
holds for budget 64 only, and cannot be carried to any other budget.

What survives unchanged: `ideal_levels(n)` as a proven floor (FINDINGS 24), the
`spare` formula above, and the asymptotic `ideal(n) + 1`. What does not: the
threshold as a classifier, and any claim that classifying a cell is cheap.
Pending cells at budget 128 (n=64 L=12, n=72 L=14) and the budget-32 sweep will
say whether the threshold is repairable or whether the solvable class needs a
rate model rather than a boundary.

### 26. The solve condition is an exact three-term identity, not a threshold

Measuring the deficit's components directly, rather than fitting a boundary to
the outcome, closes the accounting exactly. Since `sum_t = sum(want) - carry_final`
and the uncapped ideal total is `n + spare`:

```
deficit  =  loss  +  carry_final  -  spare
```

where `spare = (c - n) mod log2(budget)` is pure arithmetic (FINDINGS 25b),
`loss` is the realised shortfall measured against **the ideal schedule's own
per-level m**, and `carry_final` is the banked fractional bits left unspent.

Verified as an identity, not a correlation:

```
             cell  spare  mean def  mean L+c-s    resid  max|resid|
  n=24 b= 64 L= 7      2     0.088       0.088   -0.000       0.000
  n=32 b= 64 L= 8      0     2.632       2.632   -0.000       0.000
  n=40 b= 64 L=10      4     0.444       0.444   -0.000       0.000
  n=40 b=128 L= 9      3     0.028       0.028   -0.000       0.000
```

Max absolute residual 0.000 over 250 seeds per cell. So

    solve  <=>  loss + carry_final <= spare

and `P(loss + carry_final <= spare)` reproduces the measured solve rate exactly:

```
             cell  spare  mean loss  mean carry  P(l+c<=sp)    rate
  n=24 b= 64 L= 7      2      0.895       1.193       0.912   0.912
  n=32 b= 64 L= 8      0      1.419       1.213       0.000   0.000
  n=40 b= 64 L=10      4      2.778       1.666       0.624   0.624
  n=40 b=128 L= 9      3      1.092       1.936       0.972   0.972
  n=48 b=128 L=10      2      1.461       1.684       0.015   0.015
```

This explains every earlier failure.

**`carry_final` is not a small correction.** It is larger than `loss` in four of
five cells (1.19 to 1.94 bits against 0.89 to 2.78). The 2.33 threshold
predicted solvability from `spare` and level count alone -- one of three terms,
with the second-largest ignored entirely. It worked at budget 64 because the
cells there happened to fall far from the boundary, and broke at budget 128
(n=48 L=10) as soon as one did not.

**The misclassified cell is now explained rather than excused.** n=48 b=128 has
spare 2 against mean loss + carry of 3.14, so it misses by 1.14 bits on average
and only a 1.5% tail gets through. No boundary on `spare` could have produced
that: the cell is unsolvable on the mean and solvable in the tail.

**The two terms are strongly anti-correlated**, which is why an independence
convolution of per-level losses failed by compressing the range:

```
             cell  sd loss  sd carry   sd sum  indep sd    corr
  n=24 b= 64 L= 7    0.528     0.382    0.283     0.652  -0.854
  n=40 b= 64 L=10    0.744     0.515    0.625     0.905  -0.558
  n=40 b=128 L= 9    0.342     0.319    0.165     0.468  -0.878
  n=48 b=128 L=10    0.378     0.340    0.400     0.508  -0.381
```

Mechanically obvious once measured: carry banks exactly what loss leaves
unspent, so the two move against each other and `loss + carry_final` is far more
concentrated than either part. An independent sum over-states its variance,
which spreads predicted rates toward the middle -- exactly the compression
observed (0.49 predicted against 1.00 measured at the top, 0.072 against 0.003
at the bottom).

It also retires the question FINDINGS 25a left open. There is no threshold to
calibrate and no normalization to choose. Predicting a solve rate now means the
joint distribution of `loss` and `carry_final`, both of which are measurable per
level, and `spare`, which is known in closed form. That is a different and
better-posed problem than fitting a boundary.

Open: `loss` is defined against the ideal per-level `m` and measured as
`2*log2(m_ideal/m_actual)`; whether its per-level relation is stable enough to
compose into a predictive rate, given the anti-correlation with carry, is
untested. The identity holds regardless -- it is accounting, not a model.

### 27. n=80 refutes the derived rule; the fit's slope was the derivable one

> **Quadratic loss relation withdrawn.** The `lambda = 0.0487*L` fit here compares
> schedules rather than depths. With deep profiles lambda is logarithmic and
> total loss is `L*ln(L)`, so the ceiling at n ~ 187 does not exist. See
> FINDINGS 30 and CHANGELOG 33. The scaling observation -- that the gap grows
> because loss accumulates while spare is bounded -- stands.

Measured on dst, budget 64, 600 seeds per cell:

```
  n=80 L=16   0/600   best sum_t 72/80   rate < 5.0e-03
  n=80 L=17   0/600   best sum_t 77/80   rate < 5.0e-03
  n=80 L=18   337/600 = 0.562            SOLVES
```

`ideal_levels(80) = 16`, so L_min is **ideal + 2**, and FINDINGS 25a's claim --
`L_min = ideal(n) + 1` for all n >= 80, with no free parameter -- is false at the
first point it was tested. The discriminating measurement was set up to separate
the derived rule from `floor(3n/16)+3`, and the fit won.

The full curve, with n=80:

```
     n  ideal  measured  gap
    16      6         6    0
    24      7         7    0
    32      8         9   +1
    40     10        10    0
    48     11        12   +1
    56     12        13   +1
    64     14        15   +1
    72     15        16   +1
    80     16        18   +2
```

The gap grows. Across n = 16 to 80 the measured slope is 0.1875 levels per bit,
which is 5.333 realised bits per level against 6.000 in the ideal schedule --
a shortfall of 0.667 bits every level.

**The error was generalising a bounded quantity.** `spare = (c - n) mod
log2(budget)` is bounded in 0..log2(budget)-1. Total loss is approximately 0.9
bits per level and therefore grows linearly with depth. At n=32 the accumulated
loss is around 7 bits against a spare of at most 5; at n=80 it is around 14. Once
loss exceeds what spare can absorb, the overflow is paid in extra levels, and the
number of extra levels grows with n. Spare governs the small-n behaviour and loss
governs the asymptotics, and FINDINGS 25a took the local mechanism as the
asymptotic law.

So `floor(3n/16)+3` was never two arbitrary parameters. Its slope is
`n / (log2(budget) - net loss per level)`, and 16/3 = 5.333 is that effective
rate. The fit is derivable, from the quantity the derivation left out. The net
0.667 is smaller than the 0.85 to 0.98 mean per-level loss measured directly,
which is the carry recovering part of it -- consistent with the anti-correlation
in FINDINGS 26.

**What the same runs confirmed.** The budget-128 prediction held, and it was the
harder one, being positive at large n:

```
  n=72 b=128 L=14   483/600 = 0.805   SOLVES   (predicted)
  n=64 b=128 L=12     0/600           no       (predicted)
  n=56 b= 32 L=14     0/600  best 50/56        (predicted)
  n=64 b= 32 L=16     0/600  best 57/64        (predicted)
  n=72 b= 32 L=17     0/600  best 60/72        (predicted)
```

n=72 needs L=16 at budget 64 and L=14 at budget 128, as the cadence predicts. The
threshold's failure is asymptotic, not local.

Open, and now the main question: whether `L_min = n / (log2(budget) - net loss
per level) + offset` holds with the net loss measured per level rather than
fitted from the curve. That is a prediction with one measurable input and no
fitted slope, and it is the first form here that could survive past n=80.

### 28. Per-level loss alternates with a declining envelope

> **Qualified by FINDINGS 40.** The alternation is not a fixed property. At
> budget 64 the off-parity levels carry real loss at shallow depth (0.278 and
> 0.341 at L=6 and 7) and fall to near zero by L=12 (0.0006 to 0.0109). The
> clean alternation holds at depth, not everywhere.

Adding a loss-profile instrument to `remote/dst_cells.py` (`--loss`) shows that
per-level loss is not uniform. At n=40, L=10, budget 64, 120 seeds:

```
      level   mean loss
          2      0.0000
          3      1.2765
          4      0.0498
          5      0.7517
          6      0.0407
          7      0.4692
          8      0.0224
          9      0.2318
```

Level 2 is zero by construction: it is the prefix level where the ideal m is 16
and the realised m is also 16, since the level-1 output is always 4 elements.
After that the profile **alternates** -- a level loses heavily, the next
recovers to near the budget -- which is the carry and the budget cap
interacting, not noise.

The envelope of the lossy levels **declines** with depth: 1.28, 0.75, 0.47,
0.23. That is the opposite of what FINDINGS 27's quadratic requires. If loss per
level falls as depth grows, lambda saturates, total loss is sub-quadratic, and
the ceiling on n at fixed budget does not exist.

It also shows the cross-cell lambda fit was confounded. Level 3 loses 1.28 bits
at n=40 and 0.29 bits at n=24, so comparing lambda across cells compares
different schedules rather than different depths. The lambda growth reported in
FINDINGS 27 -- 0.121 to 0.452 over 4 to 11 productive levels -- mixes both
effects and cannot separate them.

The measurement that decides it is the profile at a single deep cell, which the
instrument now supports. If the alternating envelope keeps falling at L = 15 to
18, the quadratic and its wall are artifacts of shallow cells.

### 29. The regime gate is the deficit's dispersion, and where it holds the

> **Scope reduced.** The gate describes a deficit distribution correctly but
> does not classify cells. Its principal evidence, n=48 b=128 L=10, solves 26x
> more often under greedy carry, which moves it back across the gate. See
> FINDINGS 31 and CHANGELOG 35.
     rate is parameter-free

`deficit = loss + carry - spare` with residual 0.000 (FINDINGS 26), and the
deficit is a non-negative integer because `t` is capped at `M.bit_length()-1`.
So `loss + carry` is supported on `{spare, spare+1, ...}`, the solve rate is
`P(deficit = 0)`, and the question is entirely how the deficit's mass sits
against zero. Measured, 300 seeds per cell:

```
             cell   mean    var   Fano   e^-mu   rate     verdict
  n=32 b=128 L= 8  0.003  0.003  0.997   0.997  0.997  Poisson ok
  n=40 b=128 L= 9  0.063  0.059  0.937   0.939  0.937  Poisson ok
  n=24 b= 64 L= 7  0.133  0.122  0.917   0.875  0.870  Poisson ok
  n=40 b= 64 L=10  0.440  0.346  0.787   0.644  0.610  Poisson ok
  n=48 b=128 L=10  1.180  0.214  0.182   0.307  0.017  under-disp
  n=32 b= 64 L= 8  2.647  0.568  0.215   0.071  0.000  under-disp
```

**The gate sits at a mean deficit near 1 bit.** Below it the deficit is
Poisson-like, Fano between 0.79 and 1.00, and the solve rate is `e^-mu` to
within 0.03 with no fitted parameter. Above it the deficit is sharply
under-dispersed, Fano around 0.2, and the rate collapses far below `e^-mu`:
0.017 against 0.307, and 0.000 against 0.071.

The mechanism is visible in the histograms. Below the gate most runs lose
nothing and a few lose one bit, which is a rare-miss process and gives Fano
near 1. Above it every run loses, the variation is small against the mean, and
the deficit is better read as a systematic floor plus a little noise -- at
n=32 b=64 the minimum observed deficit is 1 and the mode is 2, so the floor
itself is off zero and no amount of luck reaches it.

**What this buys.** Where the gate holds, the rate follows from the mean
deficit, and a mean is cheap: it needs no rare-event sampling. A cell solving
at 0.87 can be predicted from a few dozen seeds instead of counted. The Fano
factor itself says which side of the gate a cell is on, measured from the same
seeds, so the regime is self-reporting rather than assumed.

Where the gate does not hold, the rate is set by the shape of a thin tail and
only direct counting resolves it -- which is why the n=72 L=15 bound needed
3,600 seeds while n=24 L=7 needed almost none.

This is the regime map rather than a universal law, and that is the honest form
for it. The Poisson form, the spare threshold, and the quadratic each hold over
a measurable range and fail outside it; the error throughout this document has
been to extend each one past its range and then record the failure as a defect
in the idea rather than in the extension.

### 30. The loss profile is one shape stretched over depth; the wall is gone

> **Corrected by FINDINGS 40.** All three cells here are L >= 15, on the far
> side of a saturation. The first lossy level rises with depth and pins at
> exactly 2.0 only from about L=13 onward (0.132, 0.302, 0.882, 1.222, 1.860 at
> L = 6, 7, 9, 10, 12), and the alternation is itself depth-dependent: at L=6
> and 7 both parities lose. "One shape stretched over depth" describes the deep
> cells, which are the only ones that were measured. The collapse is real within
> that range and does not extend below it.

Measured on dst, budget 64, 300 seeds per cell, at L = 15, 16 and 18. The
per-level profile alternates as FINDINGS 28 found at shallow depth, and the
lossy-level envelope extends rather than changing form:

```
  n=64 L=15   2.000 1.345 1.090 0.876 0.656 0.336
  n=72 L=16   2.000 1.415 1.187 0.964 0.734 0.485 0.203
  n=80 L=18   2.000 1.445 1.243 1.056 0.854 0.635 0.407 0.187
```

Normalising position by the number of lossy levels collapses all three onto one
curve: mean spread 0.103 bits, maximum 0.227, against an envelope running from
2.0 down to 0.19. **It is one subsystem stretched over the available depth, not
a new regime at depth.** Level 3 is exactly 2.0000 in all three cells over 300
seeds each, so it is deterministic rather than averaged -- the first capped
level realises m = 8 against an ideal 16 in every run.

**That settles the quadratic against itself.** With the deep cells included,
lambda against productive levels is:

```
   prod lv   lambda    lam/L
         4   0.1210  0.03025
         8   0.3490  0.04362
        11   0.4520  0.04109
        13   0.4929  0.03792
        16   0.5507  0.03442
```

`lam/L` rises to 0.0436 at 8 levels and then falls monotonically. A logarithmic
fit, `lambda = 0.321*ln(L) - 0.328`, has 6.3x lower SSE than the linear fit that
produced FINDINGS 27's quadratic, and its residuals are within 0.025 everywhere.

So total loss is approximately `0.321*L*ln(L)`, between linear and quadratic.
It overtakes the `L*log2(budget)` the schedule supplies only when
`0.321*ln(L) = 6`, which is L around 1.3e8. **There is no ceiling on n in any
reachable regime.** FINDINGS 27's wall at n ~ 187 came from fitting a line to
lambda across shallow cells where it was still rising, and the fit's apparent
success was the familiar one: a form checked only over the range that motivated
it.

What survives from FINDINGS 27 is the scaling observation that the gap between
`ideal(n)` and measured L_min grows with n, and the reason -- loss accumulates
with depth while spare stays bounded. The growth is `L*ln(L)` rather than `L^2`,
so the effective bits per level declines slowly rather than hitting zero.

### 31. The dispersion gate was a property of deferred carry, not of the cells

n=48 b=128 L=10, 4,000 seeds per policy on dst:

```
  deferred          0.0232
  adaptive theta=0  0.3523
  greedy            0.6092
  adaptive theta>=2 0.6092   (saturates at greedy)
```

**Greedy solves that cell 26x more often than deferred.** The dial has no
interior maximum -- it interpolates from deferred to greedy and saturates -- so
the adaptive policy is a convenience, not a discovery, and the hypothesis that
correct aggression is level-dependent is unsupported at this cell.

The serious consequence is for FINDINGS 29. That cell was the principal evidence
for the dispersion gate: mean deficit 1.18, Fano 0.18, rate an order of magnitude
below `e^-mu`. All of it was measured under deferred. Under greedy the same cell
solves 61% of the time, which puts its mean deficit near 0.5 and back on the
Poisson side of the gate. **The gate describes a deficit distribution correctly;
which side of it a cell falls on is a policy choice, not a property of (n, budget,
L).** FINDINGS 29's regime map stands as a description and not as a classification
of cells.

**And it reaches the scale curve.** `analysis/scalecurve.py` line 24 calls
`trial(("mask", "deferred", ...))`, and `remote/dst_cells.py` defaults to
deferred, so every L_min in FINDINGS 19, 25 and 27 is L_min *under deferred*.
Cells recorded as unsolvable may solve under greedy:

```
  n=80 L=17   0 / 600    deferred   <- derived rule said this should solve
  n=72 L=15   0 / 3,600  deferred
```

If greedy solves n=80 at L=17, then L_min(80) = 17, the derived rule
`ideal(n) + 1` was right, `floor(3n/16)+3` is the deferred-specific curve, and
CHANGELOG 32's refutation needs revising in turn. That is a single cheap
measurement and it is the next thing to run.

One cell is already known not to be rescued: n=32 b=64 L=8 gives 0 solves in
2,000 greedy seeds with a minimum deficit of 1, so its failure survives the
policy change. That is the cell with spare 0 at L = ideal.

A best-case `sum_t` check cannot settle any of this. Because `t` is capped at
`M.bit_length() - 1`, the ideal schedule's ceiling is exactly n for every L at
or above `ideal(n)`, under both policies. The quantity does not vary and
therefore discriminates nothing -- the same error as CHANGELOG 26.

### 32. L_min from the loss mechanism, and a conditional one-level offset

The solve condition can be solved for depth rather than searched for. With
`lambda(p) = a*ln(p) + b` measured over productive levels p, the bits the
schedule delivers are

```
f(p) = p*log2(budget) - lambda(p)*p + prefix - carry
```

and L_min is the root of `f(p) = n`, plus the constant 2 by which L exceeds the
productive level count in every profile measured. Using a = 0.32105,
b = -0.3284, prefix = 2 and carry = 1.7, all measured:

```
      n  predicted  measured    err
     16          5         6     -1
     24          7         7     +0
     32          8         9     -1
     40          9        10     -1
     48         11        12     -1
     56         12        13     -1
     64         14        15     -1
     72         16        16     +0
     80         17        18     -1
```

Maximum error one level, and the error is **-1 in seven cases, 0 in two, never
+1**. That is a constant offset, not scatter, and it has a mechanical cause.

**The correction is conditional on margin, and its mechanism is unknown.**
The offset is not constant. Computing the margin by which the root overshoots,
`f(p*) - n`, separates the two classes cleanly:

```
  no offset needed:   5.36, 5.04
  one level needed:   0.19, 2.18, 2.23, 2.67, 2.82, 2.91
```

Nothing falls between 2.91 and 5.04. With any threshold in that gap,

    L_min = root(f, n) + 2 + [margin < threshold]

is exact at all nine measured points, and the threshold's midpoint of 4.0 bits
is close to the 5.5 one level delivers, which is suggestive but not a
derivation.

Two explanations for it were tested and both failed.

Censoring: the deficit cannot go negative, so a mean trajectory arriving at n
leaves half the runs short and the lower tail needs margin to clear. That
argument predicts a constant one-level correction, which the margin table
contradicts -- two cells need none.

The dispersion gate of FINDINGS 29: the extra level drops the mean deficit below
the gate, where the rate stops collapsing below `e^-mu`. Predicted mean deficit
at the root runs 0.00 to 9.82 for cells that flip and 0.64 to 6.96 for cells
that do not, which is complete overlap and no separation. The calculation was
also incoherent -- `f(p)` already subtracts loss and carry, so adding spare back
produces a quantity that is zero at the root by construction.

So the margin rule is an empirical signal update, accurate on nine points, with
no mechanism established. It should be read as the current best correction
rather than as a law, and the next measurement should be expected to revise it.

**Two profiles reproduce the curve, within limits.** Fitting lambda from only
the two deepest dst profiles (p=14 and p=16) gives
`lambda = 0.2778*ln(p) - 0.2196`, visibly different from the nine-point fit, and
predicts every one of the nine points identically. The reason is that the two
fits cross at p = 12.4, inside the measured range, so they agree about lambda
where the roots are. Away from the crossing they separate:

```
       n  9-point  2-point  diff
      96       20       20    +0
     128       27       26    -1
     512      108      106    -2
    1024      225      219    -6
```

So two points bracket a **root**; they do not establish the relation. Extrapolating
to a new depth needs a profile measured near that depth, not two profiles from
anywhere. The predictions depend on lambda in the neighbourhood of the root
rather than on the fit's parameters, which is also why the parameters can differ
by 15% with no effect on the answer.

**The cost inversion is the practical result.** A loss profile is 300 seeds and
contains no rare event: every run contributes to every level's mean. A solve
hunt at n=80 L=17 spent 600 seeds to return nothing. Measuring a mechanism that
happens on every run beats measuring an outcome that happens rarely, and the
advantage grows as the outcome gets rarer. `f` is near-affine -- first
differences around 47 to 51 bits per ten levels against second differences
falling from -1.7 to -0.46, so curvature is about 1% of slope and shrinking --
which is why bracketing works at all and why it improves with depth.

Everything here is deferred carry (CHANGELOG 35). If greedy lowers L_min by a
level, the -1 offset in the table above is not an offset at all; the mechanism
is predicting L_min correctly and the deferred measurements are reading one
level high.

### 33. n=80 holds under greedy: L_min = 18 is policy-independent there

600 seeds per policy on dst, budget 64:

```
  n=80 L=17  greedy       0 solves  best sum_t 78/80   (deferred 77/80)
  n=80 L=16  greedy       0 solves  best sum_t 73/80   (deferred 72/80)
  n=80 L=17  adaptive +4  0 solves  best sum_t 78/80   identical to greedy
  n=80 L=16  adaptive +4  0 solves  best sum_t 73/80   identical to greedy
```

Greedy gains exactly one bit of best `sum_t` at each depth and still finishes two
short at L=17. So L_min(80) = 18 under both carry policies.

Three consequences.

The refutation of `L_min = ideal(n) + 1` (CHANGELOG 32) **stands**. It was not an
artefact of measuring under deferred: ideal(80) = 16 and L=17 fails under the
aggressive policy too.

CHANGELOG 35's concern is narrowed rather than dismissed. The 26x policy
difference at n=48 b=128 L=10 is real, but it does not move L_min at n=80. A
policy can change the solve rate by more than an order of magnitude within a
level without changing which level is the first to solve. The scale curve's
deferred-only lineage is therefore less damaged than feared, though it is still
only verified at this one n.

The margin-flip predictor of FINDINGS 32 called this cell correctly: root at
p=15, margin 2.18 bits, below the threshold, so flip to 18. It is now 9 for 9,
with its single prediction at the largest measured n confirmed under two
policies rather than one.

What that amounts to: a working predictor for L_min at budget 64 and arity 2
across n = 16 to 80, built from loss profiles that cost 300 seeds each and
contain no rare event, with one threshold bracketed by (2.91, 5.04). It is not a
law and has no derivation (FINDINGS 32, CHANGELOG 36). Within its measured
domain it is exact.

Untested: other budgets, arity above 2, and n beyond 80, where the predictor and
`floor(3n/16)+3` disagree -- 54 against 51 at n=257, 109 against 99 at n=512.
The threshold also rests on two cells in the no-flip class, so a third would
either tighten it or break it.

### 34. The flip becomes universal at depth, so the threshold stops mattering

> **Conclusion superseded in part.** The claim that reach to n=257 cannot be
> bought holds on the depth axis and is the wrong axis. Raising the budget
> moves the operating depth into the measured range and bounds the
> extrapolation to half a level. See FINDINGS 35. The crossover arithmetic
> below is unaffected.

The margin at the root lies in `[0, step)`, where step is the bits one level
delivers: `bits(p) - bits(p-1)`. That step declines with depth as lambda grows:

```
      p   step   margin can reach 5.04?
     15  5.149   yes
     20  5.054   yes
     21  5.038   NO
     40  4.827   NO
     80  4.603   NO
```

Once the step falls below the threshold the no-flip branch is unreachable. The
crossover is p = 21, which is n around 113. **Above that, the flip applies to
every cell and the rule reduces to `L_min = root + 3`** -- one branch, no
threshold, nothing to calibrate.

That retires the weakest part of FINDINGS 32. The threshold bracketed by
(2.91, 5.04) on two cells only ever governed n below 113, and no cheap test cell
exists: above the crossover there are none at any cost, and below it they occupy
a narrow sliver at the top of each cycle, which is why a scan of n = 81 to 160
returned nothing.

**Depth of signal buys extrapolation, not interpolation.** Fitting lambda from
shallow profiles only (p <= 8), from deep profiles only (p >= 13), or from all
nine gives 9/9 exact in every case, with identical predictions at every measured
n. The root is insensitive to lambda within the measured range. The fits
separate only outside it:

```
       n  shallow   deep  all 9  spread
      80       18     18     18       0
     257       54     53     54       1
    1024      225    220    226       6
    2048      469    457    474      17
```

So a deep profile is not a better measurement of the cells already in hand; it
is the only thing that extends the reach. For predicting a measured cell,
300 seeds at shallow depth suffice. For predicting n = 257, the deep profiles
are what separate 53 from 54, and nothing measured settles which is right.

### 35. Budget is the scale knob, and it is the better axis to extrapolate on

FINDINGS 34 concluded that reach to n=257 cannot be bought, because measurement
cost grows as 2^p while the lever arm on lambda grows as ln(p). That is true on
the depth axis and it is the wrong axis.

Raising the budget moves the operating depth into the measured range. n=257 at
budget 64 needs p around 51; at budget 2^16 it needs p around 16, which is where
the profiles already are. Measured at matched depth (n=36, L=9, 60 seeds,
7 productive levels):

```
    budget  log2(b)   lambda   eff bits
        16        4   0.5399      3.460
        32        5   0.4034      4.597
        64        6   0.2779      5.722
       128        7   0.1584      6.842
```

Effective bits per level rise 1.12 per budget doubling, slightly more than the
1.0 that log2(b) alone supplies, because lambda shrinks at the same time. A
budget-256 row was measured but is not comparable: its productive level count
fell from 7 to 5.

**The decisive property is the direction of decay.** On the depth axis lambda
grows as `0.321*ln(p) - 0.328`, unbounded, so the n=257 prediction depends on its
exact value at p=51 and spans 53 to 54 levels. On the budget axis lambda decays
toward a floor of zero, so once it is small its value stops mattering:

```
     lambda  eff bits  p needed  L_min est
      0.000    16.000     16.06       19.1
      0.158    15.842     16.22       19.2
      0.500    15.500     16.58       19.6
```

Half a level of spread across the entire plausible range, against a full level
on the depth axis that no affordable measurement can narrow. Extrapolating a
bounded decaying quantity is a different problem from extrapolating an unbounded
growing one, and the earlier framing treated them as the same.

It also explains why budget 64 was a poor place to work. At log2(b) = 6 lambda
is 0.278, about 5% of the per-level bit budget, which is why every correction in
FINDINGS 27 through 33 was necessary. At log2(b) = 16 it is under 1% and the
schedule is near-ideal, so `L_min -> n/log2(b) + offset` with none of that
machinery.

Two honest limits. The budget extrapolation runs from log2(b) = 4 to 7 out to
16, nine units beyond a three-unit span, which is a worse ratio than the depth
axis -- it wins on boundedness, not on lever arm. And at budget 2^16 a single
collimation is 2^32 pair operations, so that cell is no more measurable here
than the deep one; the difference is that the prediction survives not measuring
it.

The next measurement worth making is lambda at log2(b) = 8, 9 and 10 at matched
depth, which tests whether the decay continues or flattens. Those are affordable
at small n and they constrain the only extrapolation that now matters.

### 36. The lambda surface is not planar at high budget

Lambda is close to linear in `(ln p, log2 b)` across the thirteen points where it
was fitted -- residuals under 0.043 -- with gradient +0.321 per ln(p) and -0.127
per log2(b). Extrapolated, that plane crosses zero at log2(b) = 8.2 for p=7 and
predicts lambda = 0.000 at budget 256.

Measured at budget 256, n=36 L=9, 300 seeds: **lambda = 0.1414**, with the
profile 0.000, 0.452, 0.000, 0.252, 0.002 across levels 3 to 7.

So the plane is refuted where it matters. A bounded quantity approaching its
floor bends into it; a linear fit drives straight through. The alternation
survives at high budget and the lossy levels simply lose less -- 0.45 bits
against 2.00 at budget 64 -- rather than losing nothing.

The comparison is confounded and should not be over-read: the budget-256 cell has
**5 productive levels against the 7** of the budget-4-through-7 slice, because a
higher budget clears the same n in fewer levels. Lambda is a per-level mean, so
cells at different depths are not directly comparable, and holding depth fixed
while raising the budget requires raising n at the same time.

What survives is the n=257 conclusion, which never needed lambda to reach zero.
Both the planar form and a decay that flattens into a floor put lambda under 0.1
at log2(b) = 16, and the half-level bound on L_min only required it to be small.

### 37. The memory formula predicted an OOM before it was read

A loss profile at n=108, L=23 killed the run: BrokenPipeError in every worker,
which is the parent being taken by the OOM killer and the pool unable to write
back. FINDINGS 23 predicts it exactly. Peak elements is
`max over j of 2^(L-j) * min(2^(2^j), budget)`, so at L=23 and budget 64 the
maximum is `2^20 * 64` = 67.1M elements, about 2.5 GiB per trial at 40 B each.
At `--procs 27` that is 67 GiB against 64 GB of RAM.

```
       cell      leaves   peak elems  GiB/trial
  n= 80 L=18     262,144    2,097,152       0.08
  n= 98 L=21   2,097,152   16,777,216       0.62
  n=108 L=23   8,388,608   67,108,864       2.50
```

Neither cell printed, including n=98 at a nominal 17 GiB for 27 workers, so the
40 B per element is an underestimate -- it counts pool elements only, not the
per-collimation bucket dict or Python's per-object overhead. Treat the formula as
a lower bound on real usage and divide the headroom by several.

`remote/dst_cells.py` has no memory guard. It could refuse a cell whose predicted
peak times `--procs` exceeds available RAM, which is a few lines and would have
turned a 12-minute crash into an immediate refusal.

### 38. The reachable frontier, computed rather than discovered

`analysis/feasible.py` applies the two measured cost relations -- peak elements from
FINDINGS 23 and pair operations per trial -- to say which cells are runnable
before any are queued. Pair-ops throughput calibrates to 3.79e6 per second per
core across four dst runs, with a 1.6x spread. Element cost carries a 3x safety
factor, since two cells that fit on paper still died (CHANGELOG 37).

At 64 GB, 12 hours, 27 processes, 300 seeds, lambda 0.15:

```
    budget   max n    L  GiB/trial  procs fit   hours  limited by
        64     110   22       3.75         15     3.4  time
       128     122   21       3.75         15     6.4  time
       256     124   19       1.88         27     3.5  time
      1024     136   17       0.94         27     7.4  time
      4096     118   13       0.23         27     7.0  time
     65536      46    6       0.03         27    10.5  time
```

**The frontier is n = 136 at budget 1024**, L = 17, around 7 hours. Time binds
at every budget; memory only constrains the process count below budget 256.

The frontier is not monotone in budget, and the reason matters. Raising the
budget cuts the levels needed, which cuts leaves and memory, but per-level work
grows as the square of the vector length. The two cross near budget 1024. Above
it the frontier falls away fast: at 2^16, where the n=257 prediction is most
robust because lambda is smallest, the largest measurable n is 46.

**So the budget that makes the prediction trustworthy is the one it is least
affordable to measure at.** That is not a defect in the method; it is the
time-memory tradeoff seen from the measurement side rather than the attack side.

n=257 at budget 1024 needs L around 29, which is 2^12 times the frontier cell's
work, so roughly 30,000 hours. It is unreachable on this hardware and does not
become reachable by waiting.

> **Amended by FINDINGS 39, resolved by FINDINGS 41.** The frontier cell is
> n=136 at budget 1024 **L=18**, not L=16: L=16 has capacity 126 against n=136,
> ten bits short before any loss, so its null was structural. L=17 has since been
> run -- 0 solves in 60 seeds -- which refutes the root-form predictor at 1.7x
> its calibration range and leaves the capacity form standing. L=18 is in
> progress.

What this makes possible is a terminal evidence piece: run the frontier cell,
n = 136 at budget 1024, and the predictor either holds at 1.7x the largest n it
was fitted on or it does not. That is the strongest test available, it is known
in advance to be the strongest available, and nothing beyond it can be measured.


### 39. L_min is capacity arithmetic; the predictor's four constants were
### encoding it for one budget

The schedule's loss-free capacity is computable directly. Vector length starts at
2 and squares until the budget caps it, so each level's ideal `t` follows from
`budget` alone:

| budget | schedule head | capacity(L) |
| --- | --- | --- |
| 16 | 0, 0, 4, 4, 4, ... | 4L - 8 |
| 64 | 0, 0, 2, 6, 6, ... | 6L - 16 |
| 256 | 0, 0, 0, 8, 8, ... | 8L - 24 |
| 1024 | 0, 0, 0, 6, 10, 10, ... | 10L - 34 |

The rule is then **the smallest L with `capacity(L) - n > total_loss`**, where
total loss is the measured per-level loss times the productive depth. It
reproduces all nine measured L_min at budget 64 -- 16:6, 24:7, 32:9, 40:10,
48:12, 56:13, 64:15, 72:16, 80:18 -- with no `LEVEL_OFFSET`, no `PREFIX_BITS`,
no `CARRY` term and no `FLIP_THRESHOLD`. Those four constants in
`analysis/predict.py` were a budget-64 encoding of this arithmetic, which is why
two of them had no derivation and one had two refuted explanations behind it
(CHANGELOG 36).

Outside budget 64 it is right on 8 of 9 measured cells, including every budget-32
null and the frontier cell. The exception is instructive rather than incidental:

| cell | spare | mean loss | rule | measured |
| --- | --- | --- | --- | --- |
| n=28 b=16 L=10 | +4 | 4.81 | fail | 0.0120 |
| n=48 b=128 L=10 | +2 | 1.76 | solve | 0.0232 |

Both sit within a bit or two of the threshold, and both have rates of a few
percent. The rule compares spare against the loss's **mean**, so it predicts
whether the median run clears, and near the threshold the rate is set by the
lower tail of the loss distribution instead. That is already solved exactly:
`P(l + c <= spare)` reproduces every measured rate (FINDINGS 29, the table at
line 1248). The capacity rule is that identity with the mean substituted for the
distribution. It classifies cells away from the threshold and says nothing about
the rate near it, which is the same band CHANGELOG 39 shows is populated.

**The frontier cell was tested at the wrong L.** n=136 at budget 1024 has
capacity 126 at L=16 -- ten bits short of n before any loss at all -- so the
200-seed null there was structural and carries no information about the
predictor. Capacity is 136 at L=17, exactly n, against 2.59 bits of measured
loss, so that fails too. The first L with room is 18, at capacity 146 and spare
10 against loss 2.59.

The measured profile at n=136 L=17 budget 1024 settles the earlier inference
against it: lambda is 0.1849 over 14 productive levels, total loss 2.59 bits. The
figure of lambda >= 1.43 inferred from L=16's best sum_t of 120/136 was wrong by
nearly eightfold, because it charged a structural shortfall to loss. Lambda does
not rise with n at high budget; the capacity ran out.

Prediction, untested and falsifiable: **n=136 at budget 1024 solves at L=18 and
not at L=17.** Spare 10 against mean loss 2.59 is a wider margin than n=80 L=18
at budget 64 (spare 12, loss 8.81, rate 0.562), so the rate should be high.

> **L=17 confirmed (FINDINGS 41).** 0 solves in 60 seeds, rate < 0.05 at 95%,
> best sum_t 130/136. The L=18 half is still running. (An earlier note here
> said the profile understates the loss by 1.6 to 1.8x; that was CHANGELOG 43,
> since retracted -- the figure it compared against was `loss + carry`. The
> margins stated in this section stand.)


### 40. Lambda averages three mechanisms, and each behaves differently

`lambda = total loss / productive levels` is one number over a profile that is
not one thing. Measuring budget 64 at eight depths, 300 seeds each, separates
three mechanisms.

**The first lossy level saturates.** It rises with depth and pins at exactly 2.0:

| L | 6 | 7 | 9 | 10 | 12 | 15 | 16 | 18 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| first lossy level | 0.132 | 0.302 | 0.882 | 1.222 | 1.860 | 2.000 | 2.000 | 2.000 |

2.0 bits means `m` bottoms out at exactly 32, half the budget, and that is a
feedback bound rather than a coincidence: once `m` reaches 32 the product is
1024 and `want` falls to 4 instead of 6, so the schedule adapts and the fall
stops. The ceiling is set by the budget, which is why it is exact and why it is
the same in every deep cell. **It is not a per-budget constant.** At budget 256
it reads 0.4523 at L=9 and 1.0064 at L=13; at budget 1024, 0.2143 at L=9 and
1.3713 at L=17. Only the deep cells are saturated, and FINDINGS 30 measured only
deep cells.

**The parity structure changes with depth.** At L=6 and 7 both parities carry
loss (0.278, 0.341 on the off-parity levels). By L=12 the off-parity levels are
0.0006, 0.0050, 0.0072, 0.0109 -- effectively zero. So the fraction of levels
that lose is a function of depth, not a property of the rule.

**The envelope is linear in log2(pool size) at that level**, with a slope that
depends on the budget. Fitting `loss = a + b*log2(pool)` over the lossy levels
after the first:

| cell | points | a | b | SSE |
| --- | --- | --- | --- | --- |
| n=64 b=64 L=15 | 5 | 0.1255 | 0.1226 | 0.0034 |
| n=72 b=64 L=16 | 6 | 0.1115 | 0.1199 | 0.0020 |
| n=80 b=64 L=18 | 7 | 0.0988 | 0.1048 | 0.0014 |
| n=72 b=256 L=13 | 4 | 0.0610 | 0.0617 | 0.0009 |
| n=136 b=1024 L=17 | 6 | 0.0502 | 0.0255 | 0.0006 |

`pool` is the pool size at that level, and the quantity is not incidental:
`level_t` schedules `t` from `min(len(v) for v in pool)`, the same minimum the
loss instrument measures, so the dependence on pool size is the algorithm's own
and not a measurement artifact.

The slope decays with budget but **not at one rate**: 0.7303 per doubling from
64 to 256, then 0.6422 from 256 to 1024. Three budgets give that a residual, and
the residual is 12%. Any claim of a single geometric decay rests on one of those
two intervals. `a` also drifts downward with depth within budget 64 (0.1255,
0.1115, 0.0988), and over this narrow range of `log2(pool)` the two parameters
are correlated, so the fits cannot separate them.

**Consequence for the lambda fit.** `lambda(p) = 0.32105*ln(p) - 0.3284` (SSE
6.3x better than linear, FINDINGS 27) is the average of a saturating term, a
parity structure that changes with depth, and an envelope linear in log pool. A
logarithm is what that average looks like. The fit is not wrong about the
average; it is silent about all three components, and `analysis/predict.py`
consumes the average. The components move independently, so the fit should be
expected to hold where it was measured and not to extrapolate.

Scope: budget 64 at eight depths, budgets 256 and 1024 at two depths each,
arity 2, mask, deferred carry throughout. Nothing here is measured under any
other carry policy, and standing item 35 applies.

### 41. The terminal test: the root form is refuted, capacity arithmetic holds

n=136 at budget 1024, L=17, 60 seeds, deferred carry, 42,427 s on 27 cores:
**0 solves, best sum_t 130/136, rate < 0.05 at 95%.**

The two estimators in `analysis/predict.py` disagree on exactly this cell. The
root form (A) returns L_min = 17, which asserts a rate like every other measured
L_min cell, 0.47 to 1.00. The capacity form (B) returns 18, because capacity at
L=17 is 136 against n=136 -- zero spare, which fails on any positive loss.

Seeing zero solves in 60 seeds at a true rate of 0.47 has probability about
1e-18. **A is refuted at 1.7x the largest n it was calibrated on.** B's
prediction is confirmed in the only direction 60 seeds can confirm it: the rate
is under 0.05, which is not the same as zero (CHANGELOG 39), but it excludes
everything A implied.

What this settles about the four constants. `PREFIX_BITS`, `CARRY`,
`LEVEL_OFFSET` and `FLIP_THRESHOLD` were shown redundant inside the calibration
range by FINDINGS 39, since capacity arithmetic reproduces all nine measured
L_min without them. They are now also shown **wrong outside it**. A form that is
redundant where it was fitted and wrong where it was not is retired, and the
selftest keeps it only as a regression guard on the nine cells.

B's own prediction at L=18 -- capacity 146, spare 10, measured mean loss 2.59 --
remains untested. A 30-seed run was queued at 262,144 leaves and is expected to
take about 24 hours.

Scope: one cell, one policy, one arity, 60 seeds. It refutes A and does not
establish B beyond "not contradicted at the one place they differ." The
agreement between the two estimators across the nine calibration cells is
unaffected; so is the 98-of-161 divergence elsewhere, which is now known to
favour B at one of those 98 points.

### 42. The carry absorbs loss, and the absorption is inverse to the deficit's
### dispersion

`deficit = loss + carry - spare` is exact (FINDINGS 26) and loss and carry are
anti-correlated. Measured per collimation rule and policy, n=40 b=64 L=10, 400
seeds, SE on each correlation 0.050:

| rule | policy | r(loss, carry) | Fano | mean loss |
| --- | --- | --- | --- | --- |
| mask | deferred | -0.569 | 0.891 | 2.747 |
| mask | greedy | -0.909 | 0.962 | 2.957 |
| interval | deferred | -0.159 | 1.038 | 2.849 |
| interval | greedy | -0.724 | 1.512 | 3.337 |

**Stronger absorption, lower Fano, in all four.** The ordering is inverse and the
four values are well separated at this sample size.

This resolves a contradiction. Level-to-level loss correlation at the same cell
is +0.233 under mask-deferred (3.3 SE) and indistinguishable from zero under the
other three. Positive correlation between levels should inflate the variance of
the total and raise Fano -- yet mask, the correlated one, has the LOWER Fano.
The carry is why: it cancels most of what the correlation adds, so correlated
loss need not become dispersed deficit. The sign inverts passing through the
identity.

**Greedy's advantage is coupling, not aggression.** It moves r from -0.569 to
-0.909 under mask and -0.159 to -0.724 under interval, and in both rules it
loses MORE on average while solving more often (2.957 against 2.747; 3.337
against 2.849). A correlation near -0.9 means the carry tracks the loss almost
one for one, which is what spending on sight does when loss is what creates the
fraction to spend. That is a mechanism for the 26x advantage of FINDINGS 31,
where previously there was only "it buys variance".

**Greedy already maximises absorption in this family.** A policy `absorb` was
written to target the coupling directly: defer only when no loss was just taken,
which the scheduler can see since `m = min(len(v))` and the steady-state ideal is
the budget. It is byte-identical to greedy on every column at the test cell --
rate 0.870, r -0.884, Fano 0.939, mean loss 2.998 under mask; 0.815, -0.733,
1.565, 3.307 under interval. The reason is structural: `m` reaches the budget
only before the cap first binds, and there the deferral clause cannot fire
anyway, so the policy is greedy from the binding level onward.

Beating greedy therefore requires spending MORE than the carry holds -- borrowing
against future carry -- which is a different mechanism, not a different
threshold. Every policy tried so far (adaptive, gradient, observed, absorb) has
varied a threshold on estimated slack, and all four reduce to or lose to greedy.

Scope: one cell at 400 seeds for the absorption table, one at 200 for the
`absorb` comparison, arity 2, two rules, two reserve sizes. The level-to-level
correlation that this explains is itself one 3.3-SE result at one cell.

### 43. The per-level loss is a distribution quantile, with no fitted parameter

Reading the exponent as a variance axis closes the per-level loss relation.

**The chosen bucket's occupancy is a size-biased binomial.** `collimate` draws
the bucket size-weighted, `P(bucket k) = |k| / m^arity`, so the occupancy of the
chosen bucket is `Binomial(P, 2^-t)` size-biased. Closed form against measured,
P=4096, t=6, 6,000 draws: mean 64.984 against 65.12, sd 7.936 against 7.88. The
size-bias is why the mean sits above `P/2^t = 64` at all.

**Loss is that distribution's lower quantile, in bits:**

```latex
\ell(t) = 2\log_2\left[1 - \frac{z}{\sqrt{P/2^{t}}}\right]^{-1}
```

RMS **0.0717 bits** across seven exponents, t=2 through 8, with zero fitted
parameters. A first-order expansion gives `\ell \approx (2z/\ln 2)\sqrt{2^t/P}`,
which fits at RMS 0.0218 with one constant whose value is predicted: `2z/\ln 2`
is 4.75 at the fifth percentile against 5.16 measured, the 8% gap being the
expansion understating a convex log.

**And `z` is not free either.** It is the tail depth the pool samples:
`z(n) = (\mu - Q_{1/(n+1)})/\sigma` from the same distribution. Derived against
resampled measurement, RMS 0.149 in z units over pool sizes 4 to 2,048, nothing
fitted. The Gumbel asymptotic `\sqrt{2\ln n}` overshoots by about 21% because the
occupancy is right-skewed (+0.146), so its left tail is lighter than normal and
the minimum does not reach as far.

**What this replaces.** `\lambda(p) = 0.321\ln p - 0.328` fitted two constants
over nine depths at RMS 0.140. The square-root form explains why a logarithm
fitted: `\lambda` was averaging `\sqrt{2^t/P}` over a schedule. It also explains
the profile's shape without further assumption -- the parity alternation is `t`
alternating between 0 and `log2(budget)`, and the declining envelope is `z`
growing as `(\ln n)^{0.63}` while the pool halves geometrically.

**It is also rule-independent.** Occupancy under mask and interval is
indistinguishable at every exponent from t=2 to 8: mean 64.94 against 64.91, sd
7.95 against 7.90, skew 0.146 against 0.173, identical minimum, tail
probabilities agreeing at every threshold. The difference between the rules is
not in this module.

**NOT established: the composition across levels.** Summing this relation over a
schedule over-predicts the measured total loss by about 1.7x (4.81 against 2.842
at n=40 b=64 L=10). The per-level relation is validated against per-level
measurement; chaining it is not. The likely cause is that the composition
propagates a reduced survivor count forward while the real schedule caps back at
the budget and recovers, which is the alternation FINDINGS 40 measures and this
chaining does not reproduce. Until that is resolved, use the relation per level and
the measured profile for totals.

Scope: the distribution check is at one (P, t); the exponent sweep is at
P=4096, mask, arity 2; `z` is resampled from one cell's occupancy. The size-biased
binomial should follow at any (P, t) from how `collimate` draws, but it is
verified at one.

### 44. The quantile relation composes only behind a parity gate, and the gate
### reproduces the envelope, not the positioning

FINDINGS 43 closed the per-level loss relation with no fitted parameter. Summing it
over a schedule does not work, and the failure is structural rather than a
calibration offset.

**The straight composition over-predicts and the error grows with depth.** Six
cells at budget 64, total loss in bits, measured against composed: 2.77/4.81,
4.37/7.22, 5.10/8.45, 6.41/11.48, 7.19/13.01, 8.81/16.50. The ratios drift
upward -- 1.74, 1.65, 1.66, 1.79, 1.81, 1.87 -- so it compounds.

**The cause is that the real schedule's survivor count recovers and the
composition's does not.** Tracing n=80 L=18 level by level, the composed `m`
bounces 37, 53, 56, 27, 62, 37, 25, 56, 33, 50, 61, 45, 52, 64, 58 and never
settles, so every level qualifies as lossy. The measured profile alternates
cleanly -- 2.000, 0.114, 1.445, 0.227, 1.243, 0.197, 1.056, 0.161, 0.854, 0.131,
0.635, 0.098, 0.407, 0.057, 0.187 -- because survivors are capped at the budget
and `m` returns to it on alternate levels.

**A parity gate fixes the totals.** A state bit flipping each level: on the lossy
beat charge the quantile loss and carry the reduced `m` forward; on the off-beat
charge `DUTY` of it and reset `m` to the budget.

```
model                          params   fit RMS   held-out RMS
ungated quantile                    0     4.023          1.276
parity gate, strict (duty 0)         0     0.655          0.529
parity gate, fitted duty             1     0.268          0.332
lambda fit                           2     0.168          1.341
```

Fit set is six cells at budget 64; held out is four cells at budgets 256 and
1024, with no refit. `DUTY = 0.1267`, consistent with the measured off-beat
losses of 0.10 to 0.23.

**Lambda wins in range and loses out of it.** This is the first loss relation that
extrapolates across the reserve: 0.332 against 1.341, with half the parameters.
Lambda's held-out column is not even a clean holdout, since it draws its offset
from `LAM_BY_LOG2B`, measured at each of those budgets, and it still
over-predicts by about 1.5x there. Read lambda as a good interpolator at a
reserve where it has been fitted, which is all the depth rule needs of it.

**It calls the terminal cell from the floor.** Budget 1024: L=16 reaches 124.2
against n=136, L=17 reaches 134.0 and is short, L=18 reaches 143.8. The measured
L=17 cell returned 0 solves in 60 seeds over 42,427s with best `sum_t` 130 of
136 (FINDINGS 41). Estimator D is 9/9 on the budget-64 cells and predicts 18.

**But the gate is not the mechanism.** Its beat is one level out of phase with
measurement -- heavy levels 2, 4, 6, 8, 10, 12, 14 against the measured 3, 5, 7,
9, 11, 13, 15 -- so per-level RMS stays at 0.979 bits while the totals land.
Totals are phase-invariant, which is exactly why they agree. Correcting the phase
(flipping the start bit, relabelling the output to the level the instrument logs
it at) does not align it and leaves per-level RMS at 0.981 (CHANGELOG 46). The
beat is set by which levels have a product above the budget, which the dynamics
determine, not by where the gate starts.

So the gate reproduces the amplitude envelope and not the positioning. Treating
it as an explanation of the alternation would repeat CHANGELOG 41's error of
naming a shape from one side of a feature. Use it for totals and for
extrapolating across budgets; use FINDINGS 43 per level and the measured profile
for shape.

**Two other repairs were tried and did not account for the gap.** A cap-recovery
clause alone, charging no loss when the predicted minimum already exceeds the
budget, moved RMS from 4.870 to 4.590. Refitting the quantile probability as
`alpha/n^beta` gave alpha 0.337 and beta 0.25 against the derived 1 and 1, at
fit RMS 0.296 and held-out 1.464 -- worse than the gate on both. That beta lands
at a quarter is itself informative: the effective tail depth barely grows with
pool size, so the operative statistic is near the typical bucket rather than the
pool minimum, which is consistent with the cap truncating the upper side and the
reset preventing the minimum from accumulating.

**Correction to FINDINGS 43.** Its "zero fitted parameters" holds per level. Over
a schedule the composition needs one (`DUTY`), and 43's reading of the parity
alternation as `t` alternating between 0 and `log2(budget)` is not validated by
the composition: the gate built on that reading comes out in the wrong phase.
