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
