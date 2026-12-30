# Results

**Mason Bramer** · 23 December 2026 · repository `collimation-sieve`, tree `737599a`, tag `v0.7.3`

Every figure below carries a bracketed source key; the keys resolve in §10. Read [`01-harness.md`](01-harness.md) first: it defines the object, and **every number here is a number about that object and not about any deployed cryptosystem.** The derivations behind the relations quoted here — capacity, depth, the loss, peak memory, the cost minimum and the fat-level count rule — are in [`03-mathematics.md`](03-mathematics.md).

Two boundaries apply to the whole document and are not repeated at every line:

- **`solved` means the schedule cleared `n` bits** (`M == 1`), not that a key was recovered. §6 measures the difference rather than arguing about it.
- **Widths past n = 257 are stated as potential reach and are never costed.** No memory figure, wall time or core-day count for them appears anywhere in **these four documents**. The evidence notes that ship beside them predate the decision and still carry the withdrawn figures; each now carries a dated scope header withdrawing them (§9 item 9).

---

## 1. What each result is

| | Category | Fitted constants |
|---|---|---|
| R1 solve condition | identity | none |
| R2 schedule slack | closed form | none |
| R3 peak memory | closed form | none |
| R4 depth floor | closed form, strict by measurement | none |
| R5 per-level loss | empirical relation | 2 |
| R6 depth classifier | empirical relation | none structural |
| R7 loss at the frontier | empirical relation | 2 |
| R8 streaming peak | measured, with a closed form that over-predicts | none |
| R9 schedule reach ≠ key recovery | measured | none |

---

## 2. Exact, with no fitted parameters

**R1. The solve condition is an identity.** `deficit = loss + carry_final − spare`, maximum absolute residual 0.000 over 250 seeds in each of four cells, re-verified at nine budget-64 cells over 516 trials with residual 0.000 at every one, mean carry reproducing the four originally recorded values (1.69 against 1.716 at n=40, L=10) [R1]. Therefore a run solves iff `loss + carry_final ≤ spare`, and `P(loss + carry ≤ spare)` reproduces every measured solve rate across five cells at two budgets. *Scope:* the carry rules the identity describes are inventions of this project.

**R2. Closed form for the schedule's slack.** `spare = (c − n) mod log2(budget)` with `c = 2^p − log2(budget) mod log2(budget)`, verified at every integer `n` from 12 to 160 at six budgets [R1]. `c` is derived, not fitted.

**R3. Peak memory of the eager evaluator.** `peak = max_j 2^(L−j)·min(2^(2^j), budget)` live elements: exact in 15 of 18 measured cells, a tight upper bound in the remaining three, with the predicted peak **level** correct in all 18 [R1]. The peak sits mid-run, where the budget cap first binds while the pool is still wide — not at the leaf pool, and not inside collimation. Minimised at `log2(budget) = √n`, where it gives the floor `2^(2√n)` elements.

**R4. A floor on depth, strict.** `ideal_levels(n) ≤ L_min` at all nine originally measured points [R1], and the sweep of §4 found **zero solves in 7,200 trials at or below exact capacity** [D1]. Below the floor a solve is arithmetically impossible.

---

## 3. Measured relations and scaling

**R5. Per-level loss is logarithmic in depth, as an average.** `lambda(p) = 0.321·ln(p) − 0.328`, nine depths, SSE 6.3× lower than a linear fit [R1]. The average covers three mechanisms that move independently: a first-lossy-level loss that saturates (0.132 → 1.860 over `L` = 6…12, pinned at 2.0 from `L` = 15), a depth-dependent alternation, and an envelope linear in `log2(pool)` with a decaying slope. A logarithm is what the average of those looks like; **the fit is silent about each of them.**

**R6. L_min is the depth floor plus the loss.** `L_min` = smallest `L` with `capacity(L) − n > total_loss(L)`: exact at all nine measured `n` from 16 to 80 at budget 64, correct on 8 of 9 cells at budgets 16, 32, 128 and 1024, with no fitted structural constants [R1]. The single miss is a cell two bits from threshold whose rate is 0.012. The rule compares spare against the loss's **mean**, so **it classifies and does not rate**; `P(loss + carry ≤ spare)` is the right object near the threshold.

### 3.1 The `2^O(√n)` curve

`L_min` with budget grown as `2^⌈√n⌉`; 24 seeds a cell, **L_min defined as rate ≥ 0.5**, mask rule, arity 2, greedy carry [N1]:

| n | budget | L_min | L_min − √n | L_min / n |
|---|---|---|---|---|
| 16 | 16 | 7 | 3 | 0.4375 |
| 25 | 32 | 8 | 3 | 0.3200 |
| 36 | 64 | 10 | 4 | 0.2778 |
| 49 | 128 | 11 | 4 | 0.2245 |
| 64 | 256 | 12 | 4 | 0.1875 |
| 81 | 512 | 13 | 4 | 0.1605 |
| 100 | 1024 | 14 | 4 | 0.1400 |
| 121 | 2048 | 15 | 4 | 0.1240 |

`L_min − √n` holds at 4 over the last six points while `L_min/n` falls by a factor of 3.5, so queries `= 2^(√n + 4)` over that range.

**Half of this is arithmetic and half is measurement, and the division is the result.** R4's capacity floor is `n/log2(budget)`, which becomes `√n` when `budget = 2^√n` with no measurement at all. The empirical half is that the loss overhead stays bounded rather than consuming the gain: `L_min/√n` runs 1.750, 1.600, 1.667, 1.571, 1.500, 1.444, 1.400, 1.364, declining. **What the statistics do not do:** over `n` = 16…121 a `√n` curve and a straight line are not separated by goodness of fit. The constant offset and the capacity algebra carry the claim; the regression does not.

**The cost exponent is not a constant of the construction.** At fixed budget, the slope of `L_min` against `n` is 0.3750, 0.2500, 0.1786 and 0.1429 at budgets 16, 32, 64 and 128, against floors `1/log2(budget)` of 0.2500, 0.2000, 0.1667 and 0.1429 — converging, with the overhead ratio falling from 1.50 to 1.00 [N1]. Every earlier measurement in this project was taken at a fixed budget, which forces a straight line in log space whatever its slope. This is what refutes the repository's own "raising the budget changes the slope and not the shape".

**Both collimation rules give identical `L_min`** at `n` = 16, 25, 36 and 49 [N1]. The `√n` shape therefore belongs to the budget-capped tree, **not to collimation** — which is the objection of §7.2 and not a result in the project's favour.

---

## 4. The solve frontier

**The sweep.** 280 cells, 60 seeds each, 16,800 trials, budgets `2^6` to `2^16` and depths 8 to 18, each cell placed at a known `spare = capacity(budget, depth) − n` rather than at an `n` chosen by hand; 704 s on 18 processes, under 6 GiB [D1]. Later extended by 21 held-out cells at budgets `2^17` and `2^18` [D2] and 70 cells at four odd exponents never swept [D3].

**Counting convention, because this record has mixed two.** A **cell** is one `(n, budget, depth)` point, as [`01-harness.md`](01-harness.md) §1.3 defines it; a **setting** is one `(budget, depth)` pair, which each sweep ran across seven values of `n`. So the 301 cells scored below are 301 such points, arising from 43 settings; the loss fit's "40" are settings, not cells. Every count in this document now uses that convention.

**Exact capacity never solves.** Zero solves in 7,200 trials at `spare ≤ 0` across 120 cells [D1]; the transition lies between spare 0 and spare 1. **This is a negative bound and therefore the most durable statement in the package:** one counterexample would break it, and 2,400 trials at spare exactly 0 did not produce one.

**The loss is a near-deterministic property of a cell.** Measured where nothing can solve, and therefore uncensored, its standard deviation runs **0.00 to 0.87 bits across the 70 slope cells and is 0.00 at every one of the 21 held-out cells** [D3, D2], and the loss is exactly 1.00 with zero variance at high budget and shallow depth. The sweep file records per-cell means only, so no standard deviation for its 280 cells ships here [D1]; an earlier draft quoted "0.00 to 0.96" against D1 and D2, which neither file supports. A least-squares fit in the variable that governs the capacity:

> **R7.**  `loss ≈ 3.684 · depth / log2(budget) − 1.862`, floored at 1 bit
> R² = 0.965 over 40 settings, largest residual 1.02 bits [D1, N2]

Two constants fitted to data, subtracted from a closed form that is derived. **The capacity can be derived; the loss can only be measured.**

**Effective capacity.** `effective capacity = capacity − loss`, calling a cell worth running at `n` only where `n ≤` that bound. Under leave-one-budget-out refitting across all 301 cells: **no cell called solvable that then never solved**, and 25 called unsolvable that did — 276 of 301 correct [D1, D2, N2]. The strict comparison `n <` scores 265 of 301 with the same zero false positives, so the relaxed `n ≤` form is the one to use. Either way it supplies **a necessary condition and a planning number, not a guarantee.** Applied to three cells it had never seen, at budgets and depths beyond its fitted range [D2, D5]:

| cell | n | effective capacity | predicted loss | called | measured |
|---|---|---|---|---|---|
| 2^18, depth 14 | 176 | 175.0 | 1.00 | no | did not solve, `sum_t` 175, loss 1 |
| 2^17, depth 16 | 202 | 200.4 | 1.61 | no | did not solve, `sum_t` 200, loss 2 |
| 2^17, depth 16 | 198 | 200.4 | 1.61 | **yes** | **solved**, `sum_t` 198, loss exactly 2 |

**The caution these three rows invite, which they did not carry before.** Capacity is 176 at `2^18`/depth 14 and 202 at `2^17`/depth 16, so the first two rows sit at **`spare = 0` exactly** — where R4's fit-free bound already forbids a solve across 7,200 trials. They agree with the fitted rule, but they could not have disagreed with it without contradicting the stronger, unfitted result; so the fitted loss term is tested in this table by **one cell, n = 198, at one seed**. Nor does either failed run resolve to a file in this package: [D4] holds predictions rather than outcomes, [D5] is the n=198 level log plus the abandoned n=200 run, and the held-out sweep [D2] covers depths 8 and 9 at these budgets, not 14 and 16 — so those two rows rest on the sweep note's prose [N2] alone, against this package's own promise that every figure resolves to the file it came from. Read the table as the record of what was predicted and run on 23 December, not as three independent confirmations.

**Held out at two budgets.** The fit stopped at budget `2^16` while the frontier cells sit at `2^17` and `2^18`, so three further settings — 21 cells — were swept at budgets the relation had never seen, 840 trials, original constants, no refitting. Predicted loss 1.00 bits at all three; measured exactly 1.00 with zero variance over 120 trials apiece, rate 0.000 at spares −2, −1 and 0 and 1.000 at +1 and above [D2]. **Two cautions, because exact agreement invites over-reading:** all three sit where the 1-bit floor binds, so the relation is being asked whether it agrees with its own floor rather than whether its slope is right, and a loss saturated at its minimum with zero variance is the easiest value there is to predict.

**The slope, tested where the floor does not bind.** The sweep used only even budget exponents, so `2^7`, `2^9`, `2^11` and `2^13` had never been run. Ten settings — 70 cells — were taken there at depths where the predicted loss is 2.1 to 7.1 bits, predictions written down before any trial ran, constants not refitted, 1,680 trials [D3]:

| setting | predicted loss | measured | sd | error |
|---|---|---|---|---|
| 2^7, depth 10 | 3.40 | 2.43 | 0.60 | −0.97 |
| 2^7, depth 13 | 4.98 | 4.62 | 0.63 | −0.35 |
| 2^7, depth 16 | 6.56 | 6.54 | 0.78 | −0.02 |
| 2^7, depth 17 | 7.08 | 7.67 | 0.80 | +0.58 |
| 2^9, depth 11 | 2.64 | 2.21 | 0.41 | −0.43 |
| 2^9, depth 14 | 3.87 | 3.79 | 0.87 | −0.08 |
| 2^9, depth 15 | 4.28 | 4.25 | 0.72 | −0.03 |
| 2^11, depth 12 | 2.16 | 2.00 | 0.00 | −0.16 |
| 2^11, depth 14 | 2.83 | 2.93 | 0.25 | +0.10 |
| 2^13, depth 14 | 2.11 | 2.00 | 0.00 | −0.11 |

Mean absolute error 0.28 bits, largest 0.97, no false positives, no solve in any of the 720 trials at `spare ≤ 0`. **Eight of the ten errors are negative**, so the relation over-predicts the loss by roughly a sixth of a bit. That is the safe direction for choosing cells, but it is a real bias and it costs real cells: budget `2^11` depth 12 and budget `2^13` depth 14 both solved 24 of 24 seeds at an `n` the rule refused, because it put their loss at 2.16 and 2.11 against a measured 2.00.

**The transition collapses in margin, not in spare.** Spare alone does not predict the rate: one bit of spare is worth 1.000 at budget `2^16` and 0.014 at `2^6`. **Margin = spare − predicted loss** does. Which constants predict that loss changes the lowest bin, so both scorings are given, and the difference is the whole of the honesty here.

*Under leave-one-budget-out refitting*, each cell scored by constants fitted without its own budget, all 16,800 trials bin to **0.000 below −2 over 7,860 trials** — 131 cells, not one solve — then 0.040, 0.398, 0.931, 0.996 and 1.000 [D1]. That is the scoring the sweep note used, and re-derived independently for this document it reproduces that note's cell counts exactly (131 / 34 / 28 / 25 / 19 / 43). The note and the earlier drafts both quoted 7,740 trials for the first bin; 131 cells at 60 seeds is 7,860, and 7,860 is what the recomputation gives.

*Under R7's published constants* — the ones anyone applying the relation would use, since nobody refits per budget in practice — **the lowest bin is not empty: 8,280 trials below −2 carry 11 solves (0.001)**, then 0.066, 0.471, 0.987, 0.999 and 1.000. All 11 come from two cells, both at budget `2^6`: margin −2.05, 9 of 60 seeds, and margin −2.28, 2 of 60 [D1]. That is the lowest budget the planning rule is valid at and the one whose residuals were always largest, so the exception sits exactly on the documented boundary rather than in the middle of the range — but a "zero solves below −2" claim belongs to the refit, and stating it of the published constants would be wrong.

That a fitted relation produces a clean monotone transition in a variable nothing else collapses is still the evidence it has caught the right quantity rather than fitted noise. The transition is monotone under both scorings; only the floor of the lowest bin moves.

**That curve is not a per-cell probability.** Scored on 1,680 trials from budgets it had never seen, its ends transfer exactly — 0.000 below −2 over 1,008 trials, 1.000 at margin ≥ +2 — while the two bins just below the boundary do not: the bin at [−1, 0) was expected at 0.398 and ran from 0.042 to 1.000 across cells [D3, N3]. The mechanism is in the loss variance. Where a cell's measured loss has standard deviation 0.00, its rate is a pure step across the seven spares — 0, 0, 0, 0, 1, 1, 1, with nothing between; where the loss has spread, the rate is graded. **Each cell's rate is a step function at that cell's own realised loss, and the smooth curve is an average over cells whose loss distributions have different widths.** The aggregate stands as a summary of the sweep; reading it as a single cell's chance of solving does not. An earlier message in this work quoted "about 98%" for one pending run on exactly that misreading.

**The frontier is a solve at n = 198** — budget `2^17`, depth 16, capacity 202, spare 4, over the full 16 levels, 6,750 s (1 h 53 min), against a recorded previous best of 136 [D5]. The per-level log shows two levels delivering 16 bits where 17 were available and every other level delivering its full 17: **the two bits of loss, located.** Peak is `2^28` live elements [D7] — 36.2 GiB at 145 B/element, 47.5 GiB at the 190 B/element convention used in some earlier rows of this record (§9).

**Cost.** Wall time and memory at a cell depend only on budget and depth, **never on `n`**, so every `n` at the frontier cell costs the same: there is no cheap `n` [D4]. The machine's ceiling with the eager evaluator is capacity 202, and one further level doubles memory for 17 more bits. Reaching a CSIDH-512-sized n = 257 eagerly needs budget `2^18` at depth 19 or `2^17` at depth 20 [D4] — which is where §5 comes in.

---

## 5. Streaming: the schedule's memory, measured

A depth-first evaluator regenerating nodes on demand holds about `L·budget` elements instead of the eager peak (§2, R3).

**Measured against the eager evaluator, schedule complete in all three** [D7]:

| cell | eager peak (elements) | streaming peak | ratio |
|---|---|---|---|
| n=42, L=9 | 16,384 | 1,502 | 10.9× |
| n=60, L=12 | 131,072 | 2,001 | 65.5× |
| n=96, L=16 | 2,097,152 | 1,904 | 1,101× |

**The ladder on pc, all schedule-complete** [D6], memory at 145 B/element. **The streaming peaks and the wall times are measured; the eager column is a computed baseline and not a run** — see the note under the table:

| n | budget | L | spare | streaming peak | eager peak | wall |
|---|---|---|---|---|---|---|
| 100 | 2^10 | 14 | 6 | 1.0 MiB | 145 MiB | 0.8 s |
| 130 | 2^11 | 16 | 7 | 2.2 MiB | 1.1 GiB | 5.5 s |
| 160 | 2^13 | 17 | 12 | 10.3 MiB | 9.1 GiB | 36.8 s |
| 190 | 2^14 | 18 | 8 | 22.2 MiB | 36.2 GiB | 150.2 s |
| **257** | **2^17** | **20** | **13** | **188.2 MiB** | **580.0 GiB** | **4,152.8 s** |

**On the eager column, because it must not be read as provisioning.** No eager run of these cells exists — at n=257 it would need 580 GiB on a 64 GB machine — so every eager figure above is arithmetic. It is also not uniform arithmetic: n=100 and n=257 reproduce the closed form of §2 exactly (`2^20` and `2^32` elements at 145 B/element), while n=130, 160 and 190 differ from that form by −2.9%, +0.4% and −0.2%. The script that wrote the file is on pc and has not been re-read, so the convention behind those three is unverified. Treat the column as an order-of-magnitude comparison. The streaming column, by contrast, is measurement: divided by 145 B it returns the recorded peak element counts, including 1,361,067 at n=257 [P1].

**The n=257 row is the CSIDH-512 class-group size, run on pc, one seed, one core** [P1]: `sum_t = 257`, schedule complete, measured peak 1,361,067 live elements against the eager evaluator's computed `2^32`, a **3,156× cut in element count** (one measured number over one closed-form number, not two runs), and a **measured peak RSS of 129.4 MiB** — i.e. 99.7 B/element, inside the 94–147 B/element range measured elsewhere in this project. **257 bits of schedule were cleared in about 130 MiB of real memory on a 64 GB desktop.**

So the earlier conclusion "n = 257 is blocked by 580 GiB of RAM" is **false for the schedule.** It holds for the eager evaluator only. Two corrections the run forces on the closed form, both worth carrying:

1. **The closed form over-predicts the streaming peak by 1.59×** (it charges `budget` elements at every level, while realised vectors run shorter at several of them). Conservative, i.e. the safe direction — but it is the one place the estimate could be checked against a real run, and it was off.
2. **This cell's cost is time, not memory.** Size future cells by work (`2^L · budget` as an envelope), not by peak — and by the ratio recipe below rather than by any rate.

**Three "single-core rates" are on the record and none of them should be used.** They are 5.72e7 "element-ops/s" (n=190, ladder run), 6.72e7 (n=190, resumable run) and 6.62e7 (n=257) [D6, D10, P1]. The two n=190 figures are the same cell timed twice, 17% apart, and **the cause of the gap is not established** (§9). The deeper problem is below: each was computed from a quantity nothing measured, so there is no unit in which they are a throughput. **Use the ratio recipe below instead; do not divide an op count by any of these three numbers.**

**Those rates are not a throughput, and "ops ÷ rate" is not a sizing recipe. Settled 29 December by reading and instrumenting the script.** `stream_collimate.py` carries **no operation counter at all**: a run records `n`, budget, `L`, `sum_t`, `solved`, peak elements, peak RSS and wall seconds, and nothing else [P3]. The three figures above were therefore hand-computed, each from `2 · 2^L · budget` — n=190 from 8.59e9 = `2 · 2^32`, n=257 from 2.75e11 = `2 · 2^37` — a quantity nothing in the package measures. Paired with `2^L · budget` as §5 stated it, they under-predict the one measured wall time. With the n=257 run's own rate the shortfall is exactly the dropped factor: `2^37 / 6.62e7` = **2,076 s against the measured 4,152.8 s, a factor of 2.000**. With the 5.7e7 figure it is 2,411 s, a factor of 1.72.

An instrumented copy of the script, with counting lines added and nothing else changed, gives the real number. **Element-touches run 0.54 to 0.57 times `2^L · budget`** at the three budget-`2^8` cells where they were counted — 73,377 at n=42, 593,040 at n=60, 9,005,133 at n=96 — where a touch is one element bucketed, probed, or emitted as a survivor. Collimation is linear in the **sum** of the two input lengths, not their product, so the notional pair count is 29 to 30 times `2^L · budget` and is not work this program does. That is three quantities within a factor of 60 of each other, and the document had been pairing two of them.

**So size a cell by ratio against the one cell with a measured time, not by dividing ops by a rate:**

> `wall ≈ 4,152.8 s × (2^L · budget) / (2^20 · 2^17)`

Across the ladder, ascending in `n`, the recipe predicts **0.63, 0.74, 0.88, 0.86 and 1.00** times the measured wall at n = 100, 130, 160, 190 and 257 — it predicts *less* time than the run took at every cell but the anchor, so it is optimistic, and the error is worst at the smallest cells. **Multiply by 1.6 before committing to a run** [D6, P1].

**And read it for what it is: a one-point calibration.** n=257 is the anchor, so its 1.00 is true by construction and is not evidence. The evidence is four rows, all *below* the anchor, whose residuals fall monotonically with scale — which reads as fixed per-cell overhead rather than noise. **Nothing here constrains the recipe above n = 257**, which is the only direction anyone sizes in, and the 1.6 came from the two smallest cells. This figure has been stated wrongly twice in this package's history (§9 items 10 and 11), which is itself a reason to treat it as provisional. `2^L · budget` is a usable *envelope* across a 250,000-fold range of work; it is not a count of anything. Two further op conventions are in the shipped files, neither matching this one or each other: the harness's own counter in the budget-lever cells runs 0.19× to 32× `2^L · budget` across 44 cells [D12], and D4's `hours_1core` columns assume a flat 5.5e5 ops/s. **No op-count figure in this package should be read without its convention**, the way §9 item 2 requires of every memory figure.

**Resumability costs nothing in memory** [D10]. At n=190, budget `2^14`, depth 18, each condition in its own process so the RSS figure is clean: peak RSS 33.8 MiB with the journal off and **33.8 MiB** with it on; wall 127.8 s → 130.8 s (**+2.3%**); 256 checkpoints, largest 1.1 MiB, 134 MiB written in total; **identical root hash both ways**. The journal is streamed out in chunks, so it costs one write buffer rather than a second copy of the state.

**Multistream** — independent runs at once, n=160, journal on [D11]: per-stream RSS flat at 33.8 MiB from 1 to 28 streams, 28 aggregating to 946 MiB; wall 31.8 s → 68.0 s at 28, which is hyperthread contention, so pc has about 13 effective cores rather than 28. All streams completed their schedules. Envelope at n=257: 28 × 129.4 MiB = 3.5 GiB of 64 GB, so memory would allow roughly 506 streams and **cores bind, not memory, by about 18×.**

**Caveat on the word "multistream": these are K independent whole runs.** Splitting a *single* run's subtrees across cores is not implemented, so one run remains sequential however many cores are free.

**And the limit that matters:** streaming moves the capacity frontier and **does not move recovery at all** (§6). Nothing in this section is a recovery cost. The 129 MiB figure in particular must never appear in a write-up as one.

---

## 6. Schedule reach is not key recovery, measured

This is the most important section in the package, and it is measurement rather than argument.

### 6.1 The schedule reads counts, not values

At the fat level the scheduling rule reads only the survivor **count**, through `t = floor(log2(m^r / budget))`. The consequence is testable: cutting the count by a factor `f` at one level costs about `r·log2(1/f)` bits of capacity **at that level**, and the run still solves iff the spare absorbs it.

Measured across 32 cells, 150–200 seeds each, at two budgets [D8]. The smallest spare at which each kept fraction still solves (rate ≥ 0.5):

| kept fraction `f` | budget 2^8 | budget 2^10 | `r·log2(1/f)` predicted extra bits |
|---|---|---|---|
| 1.00 | 2 | 2 | 0.0 |
| 0.75 | 2 | — | 0.8 |
| 0.50 | 4 | 4 | 2.0 |
| 0.25 | 6 | 6 | 4.0 |
| 0.10 | — | 10 | 6.6 |

The 0.50 and 0.25 rows land exactly on the arithmetic at both budgets; 0.75's 0.8 bits are absorbed within the spare already there, so it costs no extra level; 0.10 sits between the grid's 6 and 10, consistent with 6.6 but not resolved by it, since spare 8 was never run. **This corrects a blanket statement in the earlier drafts** — "halving the count fails" was true only at spare 2 (rate 0.000 at n=46), and at spare 4 the same intervention solves 0.995. The accurate statement is the quantitative one above.

And survivor *identity* does not enter: replacing every survivor at the fat level with fresh uniform values **at the same count** still completes the schedule at 0.99–1.00 [D9]. For the bookkeeping, survivors at that level are exchangeable.

### 6.2 For recovery they are not exchangeable, and the measurement is unambiguous

The value-faithful harness of [`01-harness.md`](01-harness.md) §5, at budget `2^8`, capacity 48, 200 seeds [D9]:

| condition | schedule solves | recovers the planted secret |
|---|---|---|
| baseline, n=46 (spare 2) | 0.96 | 0.515 |
| baseline, n=42 (spare 6) | 1.00 | 0.545 |
| fabricate the whole fat level | 0.99–1.00 | **0.00** |
| keep 50% real, refill the count with fakes | 1.00 | **0.00** |
| keep 25% real, refill | 1.00 | **0.00** |
| keep 10% real, refill | 1.00 | **0.00** |

**R9. Completing the schedule is not recovering the key.** A final survivor yields the secret only if its **entire lineage back to the leaves is real**, and each root survivor draws one element from each of the fat level's 64 nodes, so keeping fraction `f` gives a clean lineage with probability about `f^64` — which at `f = 0.5` is 5e-20. Keeping half is still zero.

The per-run figure of about 0.5 is **structure, not a defect**: one run pins the full secret only when the accumulated label is odd, measured at 0.505 over 400 sieve seeds on one fixed secret [D9], and pooling independent runs on the same secret gives 0.76 (2), 0.88 (3), 0.97 (5), 0.99 (7).

**Consequences, and they bound everything in §5.** Streaming, journaling and multistreaming buy *schedule reach* and reduce what a recovery costs by **not one byte**: regenerating a node destroys the phase that carries the secret. The memory a real recovery needs is the **eager** peak — at the n=257 cell, `2^32` elements, which is 580 GiB at 145 B/element. A second figure of about 400 GiB has been quoted in this project by applying the 99.7 B/element of the streaming run; **that is an extrapolation and not a measurement.** The 99.7 B came from a process holding 1,361,067 elements, three orders of magnitude below 4.29 billion, where allocator behaviour and the L-independent bucket term the model does not represent both differ. **Budget 580 GiB, and treat 400 GiB as the optimistic end of an untested range.** It is RAM and not disk, because the level is random-accessed during the merge.

### 6.3 The planted-key demonstrations, and exactly what they show

**48 bits.** n=48, budget `2^10`, L=9. A 48-bit key was planted; the attacker was handed hidden-shift samples `(label, label·s mod 2^48)` as leaves, ran the sieve, took a surviving `(X, phase)` with odd `X`, computed `s = phase·X^{-1}`, and verified it against the other survivors. The key came back exactly on the first run (`0x950ef5606617`) and decrypted the toy ciphertext `c = (m + s) mod 2^48` to `b'HELLO!'` [P3].

**64 bits.** n=64, budget `2^10`, depth 11, capacity 76 (12 bits spare). A full-width 64-bit key `0xa585a4709c2e7481`, parity not forced, recovered **exactly on the first run**; `c = m + key mod 2^64` decrypted `0xedcaf0bceb4eaab5` back to `b'HELLO 64'`. Over 60 seeds the schedule completed 1.000 and the key came back 0.517 of the time, matching the 0.505 measured at 48 bits, so two pooled runs suffice in practice [P2].

**What 64 bits is.** A natural word width, chosen because it is a familiar one. It is **not a deployed key size** — no modern asymmetric system uses 64-bit keys — and it is far below the ~257 bits of CSIDH-512's class group, which is the instance of interest. Read it as a scaling and validation check on the harness, not as a recovery of anything real.

**Four limits are load-bearing on both demos, and any report that omits them overclaims:**

1. **The group is abstract `Z/2^n`.** No group action, no isogenies, no quantum state. CSIDH's class group is not this object; it is only the same *size*.
2. **The samples are injected.** Producing `(label, label·s)` pairs against a real scheme *is* the quantum group-action oracle. It is not implemented here, and it is the whole attack in practice.
3. **The phase is linear.** Because `phase = label·s`, the key falls out of one surviving pair by a modular inverse. That step is trivial and is not evidence that the hard part was done.
4. **The cipher was chosen so the key decrypts.** `c = m + s` is a stand-in, not a deployed construction.

---

## 7. What this does and does not bear on

### 7.1 Which schemes carry the structure at all

The sieve attacks one structure: the abelian hidden-shift problem on a cyclic group, equivalently the dihedral hidden subgroup problem. Of the schemes that are deployed or standardised, that structure appears in **exactly one family** [N4].

- **Commutative (CRS-type) group actions — CSIDH and signatures on the same action.** The reduction is Childs–Jao–Soukharev: with a free and transitive action, `f_b(g) = g ⋆ z_b`, so `f_1(x) = f_0(x + s)` and the hidden shift is the secret. Peikert's CSIDH-512 figures are against `N ≈ 2^257.1`: about `2^16` oracle queries at `2^40` bits of QRACM, or `2^19.3` at `2^32` bits, at roughly `2^56`–`2^60` T-gates. Peikert states in the paper that it covers CRS-style commutative actions generally and has **no implications for SIDH or SIKE**.
- **ECDSA, ECDH, RSA — not reached, and the reason is "wrong tool", not "too weak".** These fall to Shor in polynomial time; a subexponential sieve is no improvement on a polynomial algorithm. Concrete ECDLP circuits bound an n-bit prime-field instance at `9n + 2⌈log₂ n⌉ + 10` qubits and `448·n³·log₂ n + 4090·n³` Toffoli gates — about 2,330 qubits and 1.3e11 Toffoli at n = 256. **"Applies to ECC keys" is a category error and the first thing a reviewer would reject.**
- **AES and symmetric ciphers — not reached.** The generic quantum attack is Grover. Hidden shift does bite particular *constructions* whose structure is a group action in disguise (Even–Mansour, FX, several MAC and AE modes) under superposition access to the keyed primitive, which is the closest genuine neighbour to this work — but it attacks the construction, not the cipher, and has no bearing on AES-GCM as deployed.
- **Lattices, including ML-KEM and ML-DSA — a near miss that does not fire.** Regev's quantum reduction from unique-SVP to the dihedral coset problem requires a solver running in time polynomial in `log N`. Kuperberg's algorithms, the collimation sieve included, are **subexponential**, so the reduction does not fire; the gap is not a constant factor but the difference between polynomial and subexponential. A 2026 preprint works through what an efficient DCP solver would give and reports no attack certificate at FIPS 203/204 parameters (one author's conditional survey, not settled).
- **SIDH/SIKE — never reached**, because they are not commutative group actions; they were broken classically from another direction entirely. Being "isogeny-based" was not the operative property, in either direction.

**One framing to refuse outright.** "Extends to nonlinear problems", or to any other problem family, has no content a cryptographer can check. What transfers between problems is **a reduction** — a mapping to abelian hidden shift together with an oracle evaluable in superposition — and a reduction has to be exhibited. Two problems producing cost curves of the same shape is not such a mapping, and `√n`-shaped curves in particular are generic to any budget-capped level-doubling tree, Wagner's generalised birthday tree included (§3.1 and §7.2). If the goal is to show wider reach, the work that would do it is a reduction, stated and checked — not more cells of the same sweep.

### 7.2 What is established about this construction, and what is not

**Established.** The exclusion in the repository's `RESULTS.md` — a member "of the brute-force and kangaroo family… and not of the sieve family" — is unfounded as stated. A fixed budget makes any algorithm of this shape exponential, the sieve included, so a constant slope at every `n` was a fact about the measurement regime. The `2^(n/4)` figure quoted in that record is the budget-18 row specifically.

**Not established: that the construction is in the sieve family.** A classical Wagner-style generalized birthday k-tree also achieves `2^O(√n)` in both time and memory and is structurally the same budget-capped combination tree. The finding that both collimation rules give the same `L_min` **strengthens** that objection rather than answering it: if the rule does not move the curve, the curve belongs to the tree. (One weaker form of the objection is wrong and should not be used: plain meet-in-the-middle does *not* give `2^O(√n)`, since a one-level merge needs a `2^(n/2)` table and yields about `2^(n−√n)`. Wagner, not MITM, is the right neighbour.)

**What would discriminate.** Five pieces of structure, absent or divergent: collimation on a high-bit interval with an explicit range size `S` fixed in advance; arity `r` as a real parameter; both regularization modes with the discard fraction; a query count against a real group order rather than `L_min` on `M = 2^n`; and the level-wide scheduling read. Peikert's relation `S0 ≈ S·L^((r−1)/r)` holds because his survivors occupy an interval, where here they occupy a congruence class. **Reproducing that relation, not the cost exponent, is the test of membership.**

**The gate, restated.** The repository makes reproducing Peikert's ~`2^15.7` CSIDH-512 figure the point at which "the model is the sieve". That figure is Figure 1 of eprint 2019/725, an **extrapolation from his cost model rather than a simulation**, and it reproduces from the paper's own stated relations with no simulator at all: all five rows recomputed here agree on QRACM exactly, on depth exactly, and on query count within 0.4 bits, inside the paper's own `2^0.3` tolerance [N5]. The gate as written points at the wrong object. The gate that would mean something is agreement with the rows actually simulated in that paper's Figures 2 and 3, at their published parameters, on the real group order — and per [`01-harness.md`](01-harness.md) §6.1, reaching it means replacing the scheduling rule and recalibrating everything downstream.

### 7.3 Parameter selection: the one conclusion this work does support

CSIDH's advertised selling point is **small keys**, and attack-cost work of this kind bears on whether the advertised parameters leave enough margin. Stated in bounds:

- **What these measurements soften is the memory side of the *schedule* cost.** At the CSIDH-512 class-group size, clearing the schedule was **measured at 129.4 MiB** under the streaming evaluator on a 64 GB desktop, against the eager evaluator's **computed** 580 GiB (§5). A memory figure that was being treated as a barrier is not one, for that quantity.
- **They do not soften recovery.** Recovery still needs the real survivors across the full width of the fat level — 0.00 without them, measured (§6.2). The eager peak is still the number to budget for a real attack, and nothing here reduces it.
- **The conclusion that CSIDH-512's margin is thinner than advertised and that parameters should be larger is already in the published literature, and belongs to Peikert, and to Bonnetain and Schrottenloher, who conclude the proposed parameters fall short of their expected quantum security** [N4]. Citing it to them is stronger than presenting it as a new result here, because they established it on the real object; this project's contribution to that argument is measurement about a model, which is the weaker evidence of the two.
- **What would actually move the parameter question** is a query count against a real group order, not `L_min` on `M = 2^n` (§7.2). That is the same gate.

---

## 8. Negative results, recorded so they are not retried

**Rate from the uncensored loss distribution.** Estimating the rate as `P(loss < spare)` gave a median error of 0.000, but all 160 errors shared a sign: conditional on failing *with* spare available, the realised loss is larger, so loss and outcome are not independent [D1].

**The repository's own `lam` loss term at the frontier.** Biased low in 36 of those 40 settings by up to 1.55 bits — the dangerous direction — and flipping to biased high by over 2 bits at the two frontier cells [D1, N2]. This locates the edge of the range its own header already declares it refuted outside.

**Depth-first evaluation as a cure for the memory wall at the threshold.** The memory saving is real and grows with depth, and evaluation order is immaterial — eager and depth-first give identical rates in every cell tested. But a depth-first walk cannot read a level-wide minimum, and **freezing the schedule destroys the rate at the threshold**: two frozen schedules bracket the truth across the whole unit interval at four threshold cells, the lower one failing with zero starvation by under-clearing [N6]. So the memory wall is not removable by evaluation order *at the threshold*, even though §5 shows it is removable comfortably inside the frontier. **That bracket is single-sourced and unreplicated** — four cells, one session, one implementation of each schedule — and one option was never tested: fixed interval sizes with per-node length adaptation and discard-and-retry, which is closer to the published rule and needs no fitted parameter [N8].

**Hash-join collimation for memory.** Replacing the `m1·m2` enumeration with a bucketed lookup is 2.8×, 6.7× and 14.1× faster at budgets 64, 128 and 256 and bit-identical over 400 of 400 randomised cases, so it buys speed. **It does not buy memory:** measured bytes per element across three cells are 94.3 / 147.4 / 128.2 for the direct rule against 102.4 / 128.4 / 98.4 for the join — within 1.6×, and slightly worse in two cells of three [N6].

**Two carry policies.** One computes a strictly better estimate of the schedule's remaining slack and **loses** in measurement; the other is byte-identical to the greedy policy, because its branch condition cannot fire. *A more accurate input to a decision rule does not imply a better decision.*

**Raising the budget past `2^√n`.** Op cost turns at `√n` and peak memory bottoms out at `2^(2√n)` elements, measured exactly, so a bigger budget stops paying there; the effective-capacity rule's first false positives appear below budget `2^6` [D12, N7].

---

## 9. Inconsistencies in the earlier record, resolved here

Listed because a reader who compares this package against the earlier drafts will find them, and should find them already accounted for.

1. **Two wall times for the same cell, and the gap is unexplained.** n=190, budget `2^14`, depth 18 is recorded at 150.2 s [D6] and at 127.8 s [D10] — 17% apart. They are different runs by different programs (the ladder's `stream_collimate.py`, the journal test's `stream_resumable.py`), but **nothing in the files establishes why one is faster.** In particular it is not peak tracking: the journal-off row records `peak_elems` 160,648, so that run tracked a peak too. An earlier draft of this document attributed the gap to peak tracking; the attribution was unsupported and is withdrawn. The implied single-core rates are 5.72e7 and 6.72e7 element-ops/s. §5 quotes both with their sources, and retires both as sizing figures. **Earlier drafts quoted 6.6–6.7e7 as "the" measured rate; that is the fast end of a 17% spread, not a single measurement.**
2. **Two memory figures for the frontier cell.** 36.2 GiB and 47.5 GiB are the same `2^28` elements at 145 and 190 B/element. Both conventions appear in this project's record, alongside the `BYTES_PER_ELEM = 40` with `SAFETY = 3.0` still in `analysis/feasible.py` — a three-fold spread the scaling note already documented as "both right, three times apart" [N6]. **Every memory figure in this package names its convention**, and the underlying element count is given where it matters.
3. **The fat-level "0.995".** Earlier drafts attached 0.995 to "keep 50% real and refill the count", for which the recorded solve rate is 1.000 [D9]; 0.995 is the rate for *halving the count* at spare 4 [D8]. §6.1 states both correctly, and replaces the blanket claim with the quantitative rule.
4. **Two dead cross-references.** The earlier drafts cited `data/recovery-vs-schedule-2026-12-23.csv` and `data/stream-vs-eager-2026-12-23.csv`, which existed only on pc. Both are now in `data/` [D7, D9].
5. **Two definitions of `L_min`.** Tables in §3.1 are at rate ≥ 0.5; the fixed-budget slope rows and some older rows are at "first non-zero rate". They coincided at every shared budget-64 point but must not be mixed. Each table here says which it used.
6. **Corrections to this package's own first version, 29 December 2026.** A read-only review of the 23 December package found five things that could mislead someone acting on them, and all five are now fixed in place rather than silently: the wall-time attribution withdrawn (item 1 above); the streaming ladder's eager column marked as computed and not a run, with the three rows that do not reproduce the closed form named (§5); the cell/setting counting convention stated and applied (§4); the ~400 GiB recovery figure relabelled an extrapolation (§6.2); and the capacity check's scope narrowed to what it actually covers (`03-mathematics.md` §1). None of them touched the schedule-reach/key-recovery boundary, the applicability finding or the release route.
7. **`n = 257` is not blocked by RAM — for the schedule.** The "580 GiB of RAM is the barrier" conclusion in the earlier memory notes was computed for the eager evaluator and is superseded for schedule reach by the measured 129.4 MiB (§5). It is **not** superseded for recovery (§6.2).
8. **Corrections from an independent verification of the corrected package, 29 December 2026.** A second reader, working from the data files rather than from this text, found three further problems in material the five fixes of item 6 had not touched; all three are corrected above. **(a) The margin-bin row of §4 did not say how the loss was scored, and does not reproduce from the sweep file under the obvious reading.** Re-derived here both ways. The "0.000 below −2" holds under leave-one-budget-out refitting, which is what the sweep note's own heading states and which this recomputation reproduces cell for cell; the trial count in that bin is **7,860, not 7,740** (131 cells at 60 seeds), and the 7,740 figure in the note [N2] and in the superseded drafts is a transcription error. Under R7's published constants the same bin carries **11 solves in 8,280 trials**, all from two budget `2^6` cells. §4 and `03-mathematics.md` §6 now give both scorings; the published-constants figures are the ones a reader applying the relation will reproduce. **(b) Five cross-references from `01-harness.md` into this document pointed one section low**, so a reader sent to the schedule-reach/key-recovery measurement arrived at the streaming memory figures instead. All five are corrected and every cross-reference in the four documents was re-checked against the headings it names. **(c) The package said the repository was untouched and these corrections unlanded.** Both were false from the moment it was committed. Read on the author's machine on 29 December: head `e1ee60f`, the package itself landed at `1c15f0b` as CHANGELOG entries 56–57, all eight record corrections landed as entry 56, and the repository's committed copies of these four documents are the **uncorrected first version**. `README.md` under "Status of the repository" and `01-harness.md` §8 and §9 now say so, including the two places entry 56 did not reach.
9. **The cited notes were not corrected when the documents were, 29 December 2026.** A third reading, of the sources rather than of the text, found this package's standards holding in the four documents and not in the evidence notes they footnote — which is the gap a reader following a source key meets first. Three things, each now carried by a dated scope header on the note itself, bodies unchanged per the retract-in-place practice of `01-harness.md` §7.4. The withdrawn n = 512 cost figures still stand in `n512-cheapest-setting`, `solve-frontier-sweep` and `subsample-fat-level`, so the README's promise is now scoped to these four documents and names where the old figures are. `collimation-sieve-scaling-evidence-2026-12-22.md` and `scheduling-rule-comparison-2026-12-23.md` use "law" of this project's own results, which `01-harness.md` §1.4 had claimed the record was clear of. And the sweep note [N2] still carries the 7,740 transcription, the refit-only bins and the "about 98%" reading that §4 names as a misreading. **Those headers are in the project-folder copies; the repository's `notes/` still holds the uncorrected ones.** From the same reading, and fixed in §4 above: two of the three frontier rows sit at exact capacity, where the fit-free bound already forbids a solve, and neither failed run resolves to a file in this package.
10. **A second adversarial pass, 29 December 2026: four more fixed, one open.** Fixed. A fourth footnoted note, `notes/budget-lever-measured-2026-12-23.md`, had no scope header and still read "n = 257 remains the live target, blocked by ~580 GiB of RAM ... not by time and not by the algorithm" — which the n=257 streaming run falsified for the schedule, though it stands for recovery; it has a header now, and six of the nine notes carry one. The standing boundary at the head of this document promised that no cost figure past n = 257 appears "anywhere in this package" while item 9 just above concedes the opposite, so it is now scoped to the four documents. Four statements about where the reproduction scripts live disagreed with each other; all four now say committed at `writeups/release/repro/`. And four counts were wrong: "37 of 37" is **40 of 40** inside the planning rule's stated range (the file holds 44 cells, 41 at `2^6` or above); the loss's standard deviation is **0.00 to 0.87** over the slope cells [D3] and 0.00 over the held-out cells [D2], not "0.00 to 0.96 [D1, D2]", which neither file supports; **three** of [D7]'s six rows are model rows, not its last alone; and item 8 said "two further problems" above three lettered parts. **And the fifth, which was the serious one: the sizing recipe under-predicted wall time by exactly two, and is now replaced rather than patched.** Reading the script settled it — it has no operation counter, so the three "element-ops/s" figures were hand-computed from `2 · 2^L · budget`, a quantity nothing measures, while an instrumented copy counts element-touches at 0.55× `2^L · budget`. Neither of the two numbers was a unit the other could be divided by. §5 now gives a ratio recipe anchored on the one measured wall time, with the observed 1.0–1.6× spread and an instruction to multiply by 1.6, and names the two further op conventions in the shipped files. A sizing recipe that runs optimistic is how someone commits to a run they cannot finish, which is why this was worth a machine read rather than a guess.
11. **A fourth independent check, 29 December 2026: five more, and one of them was this document's own correction.** The check recomputed the ladder, the element-touch counts, the op minima, the cell counts and the recovery table from the shipped files and found them exact — then found the sizing fix of item 10 written down wrongly. The lesson is worth keeping separately from the fix: **a correction had been appended underneath the thing it corrected**, which is not a correction, because a reader skimming for a number takes the bold one. (a) §5, `03-mathematics.md` §8 and item 1 above still carried "use 5.7e7 when sizing" as a live instruction with the retraction in the paragraph below; the instruction is replaced now, not annotated. (b) **The replacement recipe stated its own direction backwards.** The five figures were measured ÷ predicted, listed from the anchor downwards, so the text read "1.58 times the measured time" — the pessimistic side — next to an instruction to multiply by 1.6. It now reads 0.63, 0.74, 0.88, 0.86, 1.00 ascending in `n`, predicted ÷ measured, optimistic at every cell but the anchor. The "factor of exactly two" was also paired with the wrong rate: it holds against the n=257 run's own 6.62e7 (2,076 s), not against 5.7e7 (2,411 s, a factor of 1.72). (c) **[D4] carries 24 n=512 rows with the withdrawn cost figures** — to 4.53 PiB and 1,504 single-core days at its cheapest — and had nothing in front of it, where §10 had flagged the identical case in [D7]. It is flagged now, and all 13 shipped CSVs were swept exhaustively: only those two hold rows past n = 257. (d) The recipe is now stated as the one-point calibration it is, with the anchor's 1.00 marked as true by construction. (e) Four small ones: the README's list of these corrections stopped at item 9; the verification commands now carry §9's caveat that they were not re-run at the current head; `03-mathematics.md` had no standing boundary at its head and quoted 129.4 MiB with no recovery caveat in sight; and §9 of that document cited `L_min/n` beside a table row showing `L_min/√n`. A fifth, logged here because the completeness check below caught it rather than a reviewer: the README's opening line still called the package "two documents and one data set" when it has been four since 23 December.

**Completeness of this log, checked 29 December 2026.** The four documents were compared block by block against their committed copies at `1c15f0b` — every heading and every bolded lead-in, extracted from both sides — and **every structural difference resolves to one of items 6 and 8 to 11 above**: in `01-harness.md` the retired "nothing in this package is committed" and the two new blocks on entry 56; in `02-results.md` the counting convention, the eager-column note, the three-row caution, the one-point calibration and the correction items themselves; in `03-mathematics.md` the counting convention, the scoped capacity verification and the replaced sizing block; in the README the two blocks on repository status. **The check is structural**, so it catches blocks added, removed or reworded and not every sentence edited inside one; the sentence-level edits were cross-checked against this list by hand, which is how the README's opening count surfaced.

---

## 10. Sources

**In this package** (`../../data/`, `../../notes/`, paths relative to `writeups/release/`):

| key | file | what it holds |
|---|---|---|
| D1 | `data/solve-frontier-sweep-cells-2026-12-23.csv` | the 280-cell, 16,800-trial sweep: per-cell rate, mean `sum_t`, mean loss |
| D2 | `data/solve-frontier-highbudget-cells-2026-12-23.csv` | 3 held-out settings at budgets `2^17`/`2^18` × 7 spares = 21 cells, 40 seeds each — 840 trials |
| D3 | `data/solve-frontier-slope-cells-2026-12-23.csv` | 10 settings at odd budget exponents × 7 spares = 70 cells, 24 seeds each, predictions recorded before the runs — 1,680 trials |
| D4 | `data/budget-depth-frontier-2026-12-23.csv` | capacity, predicted loss, margin, peak elements and op count per `(n, budget, depth)`. **24 of its 74 rows are n=512 and carry the withdrawn cost figures** — `peak_GiB_at_145B` to 1.04e19 and `hours_1core` to 9.8e16, its cheapest n=512 row being 4,751,360 GiB (4.53 PiB) and 36,100 hours (1,504 single-core days). **No n=512 row of this file is quoted anywhere in these documents.** Its two `hours_1core` columns also assume throughputs of 5.5e5 and 1.17e5 ops/s, a third and fourth op convention; see §5 |
| D5 | `data/frontier-run-levels-2026-12-23.log` | per-level log of the n=198 frontier run, with the ramp/clamp reading note |
| D6 | `data/stream-schedule-ladder-2026-12-23.csv` | the streaming ladder n=100…257: peaks and wall times |
| D7 | `data/stream-vs-eager-2026-12-23.csv` | eager and streaming peaks. **Three of its six rows are model rows and not runs** — n=198, n=257 and n=512, each marked `model` in the `solves` column. §4 quotes the n=198 row's eager peak (`2^28` elements) as a computed figure; the n=512 row is the withdrawn extrapolation and is quoted nowhere; and §5's n=257 figures come from the measured run [P1], whose peak was 1,361,067 elements against this row's modelled 2,162,688 |
| D8 | `data/subsample-fat-level-2026-12-23.csv` | 32 cells of fat-level count reduction, 150–200 seeds each |
| D9 | `data/recovery-vs-schedule-2026-12-23.csv` | the recovery harness: solve and recover rates per condition |
| D10 | `data/journal-cost-2026-12-23.csv` | journal on/off at n=190: RSS, wall, checkpoints, root hash |
| D11 | `data/multistream-envelope-2026-12-23.csv` | 1→28 concurrent streams at n=160 |
| D12 | `data/budget-lever-{trials,cells,capped}-2026-12-23.csv`, `…-sweep-2026-12-23.png` | the 1,116-trial budget-lever test |
| N1 | `notes/collimation-sieve-scaling-evidence-2026-12-22.md` | the `2^⌈√n⌉` ladder, fixed-budget slopes, mask-vs-interval |
| N2 | `notes/solve-frontier-sweep-2026-12-23.md`, `notes/loss-relation-refit-2026-12-23.md` | the loss relation, its refit and its out-of-sample scoring |
| N3 | `notes/loss-relation-refit-2026-12-23.md` | why margin bins are not a per-cell solve rate |
| N4 | `writeups/superseded/applicability-to-other-key-types-2026-12-23.md` | the full applicability survey with every DOI checked |
| N5 | `notes/peikert-figure1-check-2026-12-22.md` | the five-row recomputation of Peikert's Figure 1 |
| N6 | `notes/collimation-sieve-scaling-evidence-2026-12-22.md` §4.5–4.7 | hash-join collimation, the depth-first negative, and the three-fold spread in the record's own memory figures |
| N8 | `notes/scheduling-rule-comparison-2026-12-23.md` | Peikert's per-node retry rule measured beside `level_t` |
| N7 | `notes/budget-lever-measured-2026-12-23.md`, `notes/n512-cheapest-setting-2026-12-23.md` | where the budget lever stops paying |

**On pc, not in this package** (`~/claude-science/`):

| key | file | note |
|---|---|---|
| P1 | `results/out/n257_stream_result.json` | the n=257 streaming run |
| P2 | `results/out/demo64_result.json` | the 64-bit planted-key demo |
| P3 | `results/out/recovery_harness.py`, `stream_collimate.py`, `stream_resumable.py`, `decrypt_demo_README.py` | the harnesses behind §5 and §6; **the 48-bit demo has no saved result file — it is recorded in this document and in that code only** |
| P4 | `~/proof/n136_L18_b1024.{log,csv,params,workers}` | the n=136 confirmation, **recorded only in run logs** |

**In the repository** (tree `737599a`):

| key | source |
|---|---|
| R1 | `RESULTS.md`, `FINDINGS.md`, `CHANGELOG.md` — R1–R6 and their original seed counts and ranges |

**Every shipped data file was swept for withdrawn figures on 29 December, exhaustively this time.** Of the 13 CSVs in `data/`, exactly two carry rows past n = 257: [D4] with 24 n=512 rows and [D7] with one. Both are flagged in their rows above, and no figure from either is quoted in these documents. The other eleven stop at n = 257 or below.

**Reproduction caveat.** §4 reproduces from the repository's `analysis/` tree. §5 and §6 need the four scripts of [P3], which are **not in this package** but are committed in the repository at `writeups/release/repro/` (read there 29 December 2026). Anyone archiving this package should decide whether those four files go in with it; without them, the streaming and recovery results are reported but not reproducible.
