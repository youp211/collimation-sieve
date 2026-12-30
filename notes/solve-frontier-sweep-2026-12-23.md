> **Scope note added 29 December 2026.** Working evidence note, body unchanged, kept as
> the record behind the release package's footnotes (source key N2). Four things in it are
> superseded by `writeups/release/02-results.md`:
> 1. **The margin-bin table's first row reads 7,740 trials; the correct count is 7,860**
>    (131 cells at 60 seeds), and the recomputation of 29 December gives 7,860.
> 2. **Those bins hold under leave-one-budget-out refitting only**, as this note's own
>    heading says. Scored with the published constants `3.684` and `-1.862`, the lowest bin
>    is not empty: 11 solves in 8,280 trials, both offending cells at budget `2^6`. §4 of the
>    results document now states both scorings.
> 3. **"It turns the rule from a yes/no into a probability... about 98%" is a misreading**,
>    named as one in §4 of the results document: each cell's solve rate is a step function at
>    that cell's own realised loss, and a margin bin is an average over cells whose loss
>    distributions have different widths. Never quote a bin as one cell's chance of solving.
> 4. **"n = 512 ... needs 4.5 PiB and about 19 years on one core" is withdrawn as a figure.**
>    Widths past n = 257 are potential reach, not a costed figure; see the release README.
>
> Also note that the n = 176 and n = 202 outcomes recorded in this note's prose have no data
> file in the release package: the frontier log covers n = 198 and the abandoned n = 200 run.

# The solve frontier: 16,800 trials across 280 cells

2026-12-23. Tree `737599a` / v0.7.3, mask rule, arity 2, greedy carry, run
through `joincollimate.trial_join` (bit-identical to `collimate_fast` on
400/400 randomised cases). **Nothing was written into the repository and nothing
was committed.** Per-cell results:
[solve-frontier-sweep-cells-2026-12-23.csv](/mnt/project-files/data/solve-frontier-sweep-cells-2026-12-23.csv);
the 16,800 per-trial rows are on pc at `results/sweep_spare.csv`.

---

## 1. What was run and why it is shaped this way

Earlier work in this project measured `L_min`, the smallest depth that solves at
a given `n` and budget. That answers one question per cell and says nothing
about the cells either side of it. This sweep asks the question the other way
round.

For each cell — a (budget, depth) pair — the loss-free capacity is fixed by
Result 4 and computable in advance. So instead of choosing `n` and discovering
afterwards whether it was inside or outside the capacity, every cell here is
placed at a known **spare**:

> `spare = capacity(budget, depth) − n`

Seven values of spare were used, −2, −1, 0, 1, 2, 4 and 6, so each cell is
measured at a known distance from its own ceiling, with the cells that *cannot*
solve included deliberately. Budgets 2^6 through 2^16, depths 8 through 18
wherever one trial was predicted to cost under 30 seconds. That gives

| | |
|---|---|
| cells | 280 |
| seeds per cell | 60 |
| trials | 16,800 |
| `n` range | 26 to 118 |
| wall time | 704 s (11.7 min) on 18 processes |
| peak memory | under 6 GiB |

The 11.7 minutes is worth noting against the 1.6 hours I budgeted: the
throughput constant I had been planning with, 5.5×10^5 join-ops per second, was
measured at a 2^18-budget cell and is far too pessimistic for small budgets.

---

## 2. The capacity bound is hard, not statistical

**Across 120 cells and 7,200 trials at spare ≤ 0, there were zero solves.**

| spare | trials | solved | rate | cells |
|---:|---:|---:|---:|---:|
| −2 | 2,400 | 0 | 0.000 | 40 |
| −1 | 2,400 | 0 | 0.000 | 40 |
| **0** | **2,400** | **0** | **0.000** | **40** |
| +1 | 2,400 | 692 | 0.288 | 40 |
| +2 | 2,400 | 1,287 | 0.536 | 40 |
| +4 | 2,400 | 1,814 | 0.756 | 40 |
| +6 | 2,400 | 2,068 | 0.862 | 40 |

Note where the cliff falls. It is not between `n` inside and `n` outside the
capacity — it is between spare 0 and spare 1. **Exact capacity never solves.**
Result 4 gives a floor on depth; this says the floor is strict, and that a cell
needs at least one bit of room above `n` before it can ever finish. Over 2,400
trials at spare exactly 0 spread across 40 different (budget, depth) pairs, not
one succeeded.

That is the cleanest single statement this harness has produced. It is also a
*negative* bound and therefore the kind that survives: it would take one
counterexample to break, and 2,400 tries did not find one.

---

## 3. Spare alone does not predict the rate — my design hypothesis was wrong

The sweep was built on the expectation that indexing by spare would collapse all
280 cells onto one curve. It does not. Splitting the same numbers by budget:

| budget | −2 | −1 | 0 | +1 | +2 | +4 | +6 |
|---|---|---|---|---|---|---|---|
| 2^6 | 0.000 | 0.000 | 0.000 | 0.014 | 0.109 | 0.315 | 0.508 |
| 2^8 | 0.000 | 0.000 | 0.000 | 0.093 | 0.365 | 0.754 | 0.987 |
| 2^10 | 0.000 | 0.000 | 0.000 | 0.221 | 0.627 | 0.998 | 1.000 |
| 2^12 | 0.000 | 0.000 | 0.000 | 0.469 | 0.992 | 1.000 | 1.000 |
| 2^14 | 0.000 | 0.000 | 0.000 | 0.992 | 1.000 | 1.000 | 1.000 |
| 2^16 | 0.000 | 0.000 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 |

and by depth:

| depth | +1 | +2 | +4 | +6 |
|---|---|---|---|---|
| 8 | 0.800 | 0.969 | 1.000 | 1.000 |
| 10 | 0.380 | 0.770 | 0.977 | 1.000 |
| 12 | 0.000 | 0.458 | 0.779 | 0.983 |
| 14 | 0.000 | 0.000 | 0.550 | 0.694 |
| 16 | 0.000 | 0.000 | 0.008 | 0.458 |
| 18 | 0.000 | 0.000 | 0.000 | 0.000 |

One bit of spare is enough at budget 2^16 and worth almost nothing at 2^6; six
bits is plenty at depth 8 and useless at depth 18. So the rate is governed by
spare *measured against something else*, and that something else is the loss.

---

## 4. The loss relation, and the one result that was tested out of sample

At spare ≤ 0 no trial can solve, so `t` is never clamped and the realised loss is
uncensored. Measured there, `capacity − sum_t` is strikingly tight — the three
spare ≤ 0 columns of any cell agree to two decimal places, because past capacity
the realised `sum_t` is set by the cell and not by `n` at all.

Mean uncensored loss in bits, 60 seeds per entry:

| depth | 2^6 | 2^8 | 2^10 | 2^12 | 2^14 | 2^16 |
|---|---|---|---|---|---|---|
| 8 | 2.17 | 1.30 | 1.03 | 1.02 | 1.00 | 1.00 |
| 10 | 3.62 | 2.18 | 1.92 | 1.18 | 1.00 | — |
| 12 | 5.37 | 3.15 | 2.18 | 2.03 | — | — |
| 14 | 7.18 | 4.32 | 3.22 | — | — | — |
| 16 | 8.32 | 5.62 | — | — | — | — |
| 18 | 10.00 | — | — | — | — | — |

Standard deviations run from 0.00 to 0.96 bits, so these are near-deterministic
cell properties. A least-squares fit in the natural variable gives

> **loss ≈ 3.693 · depth / log2(budget) − 1.870**
>
> R² = 0.9652 over 40 cells, largest residual 1.02 bits

The variable is the same `depth / log2(budget)` that governs the capacity, which
is why it is the natural one rather than a fitted convenience.

**The test that matters.** Both frontier cells run tonight lie outside the fitted
range, at budgets two and four doublings beyond it and at depths the fit never
saw. Neither was used in the fit:

| cell | relation predicts | measured |
|---|---|---|
| budget 2^18, depth 14 (n = 176) | 1.00 bits | **1** |
| budget 2^17, depth 16 (n = 202) | 1.61 bits | **2** |

Two out-of-sample points is two, not twenty, and both were rounded to the
nearest integer in the comparison. But they were not chosen to agree, and the
2^17 depth-16 figure is the one that explains the n = 202 near miss (§5)
independently of having observed it.

### The held-out high-budget test

Two integer-rounded points is thin, and the weakness was specifically at the
high-budget end: the fit stopped at budget 2^16, while the frontier cells live
at 2^17 and 2^18. So three further cells were swept at budgets the relation had
never seen — the only three above 2^16 that fit under half a gigabyte and ninety
seconds a trial — with the same seven spares and 40 seeds each, 840 trials in
369 s on 12 processes alongside the 36 GiB frontier run. The relation was **not**
refitted: the original 40-cell constants were scored against them cold.

| cell (held out) | capacity | relation predicts | measured loss | sd over 120 trials | error |
|---|---|---|---|---|---|
| budget 2^17, depth 8 | 66 | 1.00 | **1.00** | 0.00 | +0.00 |
| budget 2^17, depth 9 | 83 | 1.00 | **1.00** | 0.00 | +0.00 |
| budget 2^18, depth 8 | 68 | 1.00 | **1.00** | 0.00 | +0.00 |

Exact at all three, with zero variance across 120 trials apiece. The solve rates
came out 0.000 at spares −2, −1 and 0 and 1.000 at spares +1, +2, +4 and +6, at
every one of the three cells — so §1's result that exact capacity never solves
now holds up to budget 2^18, and above 2^16 the transition is a step function
with no intermediate regime at all.

Two cautions against reading this as a strong confirmation. The three cells all
sit where the 1-bit floor binds, so the relation is being asked only whether it
agrees with its own floor there, not whether the slope is right; and a measured
loss that is exactly 1.00 with zero variance across 120 trials is a cell whose
loss has saturated at its minimum, which is the easiest kind of value to predict.
The slope's only real tests remain the two frontier cells in the table above.

Per-cell rows:
[solve-frontier-highbudget-cells-2026-12-23.csv](/mnt/project-files/data/solve-frontier-highbudget-cells-2026-12-23.csv);
per-trial rows on pc at `results/sweep_highbudget.csv`. Note in those rows that
the mean loss at spare +2, +4 and +6 reads 2.00, 4.00 and 6.00 exactly: past the
solve point `t` is clamped and `capacity − sum_t` becomes the spare by
construction, which is why only the spare ≤ 0 columns are loss measurements.

### What did *not* work, recorded so it is not retried

Predicting the solve rate at spare `s` as `P(loss < s)`, with the loss
distribution taken from the spare = −2 cell of the same budget and depth, gives a
median error of 0.000 and 118 of 160 comparisons within 0.10 — but **every one of
the 160 errors has the same sign**, under-predicting the rate, with a maximum
error of 1.000. The cause is visible in the per-cell table: conditional on
failing *with* spare available, the realised loss is larger than the
unconditional loss (3.09 against 2.17 at budget 2^6 depth 8). Loss and outcome
are not independent, so the unconditional distribution cannot be compared against
spare to get a rate. This is the same circularity already recorded against
CHANGELOG entry 43's open item, appearing in a new place.

---

## 4a. The practical upshot: effective capacity

The relation is only useful if it changes which cells get run. It does.

> **effective capacity = capacity(budget, depth) − loss(budget, depth)**,
> with the loss floored at 1 bit, the smallest ever observed in any of the 40
> cells. A cell is worth running at `n` only where `n <` effective capacity.

Scored against all 301 cells — the 280 plus the three held-out high-budget cells
— with **leave-one-budget-out refitting**, so each budget's cells were called by
a relation that never saw them. Both forms of the comparison were scored:

| comparison | correct | called solvable, then never solved | called unsolvable, but did solve |
|---|---|---|---|
| `n <` effective capacity | 265 of 301 | **0** | 36 |
| `n ≤` effective capacity | **276 of 301** | **0** | 25 |

The relaxed form is strictly better and still never promises a solve that does
not happen, so it is the one the patch implements. The difference shows up only
where the effective capacity lands exactly on an integer, which is exactly the
high-budget cells where the 1-bit floor binds: at budget 2^17 depth 8 the bound
is 65.0, and n = 65 solved 40 of 40 seeds while the strict form refused it.

**It never promises a solve it cannot deliver**, in either form, and is
conservative in the other direction by up to about two bits at small budget. So
it is a *necessary condition and a planning number, not a guarantee of a solve*, and should be
described that way wherever it is used. §4's failed `P(loss < spare)` attempt is
the reason: the rate cannot be read off the same quantity.

The 1-bit floor is load-bearing. The raw line goes negative at high budget and
shallow depth (−0.17 bits at budget 2^16 depth 8). Unfloored, that one cell was
the single false positive in all 280 — called solvable at n = 64, and it solved
0 of 60 seeds. The floor removes it and takes the dangerous errors to zero. The
held-out cells above are the direct evidence for the floor's *value*: all three
measured a loss of exactly 1.00 bits with no variance, which is the floor itself.

Applied to the cells run tonight, and to the CSIDH-512-sized target:

| cell | capacity | predicted loss | effective capacity | largest n worth running |
|---|---|---|---|---|
| 2^18, depth 14 | 176 | 1.00 | 175.0 | 174 |
| 2^17, depth 16 | 202 | 1.61 | 200.4 | 200 |
| 2^16, depth 16 | 192 | 1.82 | 190.2 | 190 |
| 2^18, depth 19 | 266 | 2.03 | 264.0 | 263 |
| 2^17, depth 20 | 270 | 2.47 | 267.5 | 267 |

Both of the first two runs of the night, n = 176 and n = 202, were above their
cell's line, and both failed; n = 198 was below it and solved. The last two rows are
the first honest statement of which cell would reach n = 257; they cost 190 and
380 GiB, so the arithmetic is available and the hardware is not.

Drafted against the repository as
[effective-capacity.patch](/mnt/project-files/patches/effective-capacity.patch)
(82 lines, `analysis/predict.py`): applies cleanly, 13 of 13 gates pass,
`analysis/test_estimators.py` passes. Not applied and not committed.

### The transition, in the variable that actually collapses it

§3 showed that spare alone does not collapse the 280 cells. **Margin = spare −
predicted loss does.** Every one of the 16,800 trials, binned by margin under
leave-one-budget-out refitting:

| margin | cells | trials | solve rate |
|---|---:|---:|---:|
| below −2 | 131 | 7,740 | **0.000** |
| [−2, −1) | 34 | 2,040 | 0.040 |
| [−1, 0) | 28 | 1,680 | 0.398 |
| [0, +1) | 25 | 1,500 | 0.931 |
| [+1, +2) | 19 | 1,140 | 0.996 |
| +2 and above | 43 | 2,580 | 1.000 |

Flat at zero below −2 over 7,740 trials with not one solve, a sharp rise through
the boundary, saturated above +1. This is the curve §3 was looking for and
failed to find, and it is the strongest evidence that the loss relation is
capturing the right quantity rather than fitting noise.

It also turns the rule from a yes/no into a probability. The boundary bin
[0, +1) solves 93.1% of the time overall; split by budget it runs 0.625 at 2^6
and then 0.977, 0.997, 0.987, 0.992 and 1.000 at 2^8 through 2^16, so the
weakness is confined to the smallest budget, where the relation's residuals were
always largest. For a high-budget cell at the boundary the expectation is about
98%.

### What this says about the repository's own predictor

`analysis/predict.py` already contains the idea — `predict_capacity` compares
spare against a loss — so the concept is not new here. What is new is a
measurement of how well its loss term does. Against the 40 uncensored cells, the
`lam`-based term is **biased low in 36 of 40**, mean absolute error 0.63 bits,
largest 1.55. Biased low means effective capacity too high, which is the
dangerous direction. At the two frontier cells it flips to biased high, giving
3.12 and 4.34 bits against 1 and 2 measured. The module's own header already
says the form is refuted outside its calibration range; this locates the edge.
The patch therefore adds the new relation **beside** it rather than replacing it,
so nothing calibrated against `lam` moves.

---

## 4d. The slope test, at four budgets that were never swept

§4c's three cells all sat where the 1-bit floor binds, so they tested the floor
and not the slope. This closes that gap. The sweep used only **even** budget
exponents, so 2^7, 2^9, 2^11 and 2^13 have never been run at all. Ten cells were
chosen there at depths where the predicted loss is 2.1 to 7.1 bits — well clear
of the floor — subject to fitting under 1.2 GiB and about 32 s a trial so they
could run beside the 36 GiB frontier run. 1,680 trials, 359 s on 8 processes.

**The predictions were written down before any trial ran**
(`results/sweep_slope.prereg.txt` on pc), with the original 40-cell constants,
no refitting and no leave-one-out, because none of these cells is in any fit.

| cell | capacity | predicted loss | measured | sd | error |
|---|---|---|---|---|---|
| 2^7, depth 10 | 50 | 3.40 | 2.43 | 0.60 | −0.97 |
| 2^7, depth 13 | 71 | 4.98 | 4.62 | 0.63 | −0.35 |
| 2^7, depth 16 | 92 | 6.56 | 6.54 | 0.78 | −0.02 |
| 2^7, depth 17 | 99 | 7.08 | 7.67 | 0.80 | +0.58 |
| 2^9, depth 11 | 70 | 2.64 | 2.21 | 0.41 | −0.43 |
| 2^9, depth 14 | 97 | 3.87 | 3.79 | 0.87 | −0.08 |
| 2^9, depth 15 | 106 | 4.28 | 4.25 | 0.72 | −0.03 |
| 2^11, depth 12 | 93 | 2.16 | 2.00 | 0.00 | −0.16 |
| 2^11, depth 14 | 115 | 2.83 | 2.93 | 0.25 | +0.10 |
| 2^13, depth 14 | 133 | 2.11 | 2.00 | 0.00 | −0.11 |

Mean error −0.15 bits, mean absolute error 0.28, largest −0.97. **Eight of the
ten errors are negative**, so the relation slightly over-predicts the loss — the
safe direction, but a real bias of about a sixth of a bit. Calls: 61 of 70
correct, **0 false positives**, 9 conservative. And **0 solves in 720 trials at
spare ≤ 0**, which extends the capacity bound to four more budgets and takes the
running total past 8,000 trials without a single counterexample.

Per-cell rows:
[solve-frontier-slope-cells-2026-12-23.csv](/mnt/project-files/data/solve-frontier-slope-cells-2026-12-23.csv);
per-trial on pc at `results/sweep_slope.csv`, script `sweep_slope.py`.

### This refines §4b: the margin does not give a transferable *rate*

Scoring §4b's margin bins against these 1,680 trials from unseen budgets splits
them in two:

| margin bin | §4b expects | observed here | trials | across cells |
|---|---|---|---|---|
| below −2 | 0.000 | **0.000** | 1,008 | 0.000 to 0.000 |
| [−2,−1) | 0.040 | 0.113 | 168 | 0.000 to 0.667 |
| [−1,0) | 0.398 | 0.655 | 168 | 0.042 to 1.000 |
| [0,+1) | 0.931 | 0.917 | 48 | 0.833 to 1.000 |
| [+1,+2) | 0.996 | 0.993 | 144 | 0.958 to 1.000 |
| ≥ +2 | 1.000 | **1.000** | 144 | 1.000 to 1.000 |

The ends transfer exactly. The two bins just below the boundary do not: the same
margin produced 0.042 at budget 2^11 depth 14 and 1.000 at budget 2^11 depth 12.

**The mechanism is visible in the sd column of the table above, and it corrects
how §4b should be read.** Where the measured loss has sd 0.00 — budget 2^11
depth 12 and 2^13 depth 14 — the solve rate is a pure step: 0, 0, 0, 0, 1, 1, 1
across the seven spares, with nothing in between. Where the loss has spread, the
rate is graded. So the per-cell rate is a *step function at that cell's realised
loss*, and §4b's smooth curve is an average over cells whose loss distributions
have different widths. That curve is still the right summary of the whole sweep,
but it is not a per-cell probability and should not be quoted as one.

The practical consequence: the "about 98% at the boundary" figure quoted for
n = 200 came from the [0,+1) bin, which is the one boundary bin that did
transfer here (0.917 over 48 trials, cells at 0.833 and 1.000). So it is not
refuted — but it rests on two unseen cells, not on the 16,800 trials, and the
bins either side of it scattered badly. State it as "expected to solve" rather
than as a probability.

---

## 5. The frontier runs

Two single-seed runs at the machine's ceiling, each about 110 minutes and
36 GiB, which is why they are single-seed.

**n = 202, budget 2^17, depth 16.** Peak RSS 36.17 GiB (144.6 B per element),
wall 6,620 s, all 16 levels, `sum_t` = 200, **solved = 0**. The capacity of this
cell is exactly 202, so the spare is 0 — the condition that §2 shows never
solves — and the realised loss was 2, matching §4's extrapolation of 1.61. It is
a near miss that was predictable in advance, and it should be reported as
clearing 200 bits, not as a frontier.

**n = 198, same cell, spare 4. SOLVED.** All 198 bits cleared over the full 16
levels, `sum_t` = 198, peak RSS 36.16 GiB (144.6 B per element), wall 6,750 s.
This is the harness's solve frontier: **198 bits, against a recorded previous
best of 136.**

The per-level log shows exactly where the loss went. Capacity at this cell is 15
bits at level 4 plus 17 at each of levels 5 to 15:

```
 lev   vectors   length   live_elems    t  log2M  elapsed_s
   3      4096    65536  268,435,456    0    198       17.9
   4      2048   130948  268,182,645   15    183     2417.9
   5      1024   131072  134,217,728   16    167     5221.0   one bit short
   6       512   130928   67,035,559   17    150     6476.6
   7       256   130726   33,465,960   17    133     6681.9
   8       128   130310   16,679,780   17    116     6730.0
   9        64   129569    8,292,467   17     99     6742.9
  10        32   128108    4,099,473   17     82     6747.0
  11        16   125175    2,002,804   17     65     6748.6
  12         8   119776      958,208   17     48     6749.2
  13         4   131072      524,288   16     32     6749.6   one bit short
  14         2   130731      261,463   17     15     6749.8
  15         1   131072      131,072   15      0     6750.0
```

Two levels short by one bit each, every other level delivering its full 17, and
the last level clamped at 15 because only 15 bits remained. **Measured loss:
exactly 2 bits, against 1.61 predicted.** The spare of 4 covered it with two to
spare.

That makes three consecutive out-of-sample calls by the effective-capacity rule
(§4a): n = 176 called unsolvable and it failed, n = 202 called unsolvable and it
failed, n = 198 called solvable and it solved.

**n = 200, spare 2.** The boundary case — effective capacity is 200.4, so this
is the largest `n` the rule calls worth running, by four tenths of a bit, with
spare 2 against a loss measured at exactly 2. Run next. Note before the result
arrives: the two missing bits at n = 198 fell at levels 5 and 13, and nothing
makes those the same levels at a different `n`, so a single seed at the boundary
cannot settle the rule either way. Seeds at this cell cost nearly two hours each.

### n = 200: an abandoned run, not a failure

The same cell at spare exactly 2 — effective capacity 200.4, so n = 200 is the
last integer the rule calls worth running here, by 0.4 of a bit — was started as
the boundary test. **It was killed on Mason's instruction at 2,933 s of an
expected 6,750, inside level 5 of 16**, and the 36 GiB was freed.

**It produced no verdict.** This cell is untested at n = 200, and nothing from
the partial run counts either for or against the rule. The only thing the log
supports is that it was on track: the ramp through level 4 was identical to
n = 198, the same `t` = 15 and the same 268,182,645 live elements. The run
cannot be resumed part-way, so rerunning it costs the full 112 minutes again.
Partial log, marked as abandoned:
[frontier-run-levels-2026-12-23.log](/mnt/project-files/data/frontier-run-levels-2026-12-23.log).

What it would settle if it is ever rerun: with spare 2 it solves if and only if
the loss is 2 bits or fewer, and at n = 198 the loss was exactly 2 with two bits
of spare left unused. So it is the tightest test of the relation available at
this cell — and by §4d's correction, the right thing to say in advance is
"expected to solve", with no percentage attached to it.

### The machine's ceiling

Sweeping budgets 2^14 to 2^22 against depths 8 to 25 at the measured per-element
cost, under a 55 GiB cap, the highest-capacity cell that fits is n = 202
(budget 2^17, depth 16, 47.5 GiB), followed by 198, 196, 194 and 192 at the same
cost. Nothing above 202 fits at any budget. One further level doubles memory for
17 more bits: depth 17 is 95 GiB, depth 18 is 190 GiB, depth 19 is 380 GiB. So
**202 is this machine's ceiling on capacity, and §2 means the largest `n` it can
actually solve is strictly below it.**

---

## 5a. The budget lever: where its optimum is, and why

Asked whether a much larger budget could be leaned on instead of depth. The
answer has a shape worth recording, because the lever is real and it is already
at its optimum.

Sweeping every budget from 2^6 to 2^30 for n = 257, each at the shallowest depth
the effective-capacity rule admits (full table:
[budget-depth-frontier-2026-12-23.csv](/mnt/project-files/data/budget-depth-frontier-2026-12-23.csv),
which also carries the n = 198 and n = 512 rows):

| budget | depth | peak memory | 1 core, corrected | ops per bit of capacity |
|---|---|---|---|---|
| 2^6 | 51 | 2.3 EiB | 128,011,408 h | 1.9e14 |
| 2^9 | 34 | 72.5 TiB | 4,232 h | 6.5e9 |
| 2^13 | 24 | 1.1 TiB | 42 h | 6.8e7 |
| **2^17** | **20** | **580 GiB** | **31 h** | 4.8e7 |
| **2^19** | **18** | **580 GiB** | **23 h** | **3.7e7** |
| 2^23 | 16 | 2.3 TiB | 82 h | 1.3e8 |
| 2^30 | 14 | 72.5 TiB | 2,602 h | 4.0e9 |

The lever is worth a factor of four billion on memory and five million on cost
per bit of capacity — which is why the harness reaches 198 and not 136. **But it
turns.** Past budget 2^19 the memory climbs again, because shallower trees are
bought by making every level hold budget-sized vectors.

### A closed form for the memory floor, and it is the √n curve again

Peak memory is `max over j of 2^(L−j) · min(2^(2^j), budget)`, and the length
saturates at the budget once `2^j ≥ log2(budget)`. Past that point the terms
halve, so the peak sits at the first saturated level, giving

> `log2(peak elements) ≈ n / log2(budget) + log2(budget)`

Raising the budget shrinks the first term and grows the second, so the minimum
is at `log2(budget) = √n` and the floor is **`2^(2√n)` elements**. Checked
against the measured-constant table at eight targets:

| n | √n | best log2(budget) | 2√n | measured log2(peak) |
|---|---|---|---|---|
| 136 | 11.66 | 14 | 23.32 | 24.00 |
| 176 | 13.27 | 15 | 26.53 | 27.00 |
| 198 | 14.07 | 17 | 28.14 | 28.00 |
| 257 | 16.03 | 19 | 32.06 | 32.00 |
| 384 | 19.60 | 21 | 39.19 | 39.00 |
| 512 | 22.63 | 23 | 45.25 | 45.00 |
| 1024 | 32.00 | 37 | 64.00 | 64.00 |

Within one bit everywhere, exact at 1024. This is the same √n signature already
recorded for the query count, now appearing in the memory instead — and it is
the reason the budget cannot simply be pushed: the exponent is `2√n` whatever
budget you choose, and only the constant moves.

### What this does and does not unblock

The consequence worth stating plainly: **n = 257 is not blocked by time, and not
blocked by the algorithm. It is blocked by 580 GiB of RAM.** At the optimum it
is roughly a day of single-core work. That is a rentable machine rather than an
impossible one, which is a materially different statement from "out of reach",
and it is the first time the obstacle has been located this precisely.

If it is ever run, the cell to pick is **budget 2^17 at depth 20**, not the
fastest. It costs the same 580 GiB and about 31 hours against 23, but it clears
n = 257 by 10.5 bits of margin where budget 2^19 at depth 18 clears it by 1.4 —
and §4d measured the relation's worst error at about a bit, at depths far
shallower than these. For a run that gets one attempt, buy the slack.

Two cautions on the whole table. The wall-time column is the throughput constant
5.5e5 join ops/s corrected by the **4.69×** shortfall measured at the one cell
where a full run can be checked (n = 198 took 6,750 s against 1,440 s predicted);
treat it as an order of magnitude, not a schedule. And depths 18 to 22 are beyond
anything ever run — the deepest tested cell is depth 18 at the smallest budget,
and the frontier cell is depth 16 — so the right-hand half of the table is the
relation extrapolated, not measured.

Finally, n = 512 as a literal hidden-shift size needs 4.5 PiB and about 19 years
on one core. But CSIDH-512 names the prime's bit length; its class group is near
2^257, so the instance that matters is the 580 GiB row.

---

## 6. What this does and does not say

It says the capacity bound is strict and exceptionless over 7,200 trials; that
the loss is a near-deterministic function of depth and budget with a relation
that held at two cells well outside its fitted range; and that these together
predict in advance which cells can solve, which is what the n = 202 run
confirmed by failing.

It does not say anything about CSIDH, about isogenies, or about keys. The object
measured is a hidden shift in Z/2^n recovered by a budget-capped combination
tree with the mask rule. There is no group action, no quantum state, and the
group is Z/2^n rather than a class group. **A solve at `n` should be described
as recovering an `n`-bit hidden shift in this harness, never as recovering an
`n`-bit key** — that substitution is the single easiest ground on which a
reviewer could reject the whole document, and it would be right to.

### Caveats

- One rule (mask), one arity (2), one carry policy (greedy). The interval rule
  has no hash-join equivalent and cannot be run at this scale.
- 60 seeds gives a rate to about ±0.06 at the worst case, so the 0.288 and 0.536
  figures in §2 are shape, not precision.
- The loss relation is a fitted **relation**, not a closed form: it has two
  constants from data. The capacity it is measured against is a closed form.
- The frontier rows are one seed each. They anchor the top of the range and
  carry no distribution.
