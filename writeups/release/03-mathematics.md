# The mathematics: capacity, depth, loss and cost

**Mason Bramer** · 23 December 2026 · repository `collimation-sieve`, tree `737599a`, tag `v0.7.3`

Companion documents: [`01-harness.md`](01-harness.md) defines the object, [`02-results.md`](02-results.md) carries the measurements and the source keys (D1…, N1…, P1…, R1) used here.

Two boundaries apply to every line below, as in the results document, and are not repeated at each one: **`solved` means the schedule cleared `n` bits**, never that a key was recovered (`02-results.md` §6); and **widths past n = 257 are potential reach and are never costed** — no memory figure, wall time or core-day count for them appears in these four documents, though two shipped data files and six evidence notes still carry the withdrawn ones, each now flagged (`02-results.md` §9 item 9 and §10).

This document states each relation, derives the ones that are derivable, and says for every other one what was fitted, over what range, and how it fails outside it. **Nothing here is called a law and nothing is called a discovery:** each result is an identity, a closed form, a measured relation or an open question, and the four are kept apart because conflating them is this project's own recorded failure mode.

---

## 0. Notation and standing

| symbol | meaning |
|---|---|
| `n` | bits to clear; the group is `Z_M` with `M = 2^n` |
| `p` | `log2(budget)`, the cap on labels per vector, in bits |
| `r` | arity — vectors combined per level; `r = 2` throughout unless stated |
| `L` | depth, i.e. number of levels; leaf count is `r^L` and is the query count |
| `m_j` | vector length at level `j` |
| `t_j` | bits cleared at level `j`; `capacity(L) = Σ t_j` for the loss-free schedule |
| `spare` | `capacity(L) − n` |
| `loss` | shortfall of realised survivors against the ideal schedule's own count, in bits |
| `deficit` | `n − Σ t_j`; a run **solves** iff this is zero |
| `P` | **the least power of two strictly greater than `p`** (so `p = 17 ⇒ P = 32`) |
| `j*` | the level at which the budget cap first binds; `2^(j*+1) = P` |

**Counting convention**, as in [`02-results.md`](02-results.md) §4: a **cell** is one `(n, budget, depth)` point; a **setting** is one `(budget, depth)` pair, swept across seven values of `n`. The loss fit's 40 are settings; the planning rule's 301 are cells.

| § | result | standing | fitted constants | range |
|---|---|---|---|---|
| 1 | capacity of the ideal schedule | derived, and verified on 371 recorded cells | 0 | all tested |
| 2 | slack `spare = (c − n) mod p` | derived | 0 | `n` = 12…160 at six budgets |
| 3 | depth `L ≈ n/p`, cost exponent `1/p` | derived; **a rediscovery of Peikert's published formula** | 0 | — |
| 4 | solve identity | identity, residual 0.000 | 0 | 4 + 9 cells, 766 trials |
| 5a | per-level loss, quantile form | derived from a size-biased binomial | 0 | one cell checked in detail |
| 5b | per-level loss, logarithmic average | measured relation | 2 | nine depths at budget 64 |
| 5c | loss at the frontier | measured relation | 2 | depths 8–18, budgets `2^6`–`2^16` |
| 6 | effective capacity | necessary condition, not a guarantee | 2 (from 5c) | **budgets `2^6`–`2^18` only** |
| 7 | peak memory, eager | closed form, measured to 0.00% median | 0 | 44 + 18 cells |
| 7 | peak memory, streaming | order relation; **over-predicts by 1.59×** | 0 | one checked cell |
| 8 | op count and its minimum | **envelope, not a count** — measured element-touches are 0.55× it; minimum constant measured | ~1 | four `n`; touches counted at three cells |
| 9 | the `2^O(√n)` curve | half algebra, half measurement; **generic to the family** | 0 | `n` = 16…121 |
| 10 | fat-level count cost | derived from the scheduling rule, matches measurement | 0 | two budgets, 32 cells |

---

## 1. The ideal schedule, and the capacity it reaches

**Setup.** A level takes vectors of length `m_j`, forms all `m_j^r` combinations, keeps the survivors agreeing on the chosen coordinate — a `2^(−t_j)` fraction — and truncates to the budget. The *loss-free* (ideal) schedule clears as many bits as it can while leaving survivors no more numerous than the budget:

> `t_j = max(0, r·log2(m_j) − p)`,  `m_{j+1} = min(m_j^r / 2^(t_j), 2^p)`,  `m_0 = 2`.

**Three phases follow immediately** (at `r = 2`):

1. **Ramp.** While `2^(j+1) ≤ p` the product still fits under the cap, so `t_j = 0` and the length squares: `log2(m_j) = 2^j`. These levels clear nothing; they exist to grow the vectors.
2. **Transition — exactly one level.** At the first `j` with `2^(j+1) > p`, written `j*`, the cap binds for the first time and that level clears

   > `t_{j*} = 2^(j*+1) − p = P − p`

   leaving `m = budget`.
3. **Steady state.** Every later level has `m = budget`, so it clears `r·p − p = p` bits — one full `log2(budget)` per level.

**Therefore, for `L > j*`:**

> ### `capacity(L) = (P − p) + (L − 1 − j*)·p`

**Worked, at the two cells that matter.** Budget `2^17`: `p = 17`, `P = 32`, `j* = 4`, so the ramp is levels 0–3 clearing nothing, level 4 clears `32 − 17 = 15`, and levels 5 onward clear 17 each. At `L = 16` that is `15 + 11·17 = 202` — the frontier cell's capacity, and exactly the schedule the per-level log records [D5]. Budget `2^6`: `p = 6`, `P = 8`, `j* = 2`, giving the `0, 0, 2` prefix that the loss measurements had to be re-baselined against (§5).

**Verification, and exactly what it covers.** The recursion and the closed form above were each implemented fresh and evaluated against the `capacity` column recorded in the three sweep files — **371 cells, zero mismatches** [D1, D2, D3]. So the derivation and the recorded values agree, and the two forms agree with each other. **It does not validate the repository's `analysis/predict.capacity`**, which was not run or read in this check; confirming that the sweeps' recorded capacities came from it is a separate step, and it needs the repository.

**One caveat that the closed form does not carry.** `t_j` is additionally capped at the bits still outstanding, `log2 M`. The last productive level of a solving run therefore delivers less than `p`: in the n = 198 run, level 15 clears 15 rather than 17 because only 15 bits remained [D5]. Read the per-level log with the ramp and this clamp in mind, or two levels look like losses that are not.

---

## 2. The slack, in closed form

`capacity` increases by exactly `p` per level in the steady state, so modulo `p` it is pinned by the transition level alone. With `c = P − p`:

> ### `spare = capacity(L) − n ≡ (c − n) mod p`

Verified at every integer `n` from 12 to 160 at six budgets [R1]. **`c` is derived, not fitted** — it is `P − p`, the one value the ramp hands to the schedule.

**A notation correction this package makes.** The repository records `c` as `2^p − log2(budget) mod log2(budget)`, in which `2^p` does **not** mean two raised to `log2(budget)`; it means *the least power of two greater than* `p`, i.e. `P` above. At budget `2^17` the intended value is `32 − 17 = 15`, not `2^17 − 17`. The symbol `p` is overloaded in that line, and anyone reading it literally gets a meaningless number. Stated as `c = P − p` it is unambiguous and reproduces every verified row.

**Why `spare` is bounded, which matters later.** `spare ∈ {0, 1, …, p−1}` by construction, while the number of productive levels grows like `n/p`. A threshold placed on `spare` is therefore crossed once and never recrossed as `n` grows — which is why one early threshold result, correct over its eight cells, could not generalise, and why its generalisation's failure was wrongly recorded as a defect in the original measurement.

---

## 3. Depth, and the cost exponent

The smallest depth whose capacity reaches `n` follows by inverting §1:

> `L_floor(n) = j* + 1 + ⌈(n − (P − p)) / p⌉`,  hence  **`L ≈ n / log2(budget)`**

and since the query count is `r^L`, the cost exponent at fixed budget is `1/log2(budget)` — not a constant of the construction but a function of the knob.

**Measured against the floor** [N1]: the slope of `L_min` against `n` at fixed budget is 0.3750, 0.2500, 0.1786 and 0.1429 at budgets 16, 32, 64 and 128, against floors `1/p` of 0.2500, 0.2000, 0.1667 and 0.1429. The overhead ratio falls 1.50 → 1.00: the measured slope **converges to the derived floor from above**. This is what refutes the repository's own earlier inference that raising the budget changes the slope and not the shape; a fixed budget forces a straight line in log space whatever the slope, so two fixed-budget rows can never exhibit a bend.

**Attribution, stated here rather than buried.** This depth relation — in the repository's own earlier notation `d ≈ log_L(N/S0)/(r−1)` — was derived in this project before Peikert's paper was read, and it is **a rediscovery of the depth formula published in eprint 2019/725** (EUROCRYPT 2020, Section 3.3.2). Peikert's `depth = ⌈log(N/S_0)/log(2L/3)⌉` reproduces all five of his Figure 1 depths exactly [N5]. The priority record keys this to parent-child ordering in the commit DAG rather than to recollection. Recording an independent rediscovery as a rediscovery costs nothing; claiming it as new would cost the reader's trust in everything else here.

---

## 4. The solve condition is an identity

> ### `deficit = loss + carry_final − spare`

Maximum absolute residual **0.000** over 250 seeds in each of four cells, re-verified at nine budget-64 cells over 516 trials with residual 0.000 at every one [R1]. It follows that

> a run solves  ⟺  `loss + carry_final ≤ spare`,

and `P(loss + carry ≤ spare)` reproduces every measured solve rate across five cells at two budgets. The identity is what makes the rest of this document a bit-accounting problem rather than a statistical one: **the capacity side is derivable and only the loss side has to be measured.**

*Scope:* `carry` is the fractional bit left when `t_j` is floored, banked for later levels. Both carry policies are inventions of this project with no counterpart in the published algorithm, so the identity is exact about an object that is partly this project's own.

---

## 5. The loss, which is the only part that must be measured

### 5a. Per level, with no fitted parameter

`collimate` draws its surviving bucket **size-weighted**, so the chosen bucket's occupancy is a *size-biased* binomial rather than a plain one, and the per-level loss is that distribution's lower quantile expressed in bits. Closed form against measurement at the checked cell: mean 64.984 against 65.12, sd 7.936 against 7.88 — **no fitted parameter** [R1].

**Composing it over a schedule needs a gate, and the gate is not a mechanism.** Summing the per-level form over a schedule over-predicts by about 1.7× with the error *growing* in depth, because the realised survivor count recovers on alternate levels and a straight sum never lets it. A single fitted duty parameter (`DUTY = 0.1267`) gates the off-beat and lands the totals at RMS 0.268 bits, while the per-level profile stays about one level out of phase (per-level RMS ≈ 0.98 bits). **Totals land because totals are phase-invariant.** The phase diagnosis that followed was stated with more confidence than it earned and its repair failed. Use the gated form for totals and the quantile form per level.

### 5b. The logarithmic average

> `lambda(p_levels) = 0.321·ln(p_levels) − 0.328` — nine depths at budget 64, SSE 6.3× lower than a linear fit [R1]

**What this fit is silent about.** It averages three mechanisms that move independently: a first-lossy-level loss that saturates (0.132 → 1.860 over `L` = 6…12, pinned at 2.0 from `L` = 15), a depth-dependent alternation, and an envelope linear in `log2(pool)` with a decaying slope. A logarithm is what the average of those looks like. At the frontier this term is **biased low in 36 of those 40 settings by up to 1.55 bits — the dangerous direction** — and flips to biased high by over 2 bits at the two frontier cells [D1]. Its own header already declares it refuted outside its range; §5c is what replaced it there.

### 5c. The loss at the frontier

Measured where nothing can solve, hence uncensored, the loss has standard deviation 0.00 to 0.87 bits over the 70 slope cells and 0.00 at all 21 held-out cells [D3, D2], and is exactly 1.00 with zero variance at high budget and shallow depth. The sweep file carries no standard-deviation column, so the earlier "0.00 to 0.96 [D1, D2]" was unsourced; see `02-results.md` §4. Least squares in the variable that governs the capacity:

> ### `loss ≈ 3.684 · L / p − 1.862`, floored at 1 bit
> R² = 0.965 over 40 settings, largest residual 1.02 bits [D1, N2]

**Standing: two constants fitted to data, subtracted from a closed form that is derived.** Fitted on **even** budget exponents `2^6`…`2^16` only, at depths 8–18.

**How it fails, measured cold:**

- At the four odd exponents never swept (`2^7`, `2^9`, `2^11`, `2^13`), ten settings — 70 cells — with predictions written down before the runs and no refitting: mean absolute error 0.28 bits, largest 0.97, **mean error −0.15** [D3]. Eight of the ten errors are negative, so **the relation over-predicts the loss by about a sixth of a bit.** Safe for choosing cells and a real bias all the same — two of the ten settings solved 24 of 24 seeds at an `n` the rule refused.
- At budgets `2^17`/`2^18` it predicted 1.00 bits and measured exactly 1.00 with zero variance over 120 trials apiece [D2]. **This is a weak test and must not be quoted as a strong one:** all three cells sit where the 1-bit floor binds, so the relation is being asked whether it agrees with its own floor rather than whether its slope is right, and a value saturated at its minimum with zero variance is the easiest there is to predict.
- If the relation is ever refitted, expect the intercept to move.

**And the bound that needs no fit at all:** zero solves in 7,200 trials at `spare ≤ 0` across 120 cells [D1], plus a further 720 trials at the four unseen exponents [D3]. `capacity(L) ≥ n` is necessary, strictly, over more than 8,000 trials with no counterexample. **This is a negative bound, so one counterexample refutes it** — which is exactly why it is the most durable statement in the package.

---

## 6. Effective capacity: a planning number, not a guarantee

> ### `effective capacity = capacity(L) − loss`, and a cell is worth running at `n` only where `n ≤ effective capacity`

Leave-one-budget-out refitting across all 301 cells: **no cell called solvable that then never solved**, 25 called unsolvable that did — 276 of 301 correct [D1, D2, N2]. The strict comparison `n <` scores 265 of 301 with the same zero false positives, so the relaxed `n ≤` form is the one to use.

**Range, and it is not optional: `2^6` ≤ budget ≤ `2^18`.** Below `2^6` the rule produces its first false positives — n=36 at budget `2^4` depth 14 was called solvable (effective capacity 36.95) and measured rate 0.467; n=64 at budget `2^5` depth 18 was called solvable (66.58) and measured 0.067 [D12, N7]. At `2^6` and above it held at **40 of 40** cells inside that range, and 41 of 41 if the single budget-`2^19` cell is counted; lowest rate 0.967, at n=100, budget `2^9`, depth 15. An earlier draft said 37 of 37: the shipped file holds 44 cells, 41 of them at `2^6` or above [D12].

**And it classifies rather than rates.** Each cell's solve rate is a step function at that cell's *own realised loss*; where the measured loss has standard deviation 0.00, the rate across seven spares is `0,0,0,0,1,1,1` with nothing between. The smooth transition seen in margin — `margin = spare − predicted loss`, binning all 16,800 trials to 0.000 / 0.040 / 0.398 / 0.931 / 0.996 / 1.000 under leave-one-budget-out refitting, and to 0.001 / 0.066 / 0.471 / 0.987 / 0.999 / 1.000 under the published constants of §5c — is an **average over cells whose loss distributions have different widths**, not a per-cell probability [D1, D3, N3]. The lowest bin is empty only under the refit; under the published constants it carries 11 solves in 8,280 trials, all from two budget `2^6` cells (`02-results.md` §4). Its ends transfer exactly to unseen budgets; the two bins just below the boundary do not, one of them ranging 0.042 to 1.000 across cells. **Never quote a margin bin as one cell's chance of solving.**

---

## 7. Peak memory

### 7a. The eager evaluator, in closed form

At level `j` there are `2^(L−j)` vectors, each holding `min(2^(2^j), budget)` labels, so

> ### `peak = max_j  2^(L−j) · min(2^(2^j), budget)` live elements

The maximum sits at the transition level `j*` — **where the cap first binds while the pool is still wide** — not at the leaf pool and not inside collimation. Measured: median error **0.00%**, worst 0.77%, across all 44 cells of the budget-lever sweep [D12, N7] — not to be confused with the loss fit's 40 settings; exact in 15 of 18 earlier cells, a tight upper bound in the other three, with the predicted peak *level* correct in all 18 [R1].

### 7b. Why `√n` is the optimum, derived

Substituting `L ≈ n/p` and `2^(L−j*)·budget` for the peak gives `log2(peak) ≈ n/p + p`. Minimising over `p`:

> `d/dp (n/p + p) = 0 ⇒ p = √n ⇒ log2(peak) ≈ 2√n`

so the memory floor is **`2^(2√n)` elements, attained at `log2(budget) = √n`**. Measured minima: `2^13.00`, `2^15.99`, `2^19.99`, `2^23.99` at `n` = 36, 64, 100, 144, against `2√n` = 12, 16, 20, 24 [D12, N7]. The cheapest *budget* measures one to two bits above `√n`, because depth moves in whole levels.

**The curve is jagged, and the closed form locates the valley but not the step.** At n=100, 125M ops at budget `2^14` against 18.8M at `2^15`; at n=64, budget `2^16` could not be run at all under a 10 GiB per-trial cap while `2^17` — one bit higher, one level shallower — runs in 0.13 GiB and 1.6 s [N7]. **Read the measured table, not only the formula.**

### 7c. The streaming evaluator

A depth-first walk holds one vector per level on the active root-to-leaf path and regenerates nodes on demand, so

> `peak ≈ L · budget` elements — linear in depth, against `2^(L−j*)·budget` eager.

Measured against eager, schedule complete in all three cells: 10.9×, 65.5×, 1,101× at n = 42, 60, 96 [D7]. At n = 257 the measured peak was 1,361,067 live elements and 129.4 MiB resident, against `2^32` elements eager [D6, P1]. **That 129.4 MiB is a schedule-reach figure and never a recovery cost**: nothing was planted in that run, and recovery without the real survivors of the fat level measures 0.00 (`02-results.md` §6.2). The eager figure is still what a recovery would have to provision.

**The order relation is right and the constant is not: the closed form over-predicts this peak by 1.59×**, because it charges a full `budget` at every level while the realised vectors run shorter at several of them. Conservative, i.e. the safe direction — and it is the only place the estimate could be checked against a real run, so treat `L·budget` as an upper bound rather than an estimate.

**Which evaluator a memory figure refers to must always be stated**, and so must its bytes-per-element convention: the same `2^28` elements is 36.2 GiB at 145 B/element and 47.5 GiB at 190 B/element, and the repository's feasibility module still assumes 40 B with a safety factor of 3.0. Measured per-element costs range 94–147 B across nine cells, with 99.7 B measured in the n=257 run.

---

## 8. Operation count

Each level performs about `2^(L−j)·m_j^r` elementary combinations, dominated by the saturated levels, giving

> `ops ≈ 2^L · budget`  —  equivalently `2^(L+p)`

which is the same quantity as the eager peak up to the ramp, so **ops and memory are one lever and not two**. Read it as an **envelope**: counted in an instrumented copy of the streaming script, real element-touches are 0.54 to 0.57 times this, and the notional pair count is 29 to 30 times it (see below). Minimising as in §7b gives the measured minimum

> `log2(min ops) − 2√n` = 3.17, 2.47, 2.34, 2.26 at `n` = 36, 64, 100, 144 [N7]

i.e. about `2^(2√n + 2.2)`, with the constant **approached from above over four points** — treat 2.2 as an upper trend, not a fitted constant.

**Do not size a cell by dividing this form by a rate.** Three "single-core throughput" figures are on the record — 5.7e7 to 6.7e7 "element-ops/s" across three runs, the spread being two timings of the same n=190 cell (150.2 s and 127.8 s, cause unestablished — see `02-results.md` §9) [D6, D10, P1] — and **none of them is a measured throughput, because the form above is an envelope rather than a count.** The streaming script has no operation counter; those rates were hand-computed from `2 · 2^L · budget`, while an instrumented copy counts element-touches at **0.54 to 0.57 times `2^L · budget`**, the join being linear in the sum of the two input lengths rather than their product. Pairing a rate with the form under-predicts the one measured wall time by exactly two. Size a cell instead by ratio against that run — `wall ≈ 4,152.8 s × (2^L · budget) / (2^20 · 2^17)`, times 1.6 for the observed spread — and see `02-results.md` §5, which also names the two other op conventions in the shipped files.

**The hash-join reformulation.** Replacing the `m_1·m_2` product enumeration with a bucketed lookup reduces one collimation from `O(m_1·m_2)` to `O(m_1 + m_2 + survivors)`: measured 2.8×, 6.7× and 14.1× faster at budgets 64, 128 and 256, **bit-identical over 400 of 400 randomised cases** [N6]. It buys time and **not** memory — measured bytes per element 94.3/147.4/128.2 for the direct rule against 102.4/128.4/98.4 for the join, within 1.6× and slightly worse in two cells of three.

---

## 9. The `2^O(√n)` curve, and exactly how much it establishes

Setting `budget = 2^⌈√n⌉` makes the capacity floor of §3 equal `√n` **by arithmetic alone**. The measured content is the separate claim that the loss overhead stays bounded instead of consuming the gain:

| n | 16 | 25 | 36 | 49 | 64 | 81 | 100 | 121 |
|---|---|---|---|---|---|---|---|---|
| `L_min` (rate ≥ 0.5) | 7 | 8 | 10 | 11 | 12 | 13 | 14 | 15 |
| `L_min − √n` | 3 | 3 | 4 | 4 | 4 | 4 | 4 | 4 |
| `L_min / √n` | 1.750 | 1.600 | 1.667 | 1.571 | 1.500 | 1.444 | 1.400 | 1.364 |

`L_min − √n` holds at 4 over the last six points, while `L_min/n` falls from 0.438 to 0.124 across all eight — a factor of 3.5 — so **queries = `2^(√n + 4)` over `n` = 36…121** [N1]. (The table's third row is `L_min/√n`, a different quantity, which falls only from 1.750 to 1.364.)

**What the statistics do not do.** Over `n` = 16…121 a `√n` curve and a straight line are not separated by goodness of fit. **The constant offset and the capacity algebra carry this, not the regression.**

**And the objection a reviewer raises first, which this document raises for them.** A classical Wagner-style generalized birthday `k`-tree also achieves `2^O(√n)` in both time and memory and is structurally the same budget-capped combination tree; **any** budget-capped level-doubling scheme at budget `2^√n` gives `2^O(√n)`. So the curve is **necessary and not sufficient** for membership in the sieve family. Two further measurements sharpen the objection rather than answering it: the mask and interval collimation rules give **identical** `L_min` at `n` = 16, 25, 36, 49 [N1], so the curve belongs to the tree and not to collimation; and the interval rule, which is Peikert's, moves nothing.

*(One weaker form of the objection is wrong and should not be used: plain meet-in-the-middle does not give `2^O(√n)` — a one-level merge needs a `2^(n/2)` table and yields about `2^(n−√n)`. The multi-level tree is what reaches `2^O(√n)`, so Wagner and not MITM is the right neighbour.)*

**What would settle membership** is Peikert's interval relation `S_0 ≈ S·L^((r−1)/r)`, which holds because his survivors occupy an interval where these occupy a congruence class. **Reproducing that relation, not the cost exponent, is the test** — and reaching it means an explicit range size fixed in advance, arity as a real parameter, both regularization modes with the discard fraction, a query count against a real group order rather than `L_min` on `M = 2^n`, and replacing the level-wide scheduling read.

---

## 10. The fat level is a count, not a set of values

The scheduling rule reads `m = min_v |v|` and nothing else:

> `t_j = ⌊log2(m_j^r / budget)⌋`

so scaling the survivor count at one level by a factor `f` reduces that level's `t` by `r·log2(1/f)` bits before flooring, and the run still solves iff the spare absorbs the shortfall:

> ### cutting the count by `f` at one level costs about `r·log2(1/f)` bits of capacity, at that level only

Measured over 32 cells at two budgets, 150–200 seeds each — the smallest spare at which each kept fraction still solves (rate ≥ 0.5) [D8]:

| kept fraction `f` | budget `2^8` | budget `2^10` | `r·log2(1/f)` |
|---|---|---|---|
| 1.00 | 2 | 2 | 0.0 |
| 0.75 | 2 | — | 0.8 |
| 0.50 | 4 | 4 | 2.0 |
| 0.25 | 6 | 6 | 4.0 |
| 0.10 | — | 10 | 6.6 |

`f = 0.5` and `f = 0.25` land exactly on the arithmetic at both budgets; `f = 0.75`'s 0.8 bits are absorbed within the spare already there; `f = 0.10` sits between the grid's 6 and 10, consistent with 6.6 but unresolved because spare 8 was never run.

**The corollary, and its hard limit.** Because only the count enters, survivors at that level are *exchangeable for the schedule*: replacing every one of them with fresh uniform values at the same count still completes the schedule at 0.99–1.00 [D9]. **They are not exchangeable for recovery.** A final survivor yields a planted secret only if its entire lineage to the leaves is real, and each root survivor draws one element from each of the fat level's 64 nodes, so keeping a fraction `f` leaves a clean lineage with probability about `f^64` — which at `f = 0.5` is 5e-20. Measured recovery with the real survivors discarded: **0.00** in every condition tested [D9]. The bookkeeping and the secret live in different quantities, and §10's arithmetic applies only to the first.

---

## 11. What is not derived here

Open, and stated as questions rather than as near-misses:

1. **The two constants of §5c.** `3.684` and `−1.862` are fitted. A derivation would most plausibly come from composing the size-biased quantile of §5a over a schedule without the duty gate — which is exactly where the current composition is one level out of phase.
2. **The phase of the per-level composition.** The gate lands totals and not profiles, and one attempt to repair the phase failed. Until that closes, the per-level form and the total form are two results, not one.
3. **A non-power-of-two modulus.** Every statement above assumes `M = 2^n`. The carry accounting, the slack closed form and the whole bit ledger are modular-arithmetic statements about a power-of-two group order; a real class group has none. This is not a parameter change.
4. **Arity beyond `r = 2`.** The relations are written with `r` and measured almost entirely at `r = 2`; `t` scaling as `(r − 1)` per level is stated in the code and not established by measurement here.
5. **The level-wide read itself.** The solve rate near `L_min` depends on a minimum taken across a whole level, which the published algorithm does not contain, and `L_min` is defined by that rate — so replacing it is a replacement of the model's core rule and voids the calibration behind §5b, §5c, the duty gate and the n = 136 confirmation. **That is the price of the discriminating gate, and it is an open decision rather than an open calculation.**

---

## 12. Sources

Source keys resolve in [`02-results.md`](02-results.md) §10. The two checks run specifically for this document:

- The capacity recursion of §1 and its closed form were evaluated against the recorded `capacity` column of **every cell in `data/solve-frontier-{sweep,highbudget,slope}-cells-2026-12-23.csv` — 371 cells, 0 mismatches** [D1, D2, D3], and against the per-level schedule in `data/frontier-run-levels-2026-12-23.log` [D5]. Both implementations are this document's own; the repository's `analysis/predict.capacity` was not exercised.
- The `c = P − p` reading of §2 was checked at budgets `2^6`, `2^17` and `2^18` against the recorded capacities, which the literal reading of the repository's notation cannot reproduce.

Both are arithmetic on files already in this package; neither is a new measurement of the model.
