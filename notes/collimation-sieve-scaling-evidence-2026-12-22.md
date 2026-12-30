> **Scope note added 29 December 2026.** Working evidence note, body unchanged, kept as the
> record behind the release package's footnotes (source keys N1 and N6). Two cautions.
> **It uses the word "law" of this project's own results four times** — "loss law",
> "quantile law", "capacity law", "cost law". CHANGELOG entry 56 took forty-seven such uses
> out of the repository's prose and the release documents use none; this note was written
> before that pass and was never put through it. Read those as *relation* where constants are
> fitted and *closed form* where none are. **The positioning statement quoted in its later
> sections is superseded** by `writeups/release/01-harness.md` §1.1.

# Does the simulator scale sub-exponentially? Evidence note

Mason Bramer / collimation-sieve. Measurements taken 2026-12-22 against tree
`737599a`, tag `v0.7.3` (CHANGELOG 55), on a work-folder copy. **Nothing was
written into the repository.**

Pre-registration frozen before any measurement:
`work/prereg/PREREG-depthfirst-2026-12-22.md`. It predicted the negative result.
The negative result is not what came out, and this note reports against it.

---

## 1. Verdict in one paragraph

The cost exponent of this simulator is not a constant. It is `1/log2(budget)`,
measured and converging to the capacity floor that Result 4 already proved. Every
measurement in the repository was taken at a **fixed** budget, and a fixed budget
forces a straight line in log space whatever its slope — so the scale curve could
not have come out any other way. Along a budget grown as `2^⌈√n⌉` the same code,
the same carry policy and the same collimation rule give `L_min − √n = 4`,
constant over six consecutive points, i.e. `2^O(√n)` queries. That removes the
grounds for RESULTS.md's claim that the construction is "not of the sieve
family". It does **not** put it inside that family: the `2^O(√n)` time-memory
curve is shared with Wagner-type classical k-tree algorithms, of which this
simulator is plausibly an instance, and the collimation rule itself does not move
the curve. The honest position is that the exclusion was unfounded and
membership is unestablished.

---

## 2. What was asked

Mason, 2026-12-22: "it needs to be proven effective or not using available
resources or even outsourcing", with the goal being to prove that, and a
professional write-up if the evidence shows potential.

"Effective" splits across two objects, and the ambiguity is why earlier work read
as inconclusive:

- **Q1. Is the measurement method effective?** Already answered yes by the
  repository's own record (four exact results with zero fitted parameters). Not
  re-tested here.
- **Q2. Is the object the collimation sieve** — do those statements say anything
  about the real algorithm? This is what the note addresses.

The decisive quantity, from RESULTS.md's own framing, is the local slope of
`log2(queries)` against `n` and whether it decays.

---

## 3. Method

`L_min(n, budget)` is measured as the smallest depth `L` whose solve rate reaches
0.5, over 24 or 40 seeds a cell, mask rule, arity 2, greedy carry, using
`sieve_modes.trial` unchanged. Queries are `2^L_min` (the leaf count).

One definitional caveat, stated because it matters. FINDINGS 19 takes `L_min` as
the smallest `L` with a non-zero rate; this note takes rate ≥ 0.5. The two
coincide wherever the transition is sharp, and they coincide at every shared
point of the budget-64 row (§4.1), but they are not the same definition and the
budget-16 row below should not be compared directly with FINDINGS 19's budget-18
row.

---

## 4. Results

### 4.1 The harness reproduces FINDINGS 19 exactly

Independent re-measurement at budget 64, against section 19's recorded row:

| n | FINDINGS 19 | this note |
|---|---|---|
| 16 | 6 | 6 |
| 24 | 7 | 7 |
| 32 | 9 | 9 |
| 40 | 10 | 10 |

Four of four. Section 19's budget-64 row stands as recorded.

### 4.2 The cost exponent is `1/log2(budget)`

Slope of `L_min` against `n`, fitted over n = 16…40 (n = 16…32 at budget 16),
40 seeds a cell:

| budget | measured slope | `1/log2(budget)` | ratio |
|---|---|---|---|
| 16 | 0.3750 | 0.2500 | 1.500 |
| 32 | 0.2500 | 0.2000 | 1.250 |
| 64 | 0.1786 | 0.1667 | 1.071 |
| 128 | 0.1429 | 0.1429 | 1.000 |

Two readings. The measured slope converges to the capacity floor as the budget
grows, so **the loss overhead vanishes in the large-budget limit** — the
overhead ratio falls 1.50 → 1.00 across the four budgets. And the exponent is a
function of the budget, not a constant of the construction.

FINDINGS 19 records the same fact without drawing this consequence: "Raising the
budget changes the slope — `n/4+3` at budget 18, `3n/16+3` at 64 — and not the
shape. Both are straight lines." By Result 4 the shape at any fixed budget is a
straight line of slope about `1/log2(budget)`, so that comparison could not have
produced a bend, and its conclusion is not evidence about the construction.
`2^(n/4)` is the **budget-18** row.

### 4.3 Growing the budget as `2^⌈√n⌉`

Budget `2^⌈√n⌉`, 24 seeds a cell, hash-join collimation (§4.5):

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

`L_min − √n` is constant at 4 across the last six points while `L_min / n` falls
by a factor of 3.5. Over this range, `queries = 2^(√n + 4) = 16·2^√n`.

**What is algebra and what is measurement.** Result 4's capacity floor is
`n/log2(budget)`; setting `budget = 2^√n` makes that floor `√n` by arithmetic
alone, and no measurement was needed for that half. The empirical half is that
the loss overhead stays bounded instead of consuming the gain: the ratio
`L_min/√n` runs 1.750, 1.600, 1.667, 1.571, 1.500, 1.444, 1.400, 1.364 —
declining, not growing. The loss law of Result 5 could have swamped the budget
gain at depth, and it does not.

**What the statistics do not do.** Over n = 16…121 a `√n` curve and a straight
line are not separated by goodness of fit; both fit well. The constant offset and
the capacity algebra carry the claim, not the regression. A point at n = 144 was
started and abandoned for time.

### 4.4 Both collimation rules give the same curve

Same cells, mask against interval, 24 seeds:

| n | budget | L_min (mask) | L_min (interval) |
|---|---|---|---|
| 16 | 16 | 7 | 7 |
| 25 | 32 | 8 | 8 |
| 36 | 64 | 10 | 10 |
| 49 | 128 | 11 | 11 |

Identical at every point measured. The `√n` shape is therefore a property of the
budget-capped combination **tree**, not of collimation. This sits with FINDINGS
17, where the two rules diverge mechanistically yet frequently agree on outcome.
It also spends the cheapest-first-step strategy in `notes/peikert-2019-725.md`:
switching mask to interval and scaling `L` buys nothing here. The n = 64 interval
point was abandoned for time.

### 4.5 Enabling result: collimation in linear time

`collimate` enumerates all `m1·m2` pairs to find those whose low `t` bits sum to
`k`. But a pair survives exactly when

    b & mask == (k - (a & mask)) & mask

so bucketing one side once turns the search into a lookup:
`O(m1 + m2 + survivors)` where the present code is `O(m1·m2)`. At steady state
`m1 = m2 = budget`, so this is **linear in the budget where the repository is
quadratic**.

| budget | one trial, double loop | hash join | speedup |
|---|---|---|---|
| 64 | 0.06 s | 0.02 s | 2.8× |
| 128 | 0.13 s | 0.02 s | 6.7× |
| 256 | 0.93 s | 0.07 s | 14.1× |

The factor grows with budget, which is what linear against quadratic does.

Equivalence is exact rather than statistical: the same single
`rng.randrange(product)` draws `k` before any bucketing; `v2` is bucketed by
ascending index, so each bucket lists its `i2` in the order the inner loop would
have visited them; the outer loop is untouched. **400 of 400** randomised cases
match `collimate_fast` element for element, with identical returned modulus, so
the golden trace is unaffected. Code: `src/joincollimate.py`,
`test_join_identity`.

This is what made n = 100 and n = 121 reachable, and it removes one of the two
barriers to the restated Figures 2–3 gate, whose `log L = 26` rows need
budget `2^26`.

### 4.6 Negative result: depth-first evaluation

FINDINGS 23 named depth-first evaluation as the untested fix for the memory wall.
It is now tested. `level_t` reads `min(len(v) for v in pool)` across a whole
level, so exactly three schedules are possible and two are blocked: per-node `t`
makes moduli diverge so same-level vectors become incombinable; level-wide `t` is
the eager evaluator; frozen `t` is the only option admitting a depth-first walk.

**Evaluation order is immaterial.** Under the same frozen schedule, eager and
depth-first give identical solve rates in every cell tested, deep and threshold
alike. The eager-frozen control was run precisely to separate order from
schedule, and it separates cleanly.

**The memory saving is real.** Peak live elements, eager → depth-first:
2,048 → 384 (5.3×) at depth 8; 8,192 → 512 (16×) at depth 10; 16,376 → 576 (28×)
at depth 11. Roughly 2× per level, i.e. `O(L)` against `O(2^L)`. Eager peaks
match FINDINGS 23's closed form (16,384 predicted, 16,376 measured).

**But freezing the schedule destroys the rate at the threshold.** Four threshold
cells, three budgets:

| cell | true rate (adaptive) | frozen "ideal" | frozen "loss" |
|---|---|---|---|
| n=48 b=128 L=10 | 0.575 | 1.000 | 0.000 |
| n=40 b=64 L=10 | 0.875 | 1.000 | 0.000 |
| n=24 b=64 L=7 | 0.925 | 1.000 | 0.000 |
| n=24 b=32 L=8 | 0.975 | 1.000 | 0.000 |

The two frozen schedules bracket the truth at the whole unit interval, so a
frozen schedule carries no information about the rate near `L_min`. The "loss"
schedule fails with **zero** starvation, by under-clearing (n=40 b=64 L=10 clears
37 of 40 bits). The level-wide realised minimum is load-bearing mechanism, not an
implementation detail. Depth-first is sound in the easy regime and unusable where
the repository's science lives.

**Correction: the three-option argument above is incomplete, and the
frozen-schedule framing does not go through as stated.** Peikert fixes the
interval sizes in advance, by the schedule of his Section 3.3.2, and adapts only
the length requested of each recursive call, discarding short returns — about 2%
of them at threshold 0.25. That is neither a frozen schedule in my sense nor
`level_t`'s level-wide read. My depth-first walk had to accept whatever its
children returned and died when they came back short; frozen schedule **plus
per-node retry** is a distinct option it never tested, it needs no fitted
parameter, and it is streamable. (From the paper and his README; the Haskell
sources were not read.)

**The version that survives, and it is sharper than what I first claimed.** The
solve rate near `L_min` depends on a level-wide realised minimum that the
published algorithm does not contain — and `L_min` is *defined* by that rate. So
replacing `level_t` is not an addition to the model. It is a replacement of the
model's core scheduling rule.

**That is the real price of the gate, and it should be paid knowingly.** Removing
`level_t` voids the calibration behind `lambda`, `DUTY`, the quantile law,
estimator D, and the n=136 confirmation, because every one of them is calibrated
against rates that rule produces. The gate is therefore not reachable by adding
the missing structure to the present model; it requires rebuilding the scheduling
rule and recalibrating everything downstream of it. This is a decision for Mason,
not an implementation detail.

Two further qualifications. The obstruction measured here is about **`level_t`
specifically**, not about simulating c-sieves in general, and should not be quoted
as a general constraint. And the frozen-rate bracket in the table above is
**single-sourced and unreplicated** — four cells, one session, one implementation
of each schedule — so it should carry that caveat until someone reproduces it.

Also untested, and second-choice behind per-node retry: a two-pass hybrid
estimating realised `m` from a subsample of branches. Interpolating between the
two schedules would hit the measured rate but would introduce a fitted parameter.

### 4.7 The memory figures in the record: both right, three times apart

A reading of FINDINGS 23's closed form at 40 B/element makes the two smallest
gate rows look cheap — budget `2^18` is 0.31 GiB at depth 10 and 5.00 GiB at
depth 14, budget `2^20` is 1.25 GiB at depth 10 — which appears to contradict the
240 GiB in the record. Recomputing both settles it:

- Those three figures are **correct** at 40 B/element. I reproduce them exactly.
- The 240 GiB is **also correct**, under `analysis/feasible.py`'s own convention.
  That script takes depth as `ceil(n / (log2(budget) − 0.15)) + 3`, which for
  n = 257 at budget `2^18` gives L = 18, and multiplies 40 B by
  `SAFETY = 3.0`. Closed form at L = 18 is 80.00 GiB; times three is 240 GiB.

So the gap is not an error in either arithmetic. It is a factor of three that the
script carries deliberately and documents: 40 B counts pool elements only, and
CHANGELOG 48 / `analysis/memcal.py` measured **64–112 B per pool element** plus
an L-independent bucket-dict term the script does not model at all. At the
measured 64–112 B the two smallest gate rows are borderline rather than cheap,
and the answer turns on that constant, not on the closed form.

I expected the hash join to move that factor, since the un-modelled bucket-dict
term comes from `collimate` enumerating all `m1·m2` products into buckets, which
the join does not do. **Measured, it does not.** `analysis/memcal.py`'s own
instrument — child process, baseline subtracted, so the figures are comparable to
`results/memcal.csv` — run over three cells:

| cell | peak elements | mask | mask_fast | join |
|---|---|---|---|---|
| n=40 b=64 L=13 | 65,536 | 94.3 | 97.4 | 102.4 |
| n=49 b=128 L=11 | 32,768 | 147.4 | 119.0 | 128.4 |
| n=64 b=256 L=12 | 131,072 | 128.2 | 96.4 | 98.4 |

Bytes per element, all three modes within a factor of 1.6 of each other, and the
join slightly **worse** than `mask` in two cells of three. So the join buys speed
and not memory, `SAFETY = 3.0` is well calibrated against measurement, and the
two smallest gate rows stay borderline. This was a cheap test of a plausible idea
and the idea was wrong; recording it so nobody re-runs it.

**The gate rows restated at the measured constant.** Every figure quoted at 40 B
must be multiplied by about three. Peak GiB at 120 B/element:

| budget | L=8 | L=10 | L=12 | L=14 | L=16 | L=18 |
|---|---|---|---|---|---|---|
| 2^18 | 0.23 | 0.94 | 3.75 | **15.00** | 60.00 | 240.00 |
| 2^20 | 0.94 | 3.75 | 15.00 | 60.00 | 240.00 | 960.00 |
| 2^26 | 60.00 | **240.00** | 960.00 | 3840.00 | 15360.00 | 61440.00 |

Two consequences for the realistic targets. The `log L = 18` row at its likely
depth is about **15 GiB**, which fits four concurrent workers in 62 GB, not
fifteen — so throughput for that row has to come from the per-trial speedup
rather than from parallelism, which makes §4.5 the thing that makes the row
runnable rather than a convenience. And `log L = 26` is about **240 GiB** and
stays out of reach, which is why `log L = 18` and `20` are the targets.

One bookkeeping caution. That 240 GiB is **not** the 240 GiB in the record, even
though the numbers agree. The recorded figure is `feasible.py`'s own cell —
n = 257 at budget `2^18`, depth 18, 80.00 GiB at 40 B times `SAFETY = 3.0` — which
I verified directly above. The new one is budget `2^26` at depth 10. Two
different cells landing on the same number is a coincidence, not a corroboration,
and neither figure's 40 B value was an error.

For the record, the memory-optimal budget is itself at `2^√n`: peak is about
`2^(L + log2 budget − 5)` elements and L is about `n/log2 budget`, so the
exponent `n/log2 budget + log2 budget − 5` is minimised at `log2 budget ≈ √n`.
The same `√n` appears here as in §4.3, for the same capacity reason.

---

## 5. What this establishes, and the objection to it

**Establishes.** The exclusion in RESULTS.md was unfounded as stated. A fixed
budget makes any algorithm of this shape exponential, the sieve included, so
"slope 0.25 at every n" was a fact about the measurement regime.

**Does not establish.** That the construction is in the sieve family. The
objection is decisive and should be stated plainly: a classical Wagner-style
generalized birthday k-tree also achieves `2^O(√n)` in both time and memory, and
is structurally the same budget-capped binary combination tree. §4.4 strengthens
the objection rather than answering it — if both collimation rules give the same
curve, the curve belongs to the tree.

(One correction to a weaker form of the objection: plain meet-in-the-middle with
a `2^√n` table does **not** give `2^O(√n)`. A one-level merge needs a `2^(n/2)`
table and gives about `2^(n−√n)`. The multi-level tree is what reaches `2^O(√n)`,
and that is why Wagner, not MITM, is the right neighbour.)

**What would discriminate.** The structure still absent or divergent:

1. collimation on a high-bit interval with an **explicit range size `S`**, fixed
   in advance by `S_{i+1} = min{S_i·L^((r−1)/r), N}`;
2. **arity `r`** as a real parameter;
3. both **regularization** modes, with the discard fraction;
4. a **query count against a real group order**, not `L_min` on `M = 2^n`;
5. **`level_t`'s level-wide realised minimum**, which is a divergence in its own
   right: the published algorithm adapts per node and discards short returns,
   and reads nothing across a level (§4.6).

Peikert's `S0 ≈ S·L^((r−1)/r)` holds because his survivors occupy an interval;
here they occupy a congruence class. Reproducing that relation, not the cost
exponent, is the test of membership.

Scale note for whoever attempts it: his README warns that vector length is
effectively capped at `2^30`, so even his own `log L ≥ 26` rows are unreliable
unless the discard threshold is raised to 0.4. `log L = 18` and `20` are the
realistic targets.

**Fair positioning**, which this note endorses:

> A classical budget-capped combination tree for collimation-style search over
> `Z_{2^n}`, with an exact capacity law `L ≈ n/log2(budget)`. Along a budget
> grown as `2^√n` it traces a `2^O(√n)` time-memory curve, a curve it shares with
> Wagner-type k-tree algorithms and which carries no evidence of sieve structure;
> the collimation rule itself does not move the curve. Includes a measurement
> harness and a defect log.

---

## 6. Corrections the record now needs

Draft wording only. These are Mason's to land; no file was edited.

1. **RESULTS.md:8**, "It scales `2^(n/4)`" → it scales `2^(n/log2(budget))`;
   `2^(n/4)` is the budget-18 row, not a property of the construction.
2. **RESULTS.md:13**, "every curve here is a line of slope 0.25" → every curve
   here is a line because every curve here was measured at a fixed budget; the
   slope is `1/log2(budget)`.
3. **RESULTS.md:13**, "a member of the brute-force and kangaroo family, and not
   of the sieve family" → overstated. Replace with the positioning paragraph in
   §5: the cost law is shared with classical k-tree algorithms and is not
   evidence either way about sieve structure.
4. **README.md:4 and README.md:93**, the same `2^(n/4)` claim.
5. **FINDINGS 19's conclusion**, "Raising the budget changes the slope and not
   the shape" → the comparison cannot produce a bend, because Result 4 fixes the
   shape at any fixed budget. Its measurements stand (§4.1); the inference does
   not.

6. **RESULTS.md:136–140**, the naming gate. Replace with the agreed block below.
   Note what it does **not** say: it carries no requirement for "an evaluator
   that does not materialise every leaf and level at once", because §4.6 shows
   that obstruction is a property of `level_t`, which is itself one of the
   divergences the gate asks to remove.

> The gate that changes this is specific, and it is not the headline CSIDH-512
> number. Figure 1 of eprint 2019/725 -- around 2^15.7 queries at 2^40 QRACM at
> depth 8 -- is an extrapolation from Peikert's cost model, not a simulation. Its
> arithmetic follows from the paper's own stated relations and reproduces with no
> simulator at all, so reproducing it establishes nothing about this model.
>
> The gate is agreement with the rows Peikert actually simulated, Figures 2 and 3,
> at their published parameters: measured query counts within the 2^0.3 tolerance
> he states, with the regularity and discard fractions also reproduced, at the
> rows listed under Validation targets in `notes/peikert-2019-725.md`. Reaching
> them requires what this model does not have: collimation on a high-bit interval
> with an explicit range size S, the arity parameter r, both regularization modes,
> the discard fraction, and a query count taken against a real group order rather
> than L_min. The interval rule on its own is not enough, since it leaves L_min
> unchanged. The schedule is not ours either: Peikert fixes the interval sizes in
> advance, by the schedule of Section 3.3.2, adapting only the length requested of
> each recursive call and discarding short returns, where `level_t` here reads a
> realised minimum across a whole level. At that point the model is the sieve,
> every result above becomes a statement about the real algorithm, and naming is a
> question worth asking. Before it, a name would attach to the wrong object and
> would have to be withdrawn.
>
> Passing it would still say nothing about quantum resource cost. A simulator
> bounds the classical structure of the attack and nothing more.

No formula appears in that block by deliberate choice: the interval relation was
transcribed wrongly once in drafting, so the permanent record points at the
paper's section rather than restating it. For the same reason, one snag should be
carried wherever Figure 1 is discussed: the paper's interval recursion as written
needs about twice the published depths, so its recursion and its closed form
disagree, and the closed form is the one matching the table. Figure 1 reproduces
in full, depth column included, once the schedule is fixed in advance rather than
chosen per level.

Practical scale note: `log L = 18` and `20` are the realistic targets, not 26 or
28 (§5).

---

## 7. Provenance

- Tree: `collimation-sieve` `737599a`, tag `v0.7.3`. Work-folder copy; repository
  untouched.
- New code, work folder only: `src/depthfirst.py` (schedules, eager-frozen
  control, depth-first walk), `src/joincollimate.py` (hash-join collimation,
  identity test, `trial_join`).
- Pre-registration: `work/prereg/PREREG-depthfirst-2026-12-22.md`.
- All runs on pc through the Claude Science compute tools, recorded as runs; no
  rented compute, no commits, no money spent.
- Abandoned for time: n = 144 on the `√n` curve, and the n = 64 interval point.
