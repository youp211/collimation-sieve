# Refitting the loss relation at budget 2^6 and above (2026-12-23)

Mason asked whether the gate criteria / scaling, restricted to budget 2^6 and above (where
today's sweep showed the current relation holds with no false positives), can be fitted a bit
closer. **It can.** This is a refit on data already on disk; no new runs. pc was disconnected,
so the repo files (`analysis/predict.py`, `patches/effective-capacity.patch`, FINDINGS) are
NOT yet edited -- the drop-in constants and the FINDINGS wording are at the bottom, to apply
when pc is back.

## Data

Measured per-cell loss from the uncensored columns (spare <= 0, where realised sum_t is set by
the cell, not by n) of the three solve-frontier sweeps: 53 cells at budget 2^6..2^18 (the
280-cell sweep's even budgets, the slope sweep's odd 2^7/2^9/2^11/2^13, the high-budget
2^17/2^18). 45 of them sit in the linear regime (loss > 1 bit, clear of the floor) and inform
the line.

## The refit

    current:  loss = 3.693 * depth/log2(budget) - 1.870   (fitted on 40 even-budget cells)
    refit:    loss = 3.934 * depth/log2(budget) - 2.348   (fitted on 45 cells, 2^6..2^18)

floor stays at 1 bit. The two lines cross at depth/log2(budget) = 1.98: below that the refit
predicts MORE loss (more conservative), above it less. Frontier cells sit near x = 1, so the
refit shaves a few tenths of a bit off predicted loss there.

### It is tighter in-sample

| scored on the 45 linear-regime cells | R^2 | RMSE (bits) | max residual | bias |
|---|---|---|---|---|
| current (3.693, 1.870) | 0.9705 | 0.399 | 0.972 | -0.123 |
| refit   (3.934, 2.348) | 0.9793 | 0.335 | 0.839 | -0.037 |

RMSE and the worst residual both fall about 15-16%, and the systematic over-prediction of loss
(the -0.12-bit conservative bias the slope test flagged) nearly vanishes.

### The gate rule gets measurably better -- and keeps 0 false positives

Scoring the rule `n <= capacity - loss` directly on all 371 cells at budget 2^6 and above
(this is the "gate criteria" test, not the raw-loss fit):

| observed solvable = majority of seeds | correct / 371 | FALSE POSITIVE | conservative |
|---|---|---|---|
| current (3.693, 1.870) | 349 | **0** | 22 |
| refit   (3.934, 2.348) | 356 | **0** | 15 |

Seven cells that the current rule needlessly refused are now called correctly, and **not one
false positive is introduced** (same at the stricter "solved by any seed" threshold:
333 -> 340, 0 false positives both ways). So at 2^6 and above the gate really can be drawn a
bit tighter at no measured safety cost.

## The honest caution

Leave-one-budget-out -- refit the line with one budget held out, then predict that budget's
cells -- tells a more sober story about the *raw loss* fit:

    raw-loss RMSE on a held-out budget:   current 0.399   refit 0.412
    raw-loss bias on a held-out budget:   current -0.12 (over-predicts loss = conservative)   refit +0.02 (neutral)

i.e. the in-sample tightening does NOT transfer to a budget the fit has never seen, and it
spends the conservative margin. The gate rule survives this (the 1-bit floor and the integer-n
boundary absorb the small bias, which is why false positives stay at 0), but the raw relation
should be read as **tuned to the budgets measured so far (2^6..2^18), not proven tighter on an
unseen budget.** Keep the floor; it is load-bearing.

## What it does NOT change

The n = 198 / 257 / 512 planning cells are unchanged (2^17/d16, 2^17/d20, 2^22/d28): those are
memory-bound, and loss is a couple of bits against hundreds. The refit only moves cells near
the solve boundary, which is exactly where the gate lives.

## To apply when pc is back (not yet done, repo untouched)

- `patches/effective-capacity.patch`: `SWEEP_LOSS_A = 3.934`, `SWEEP_LOSS_C = 2.348`
  (currently 3.693 / 1.870); `SWEEP_LOSS_FLOOR = 1.0` unchanged.
- FINDINGS, as measured not discovered: "Refit of the loss relation on budgets 2^6..2^18
  (45 cells) tightens it to 3.934*L/log2(b) - 2.348, RMSE 0.40 -> 0.34 bits; the gate rule
  n <= capacity - loss then calls 356 of 371 cells at budget >= 2^6 correctly (was 349), with
  0 false positives preserved. Leave-one-budget-out shows the raw-loss tightening does not
  transfer to an unseen budget, so the fit is stated as valid over the measured budget range."
- State the validity range on the rule everywhere it is used: budgets 2^6..2^18; the two false
  positives today were both below 2^6.
