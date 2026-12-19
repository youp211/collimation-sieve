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
