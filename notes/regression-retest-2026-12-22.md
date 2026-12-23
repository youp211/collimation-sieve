# Deep regression of the CHANGELOG failures — 2026-12-22

Run on pc, in `/tmp/cs`, a fresh copy of the live repo
`~/claude-science/math/repo-clone/collimation-sieve` at `737599a`, tag v0.7.3,
CHANGELOG entry 55. Python 3.12.16, 8 worker processes. Nothing in the repo was
modified and nothing was committed.

## Baseline

All five verification commands pass on the copy: `regress.py` 13/13 gates (10 s),
`bench/test_benchmark.py`, `analysis/test_estimators.py`,
`analysis/test_remeasure.py`, `bench/benchmark.py` (12 traces, 80 levels,
byte-identical, with the python 3.10 → 3.12 note). So the copy is faithful and
every failure below is a failure of the current code, not of a stale tree.

## 1. Entry 43's retraction HOLDS, and now at nine cells instead of four

Entry 43 retracted itself on the ground that `capacity − sum_t = loss + carry`
exactly. Measured per seed at the nine budget-64 cells, 516 trials, using the
repo's own `level_t`/`collimate` (the instrumented loop reproduces
`sieve_modes.trial()` exactly on identical seeds, 0 mismatches):

| n | L | cap | spare | mean loss | mean carry | max identity residual | rate |
|---|---|-----|-------|-----------|------------|----------------------|------|
| 16 | 6 | 20 | 4 | 0.56 | 3.44 | 0.000 | 1.000 |
| 24 | 7 | 26 | 2 | 0.96 | 1.19 | 0.000 | 0.850 |
| 32 | 9 | 38 | 6 | 1.91 | 4.09 | 0.000 | 1.000 |
| 40 | 10 | 44 | 4 | 2.77 | 1.69 | 0.000 | 0.625 |
| 48 | 12 | 56 | 8 | 4.45 | 3.55 | 0.000 | 1.000 |
| 56 | 13 | 62 | 6 | 5.04 | 2.01 | 0.000 | 0.200 |
| 64 | 15 | 74 | 10 | 6.37 | 3.66 | 0.000 | 0.975 |
| 72 | 16 | 80 | 8 | 7.14 | 2.95 | 0.000 | 0.000 (24 seeds) |
| 80 | 18 | 92 | 12 | 8.61 | 3.89 | 0.000 | 0.583 |

Residual 0.000 everywhere. The mean carry reproduces entry 43's four recorded
values (1.69 here against 1.716 at n=40 L=10). **Verdict: real defect, correctly
retracted, and the retraction is now better supported than when it was written.**

The 0/24 at n=72 L=16 is not a failure: FINDINGS 19 records that cell at rate
~1.0e-2 from 200 seeds and warns in terms that 24 seeds cannot distinguish 1%
from 0%. This retest reproduced that undersampling trap rather than escaping it.

## 2. Entry 43's open item ("the rule should take its loss from the identity")
   is REFUTED. Do not implement it.

Entry 43 leaves one item undone: the L_min rule consumes the survivor-shortfall
profile, which omits the carry, so "either the instrument should measure
`capacity − sum_t` directly, or the rule should take its loss from the identity".
Both readings were tested.

*Literal reading — compare spare against mean(loss + carry).* This is circular.
`t` is clamped once `M` reaches 1, so a solving run has `sum_t = n` exactly and
`capacity − sum_t = spare` identically. The measured means confirm it: 4.00,
6.00, 8.00 at the three cells with rate 1.000. The mean of loss + carry is
therefore ≥ spare at every cell by construction, so the criterion rejects every
L_min it is evaluated at, including the nine that are right. It cannot be used.

*Non-circular reading — lift the clamp and compare spare against the loss + carry
the schedule would have incurred.* Measured over 1,032 trials at L_min and
L_min − 1:

| n | recorded L_min | loss-only rule | identity rule (unclamped) |
|---|---------------|----------------|---------------------------|
| 16 | 6 | keep ✓ | keep ✓ |
| 24 | 7 | keep ✓ | keep ✓ |
| 32 | 9 | keep ✓ | keep ✓ |
| 40 | 10 | keep ✓ | **reject ✗** |
| 48 | 12 | keep ✓ | keep ✓ |
| 56 | 13 | keep ✓ | **reject ✗** |
| 64 | 15 | keep ✓ | **reject ✗** |
| 72 | 16 | keep ✓ | **reject ✗** |
| 80 | 18 | keep ✓ | **reject ✗** |

Both criteria reject L_min − 1 at all nine. On the upper side the loss-only term
is 9/9 and the identity term is 5/9. The four to five misses are exactly the
cells with a low solve rate (0.625, 0.200, 0.000, 0.583): the unclamped mean is
pulled above spare by the non-solving tail, so comparing it against a threshold
the median run has to clear over-rejects.

**Consequence for RESULTS result 6.** Its 9/9 at budget 64 was reproduced today
from scratch. The loss term it uses is not the quantity in result 1's solve
condition, and that is now a measured reason to keep it rather than a gap to
close. The open item in entry 43 should be closed as mis-specified, not as
pending. What is still true is the narrower statement result 6 already makes —
the rule classifies, it does not rate.

## 3. Entry 20's gate is NOT fixed. New defect, and the repair is already in the repo.

Entry 20 gated the deficit-tail estimator to the case where `d = 1` is observed,
on a two-cell calibration: cell A (n=36 L=12 b=18) passed, cell B (n=32 L=8 b=64)
over-predicted by >53x, the stated difference being that cell B's lowest deficit
was 2. Two things are wrong with that now.

**(a) The trigger is a seed-count artefact, not a property of the cell.** At cell
B, `d = 1` is observed at every seed count from 100 to 4,000 (4 of 400; 11 of
4,000). The refusal `lo > 1` therefore does not fire today at the cell it was
installed for. At that cell the estimator happens to come out conservative — 7e-5
to 1.2e-4 against a 95% bound of 7.5e-4, i.e. 0.1–0.2x.

**(b) With `d = 1` observed — the condition entry 20 declares safe — the
estimator still over-predicts by up to 263x.** `analysis/deficit.py`'s own
`estimate()`, 4,000 seeds per cell, truth measured by brute force in the same run:

| cell | capacity | truth | P(d=0) estimated | over |
|------|----------|-------|------------------|------|
| n=32 b=64 L=8 | 32 | 0 of 4000 | 1.2e-04 | 0.2x |
| n=32 b=32 L=9 | 33 | 0 of 4000 | 2.0e-04 | 0.3x |
| n=28 b=26 L=9 | **27** | 0 of 4000 | **1.67e-01** | **222x** |
| n=32 b=26 L=10 | **31** | 0 of 4000 | **2.46e-02** | **33x** |

Stable across 100, 200, 400, 1,000 and 4,000 seeds, so it is not sampling noise.
At n=28 b=26 L=9 the file reports "about 6 seeds for a success" for a cell that
never solves. This is the same failure mode entry 20 claims to have gated —
confidently wrong, same direction, comparable factor.

**The pattern is clean and the fix is free.** Both over-predicting cells are
below the depth floor: capacity 27 against n=28, and 31 against n=32. RESULTS
result 4 says a solve there is arithmetically impossible. `deficit.py` never
consults `predict.capacity`, so it extrapolates a tail toward a zero that is
structurally unreachable. One check — refuse when `capacity(b, L) < n`, citing
result 4 — removes both failures and costs no compute. Not applied: the repo was
left untouched.

## What was not retested

- FINDINGS 13's real-data bracket disagreement (0.21 at n=28 L=10). The
  `bracket-agreement` gate says in its own docstring that synthetic logistic
  draws do not cover it and that a real-data gate is needed. Still true; testing
  it needs a fresh two-pass re-measurement, which did not fit the cap.
- The disabled kinked-curve coverage gate left in `regress.py` as
  `_unused_old_coverage` still fails, at 0.875 against its 0.92 threshold,
  consistent with the 0.896 that FINDINGS 8's 2026-12-22 update records as a
  known residual of the +0.049 bias. Real, understood, honestly excluded.
- Entries 30, 35 and 41 bear on claims that other work today already covered
  (the n=136 L=18 unseal), so they were left alone.
- No sieve implementation was attempted: the testing cap was reached first, and
  depth-first evaluation is being done in another thread.

## Raw data

`entry43_summary.json`, `entry43_unclamped.json` in the Claude Science work
folder on pc. Every number above comes from a run in this session.
