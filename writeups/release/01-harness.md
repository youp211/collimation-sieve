# The harness: a budget-capped combination tree over Z_{2^n}, and the instruments that measure it

**Mason Bramer** · 23 December 2026 · repository `collimation-sieve`, tree `737599a`, tag `v0.7.3`

Companion documents: [`02-results.md`](02-results.md) carries the measurements and [`03-mathematics.md`](03-mathematics.md) the derivations. This one carries the object, so that every number there is a number about something definite.

---

## 1. What the object is

Three things are easy to conflate here, and the package names them separately:

1. a **model** — a stochastic process, in `src/sieve_modes.py`, that imitates one structural feature of the collimation sieve and omits the rest;
2. a **measurement harness** — `analysis/`, `bench/`, `regress.py`, `remote/`: instruments that measure the model, plus gates that stop those instruments reporting things that are not there;
3. a **defect log** — `CHANGELOG.md`: every instrument that was wrong, and how it was caught.

"Framework" would mean (1) and (2) together and invites a reader to judge the project as a reusable library. **A model with a measurement harness and a defect log** is the accurate description and is also the honest scope claim.

### 1.1 Positioning statement

> A classical budget-capped combination tree for collimation-style search over `Z_{2^n}`, with an exact capacity relation `L ≈ n/log2(budget)`. Along a budget grown as `2^√n` it traces a `2^O(√n)` time-memory curve, a curve it shares with Wagner-type k-tree algorithms and which carries no evidence of sieve structure; the collimation rule itself does not move the curve. Includes a measurement harness and a defect log.

### 1.2 Explicit non-claims, stated before any result

- No result is evidence about CSIDH, isogeny group actions, or any deployed cryptosystem.
- The simulator has **no group action, no isogenies and no quantum state**, and the group order is hardwired to `M = 2^n` rather than a real class-group order.
- The carry policies have no counterpart in the published algorithm.
- The scheduling rule reads a realised minimum across a whole level, which the published algorithm does not do (§6.1).
- Nothing here bounds quantum resource cost. A classical simulator bounds classical structure and nothing more.
- **A solve is not a key recovery.** `solved` is `M == 1`, i.e. the schedule cleared `n` bits. Runs in the main harness plant no secret and check no value against one. The substitution of "recovered an n-bit key" for "cleared n bits of schedule" is the single easiest ground on which this work could be dismissed, and it would deserve to be. `02-results.md` §6 measures the gap rather than arguing about it.

### 1.3 Terms

Defined in the order they are needed.

- **Collimation sieve** — Kuperberg's algorithm, and Peikert's variant, for the dihedral hidden subgroup problem, equivalently the abelian hidden shift problem. It runs in `exp(O(√log N))` time and queries, i.e. `2^O(√n)` for `n = log2 N`.
- **CSIDH** — an isogeny-based key exchange whose security rests on the group action inverse problem, an instance of abelian hidden shift because the class-group action commutes. This is why the sieve is of cryptographic interest.
- **Oracle query** — one invocation of the hiding function. In the real algorithm queries are the expensive resource and are quantum; here a query is the construction of one leaf label, and is classical.
- **Collimation** — combining vectors so that only sums agreeing on a chosen coordinate survive, then relabelling survivors into a smaller range. **mask** keeps a congruence class selected by the low `t` bits and relabels `s >> t`; **interval** keeps a contiguous range selected by the quotient and relabels `s mod S`. The interval rule is Peikert's.
- **budget** — the cap on how many labels a vector may carry. The project's main control knob.
- **t** — bits cleared at one level. **capacity(L)** — the loss-free total of `t` over `L` levels. **spare** = `capacity − n`.
- **carry** — the fractional bit left when `t` is floored, banked for later levels. *Both carry policies are inventions of this project.*
- **loss** — the shortfall of realised survivors against the ideal schedule's own survivor count, in bits.
- **deficit** — `n − sum(t)`. A run **solves** iff it is zero.
- **cell** — one parameter point `(n, budget, L)`, possibly with rule, carry policy and arity. **setting** — one `(budget, L)` pair, which the sweeps ran across seven values of `n`, so one setting is seven cells. The two are counted separately throughout: the loss fit's "40" are settings, the planning rule's "301" are cells. **rate** — solves divided by trials in a cell.
- **L_min** — the smallest depth at which the model solves. **Two definitions are in circulation in this record and they are not interchangeable:** the smallest `L` with a non-zero rate, and the smallest `L` with rate ≥ 0.5. They coincide where the transition is sharp, and did at every shared budget-64 point, but rows measured under one must not be compared against rows measured under the other. Every table in `02-results.md` states which it used.
- **fat level** — the level holding the peak number of live elements. Named because `02-results.md` §5 measures how much lives there and §6 measures whether it can be faked.

### 1.4 Four categories, kept apart on purpose

The project's central methodological failure (CHANGELOG 34, §7.2 below) is an empirical relation extended past its measured range and then quoted as though it were still measured. The defence is to keep four words apart:

- an **identity** — exact, holds by construction (`deficit = loss + carry_final − spare`);
- a **closed form** — an exact formula with no fitted constants (`spare = (c − n) mod log2(budget)`);
- an **empirical relation** — a regularity measured over a stated range, with however many fitted parameters it needs (`loss ≈ 3.684·depth/log2(budget) − 1.862`);
- a **conjecture** — a claim not tested over the range it is stated for.

**On the word "law".** These four documents do not use it of the project's own results, and CHANGELOG entry 56 took forty-seven such uses out of the repository's prose. **It is not gone from the record, and an earlier version of this paragraph claimed more than it should have.** Ten uses stay in the repository deliberately, where the word is the subject rather than the claim; and the evidence notes this package footnotes were never put through that pass — `notes/collimation-sieve-scaling-evidence-2026-12-22.md` reads "loss law", "capacity law", "cost law" and "quantile law" of results measured here, and `notes/scheduling-rule-comparison-2026-12-23.md` repeats the last. Both now carry a dated scope header saying so; the bodies are unchanged, because the practice of §7.4 is to retract in place rather than to rewrite a record. A law is conferred by a field, not claimed by an author, and a reviewer reads a self-applied one as a claim about standing rather than about measurement. The neutral terms are *relation* or *scaling relation* where constants are fitted, and *closed form* or *identity* where none are. Nothing here is named after anyone either.

---

## 2. The model

One trial, as implemented in `sieve_modes.trial`:

1. Build `r^L` leaves, each a vector `[0, u]` with `u` uniform on `Z_M`, `M = 2^n`. Leaf count is the query count.
2. While more than one vector remains and `M > 1`:
   a. compute `t` **once for the whole level** from the pool's realised minimum vector length, the budget, the banked carry and the carry policy (`level_t`);
   b. combine vectors in groups of `r`, keep one bucket's survivors, relabel into the reduced range, truncate uniformly at random to `budget` (`collimate`).
3. Solved iff `M` reaches 1, equivalently iff `sum(t) = n`.

Four axes vary as **parameters, not code forks**: collimation rule (`mask`, `interval`, `mask_fast`), carry policy (`greedy`, `deferred`, `adaptive`, `gradient`, `observed`, `absorb`), arity, budget. That is a deliberate design decision: a comparison between two rules is then a parameter change rather than a diff between two implementations that would first have to be proved equivalent.

### 2.1 How to run it

```
# one cell, directly
python3 -c "from src.sieve_modes import trial; print(trial((n, budget, L, seed)))"

# a sweep, with the memory gate and resumable batches
python3 remote/dst_cells.py --help

# which cells are runnable at all, before queueing any
python3 -c "from analysis.feasible import shape; print(shape(L, budget, 2))"
```

`analysis/feasible.py` answers the last question before compute is spent. It exists because a profile was once queued needing 67 GiB against 64 GB of RAM — an OOM the project's own memory formula predicts exactly, with the formula sitting unread in the project's own findings. Its `BYTES_PER_ELEM = 40` with `SAFETY = 3.0` is deliberately **not** updated to the measured per-element figure, and the file says why: changing it would move every row of a frontier table published under the old numbers. Consequence for any reader: **a GiB figure is meaningless without the bytes-per-element convention beside it.** `02-results.md` names the convention at every memory figure.

### 2.2 The streaming evaluator

A depth-first evaluator holds one vector per level on the active root-to-leaf path and regenerates nodes on demand, so the peak is about `L·budget` rather than the eager `max_j 2^(L−j)·min(2^(2^j), budget)`. A later version replaces the recursion with an explicit binary-counter stack, which makes the whole live state (next leaf index, stack of completed subtrees, RNG state) small enough to journal, so a run can be checkpointed and resumed bit-exactly.

Both began as work-folder copies on pc (`results/out/stream_collimate.py`, `results/out/stream_resumable.py`) and are **committed in the repository** at `writeups/release/repro/`, though not in this package — see §6.4. Two gates, both bit-exact, both passed: the stack rewrite reproduces the recursive evaluator (identical root hash, peak and `sum_t` at n=130 and n=160), and a crashed run resumed from its journal finishes to identical bits through one crash and through two. The second gate earned its keep — it exposed a defect where `load()` dropped the checkpoint cadence, so a resumed run silently stopped journalling and a second crash lost everything back to the pre-crash checkpoint.

**What streaming does and does not buy** is the subject of `02-results.md` §5 and §6. In one line: it buys schedule reach and buys nothing at all for key recovery, because regenerating a node destroys the lineage a recovered value depends on.

---

## 3. Architecture

Four layers, each depending only on the one beneath: **simulation** (`src/sieve_modes.py`) → **verification** (`bench/benchmark.py`, `regress.py`, `analysis/test_estimators.py`) → **measurement** (`analysis/sensitivity.py`, `analysis/disttest.py`, `remote/dst_cells.py`) → **prediction** (`analysis/predict.py`, `analysis/feasible.py`). A prediction-layer result costs nothing to recompute; a measurement-layer result costs compute; the verification layer exists to stop the measurement layer reporting things that are not there.

**Everything that measures the model imports `trial` from one module.** That is the most load-bearing decision in the codebase, and it is load-bearing because of what happened when it was violated — see §7.1.

Three functions carry the model:

**`collimate(vs, M, budget, rng, t, mode, stats=None)`** buckets all `prod(len(v))` sums by key (low `t` bits under mask, high bits under interval), draws one bucket **size-weighted**, relabels, truncates to budget. Cost is `O(m1·m2)`: it enumerates the whole product. *Divergence:* the interval branch is Peikert's rule in form but with no explicit range size `S` fixed in advance, no arity schedule, and no regularization or discard step.

**`collimate_fast`** is the mask rule bitwise-decomposed: the bucket is chosen first by drawing a uniform element of the product and taking its bucket (exactly the size-weighted distribution, so distributionally equivalent, not byte-identical), membership is tested on the low `t` bits alone, and the full-width sum is computed only for survivors. It assumes carries propagate upward only — checked, 0 of 200,000 mismatches. It is mask-only by construction: the interval key is the high bits, which do depend on carries out of the low bits, and attempting it anyway measured 24,470 mismatches in 50,000.

**`level_t(pool, M, budget, carry, carry_mode, arity)`** decides `t` once for the whole level from `m = min(len(v) for v in pool)` and `want = log2(m^arity / budget)`. Six policies share it. `observed` carries the simulator's only fitted constants (`OBSERVED_C = 0.64`, `OBSERVED_P = 0.795`, from 21 measured per-level losses at RMS 0.140 bits) and its docstring says in terms that neither is derived.

**The divergence that matters is here.** Peikert fixes interval sizes in advance (Section 3.3.2 of eprint 2019/725) and adapts only the length requested of each recursive call, discarding short returns; nothing in the published algorithm reads a quantity across a whole level. §6.1 is about what that costs.

---

## 4. Verification: pin, gate, refuse

Three mechanisms, each added after the previous one failed to see something.

**The golden trace** (`bench/benchmark.py`) replays twelve traces across eighty levels — solving, dead, divergent, arity-3, arity-4 cells, both rules — and asserts byte-identical behaviour. Validated against four deliberate perturbations: removing bucket size-weighting (147 differences), an interval off-by-one (99), masking `t+1` bits (120), and `<` → `<=` in the deferred threshold (**zero** differences, recorded as an honest negative, since that branch fires only in a measure-zero case). Its limit is exact and stated: it can certify only changes that leave the RNG stream alone.

**Thirteen property gates** (`regress.py`), each declared with the finding it locks via a `gate(name, locks, xfail=False)` decorator, so findings are executable rather than prose that rots. XFAIL gates are known-broken and reported separately, on the principle that an XFAIL starting to pass is also news.

| gate | locks |
|---|---|
| `determinism` | same seed reproduces the same run exactly |
| `bit-accounting` | carry accumulates, `sum(t)` never exceeds `n` |
| `mechanism` | solved iff cleared bits sum to exactly `n` |
| `feasibility` | never solves iff `max sum(t) < n` |
| `closed-form` | `L_min = ceil(n/floor(log2 b)) + growth` |
| `estimator-recovery` | `strict_crossing` recovers a known crossing |
| `memory-model` | the peak-memory model against `results/memcal.csv` |
| `memory-refusal` | the refusal gate refuses the right cells *and only those* |
| `grid-refusal` | `strict_crossing` refuses a grid too coarse |
| `percentile-coverage` | the percentile interval covers at nominal |
| `kinked-bias` | the kinked-curve bias sits in its measured range |
| `bracket-agreement` | two-pass bracketing agrees with itself |
| `golden-trace` | runs the behavioural pin inside the gate suite |

Two deserve note. `memory-refusal` tests **both directions** — a gate that refuses everything also never runs out of memory — which is the generic defence against a safety check that is trivially satisfiable. And `golden-trace` was added only at CHANGELOG 52, after three consecutive entries reported "the gates pass" without the one instrument that can see a changed execution path.

**A distributional test carrying a canary** (`analysis/disttest.py`) handles `mask_fast`, which the pin cannot certify. Three arms per cell: the claim (`mask` vs `mask_fast`), a control (`mask` vs `mask`, null true by construction), and a **canary** — a deliberately broken bucket rule that draws uniformly over present keys instead of size-weighted, favouring small buckets and shortening survivors. **The run fails if the claim fires *or if the canary does not*.** Measured: claim p 0.770–0.984 across five cells, canary p 5.9e-38 to 5.9e-84. The second condition is the design point, and its cause is CHANGELOG 15: two "BENCHMARK OK" lines that certified nothing because the perturbations they were meant to catch had silently never applied. **A test that cannot demonstrate its own sensitivity proves nothing by passing.**

**Estimators that refuse.** `analysis/fitlib.py` holds four crossing estimators and their sequence is the clearest illustration of how the project works. A global logistic fit flattened its slope across saturated levels and pushed crossings outside the sampled range. A weighted-window regression was recommended as an improvement and then **measured as a regression** — against a known crossing of 17.953 the fine-grid pair gives 17.951 and the seven-point window 18.498, because the solve curve is piecewise in logit space and extra points import model error; it is kept in the file and not used. `strict_crossing` interpolates between the straddling pair and **returns no number** when the grid cannot support one. Its refusal criterion was itself rebuilt once: the original bounded the pair by distance in `log2(budget)`, which is scale-dependent, so it silently refused small-budget cells already at maximum resolution while accepting coarser grids at large budget — and that exclusion produced a spurious result. It now bounds the **rate gap** (max 0.45), which is scale-free. Intervals are percentile bootstrap over the binomial counts, re-running the bracket selection, because which pair straddles 0.5 is itself random.

*Returning no number is a legitimate output of an estimator. The alternative — a number with a fictitious standard error — is worse than silence, because it will be quoted.*

---

## 5. The recovery harness

A separate, value-faithful harness exists because the main one cannot answer the question anyone will ask first. It carries a planted secret `s` through the mask arithmetic as a phase: each element is `(label, X, phase)` with `phase = X·s mod 2^n` by construction, verified for every survivor in 192 of 192 solved baseline runs. From a survivor with odd `X`, `s = phase·X^{-1} mod 2^n`. Fabricated elements get random `(label, X, phase)`.

This is the instrument behind `02-results.md` §6, and it is the one that settles the schedule-reach/key-recovery boundary by measurement. Code: `results/out/recovery_harness.py` on pc, and committed in the repository at `writeups/release/repro/recovery_harness.py` (read there 29 December 2026).

---

## 6. Limitations of the instrument

### 6.1 The scheduling rule is the model's core and is not the published algorithm's

The solve rate near `L_min` depends on a level-wide realised minimum that the published algorithm does not contain — and `L_min` is *defined* by that rate. So replacing `level_t` is not an addition to the model but a replacement of its central rule, and it would void the calibration behind the per-level loss relation, the parity gate, the depth estimators and the n=136 confirmation, because every one of them is calibrated against rates that rule produces.

**The discriminating gate is therefore not reachable by bolting the missing structure onto the present model.** It requires rebuilding the scheduling rule and recalibrating everything downstream. That is a decision for the author, not an implementation detail, and it is the real cost of the gate.

### 6.2 Five property gates test a superseded copy of the simulator

`regress.py` imports its collimation and scheduling helpers from an older module rather than from production, so five of the thirteen gates (determinism, bit-accounting, mechanism, feasibility, closed-form) run through it. This is the CHANGELOG 19 pattern living inside the instrument built to catch it.

Measured rather than assumed: 480 trials across six cells under both carry policies agree on `(solved, sum_t, ts)` with **no mismatches**, so the duplicate is behaviourally equivalent where the gates use it today. The cost is coverage — that module cannot express the interval rule, arity, the fast mask path, or four of the six carry policies — and the comparison is on summary quantities, not element-by-element survivors.

### 6.3 One gate does not work, and the repair is free

A deficit-tail estimator is gated to the case where a deficit of 1 is observed, on a two-cell calibration. The trigger is a seed-count artefact: at the cell it was installed for, a deficit of 1 appears at every seed count from 100 to 4,000, so the refusal never fires. And in the condition declared safe it over-predicts by up to **222×** against a brute-force truth of zero solves in 4,000 trials, stably across seed counts — printing "about 6 seeds for a success" for a cell that never solves. Both over-predicting cells sit below the depth floor, where a solve is arithmetically impossible, and the estimator never consults the capacity. **One check — refuse when `capacity(budget, L) < n` — removes both failures at no compute cost. It has not been applied.**

### 6.4 Other open items

- A real-data bracket disagreement of 0.21 at one cell is untested; the gate covering it says in its own docstring that synthetic draws do not reach it.
- A disabled coverage gate still fails at 0.875 against a 0.92 threshold, consistent with a recorded bias. Real, understood, honestly excluded rather than fixed.
- **The n=136 confirmation is recorded only in run logs** (30 of 30 seeds, rate 1.0, best `sum_t` 136/136, 9,286 s on 15 processes, against a recorded L=17 null of 0 of 60, in `~/proof/n136_L18_b1024.*` on pc). It is the project's strongest single confirmation and it is not in the repository's own records, and not in this package's data folder.
- The streaming, resumable and recovery code began as work-folder copies on pc and is **now committed** at `writeups/release/repro/` — `stream_collimate.py`, `stream_resumable.py`, `recovery_harness.py`, `decrypt_demo_README.py`. Reproducing `02-results.md` §5 and §6 needs that folder of the repository, not the `analysis/` tree, and those four files are not in this package.

---

## 7. What the defect log taught

Fifty-five logged defects, of which roughly a dozen silently produced wrong published numbers. Three lessons generalise past this project. **Every one of the fifty-five was found by running the thing and comparing against a reference. None was found by review.**

### 7.1 An instrument that duplicates its subject goes blind without reporting anything

`analysis/trace.py` imported the scheduling rule but carried its own copy of collimation, so the golden benchmark pinned the tracer's copy: three real perturbations of the production rule — removing bucket size-weighting, an interval off-by-one, masking an extra bit — **all reported byte-identical behaviour**. Hence the single-definition rule of §3, and the canary arm of §4.

### 7.2 Results were extended past their measured range, and the extension's failure was then recorded as a defect in the result

Four cases followed the same course: a spare threshold that classified eight cells correctly, a quadratic predicting depth to within 0.8 levels at nine points, a Poisson form giving the rate to within 0.03 wherever the mean deficit was under about a bit, and a self-similar loss envelope collapsing three depths to a spread of 0.103 bits. Each held over its range; each was then generalised — the threshold to all `n`, the quadratic's mechanism to an asymptotic ceiling, the envelope to depth-invariance — and the generalisation's collapse was written up as though the original measurement had failed. **It had not.** The results stand over their ranges; the extensions were conjectures.

Two instances are sharper than the rest. The threshold was presented as a model parameter without checking how the threshold quantity behaves as `n` grows: `spare` is bounded in `0…log2(budget)−1` *by construction* while productive levels grow like `n/log2(budget)`, so the threshold is crossed once and never recrossed. And one hypothesis scored 5 of 8 and was read as a near miss, when `level_t` caps `t` at the modulus width, making the bit-slack it turned on identically zero by construction — it reduced to the hypothesis it was meant to improve on and scored the same **because it was that hypothesis**. *A hypothesis that cannot come out false is not evidence when it comes out true*, and two lines of arithmetic on the branch condition would have shown it, as they would have for `carry_mode="absorb"`, which turned out byte-identical to greedy because its branch condition cannot fire.

### 7.3 The loss took six corrections before it was measured properly

It was charged against the budget rather than the ideal schedule's own survivor count, which billed every run a constant 4 bits for the schedule's own `0,0,2` prefix and inflated the mean from 2.788 to 6.788; it was compared across cells with different schedules rather than across depths; its arity factor was hardcoded at 2; and it was reported as understating by up to 1.83×, which was **retracted the same day** once `capacity − sum_t` was seen to equal `loss + carry` exactly, the discrepancy being the mean carry. Only then did the per-level form close with no fitted parameter, as a lower quantile of a size-biased binomial occupancy, and only behind a parity gate does it compose over a schedule — landing the totals because totals are phase-invariant, while the per-level profile stays a bit out of phase. The docstring's own verdict is the honest one: *not a mechanism*.

### 7.4 Three practices worth keeping

- **Pre-registration.** Writing the prediction down before the measurement, in a timestamped file. The scaling note of 2026-12-22 did this and reports *against* its own pre-registration, which predicted a negative result that did not come out. That is the strongest form of the practice: a pre-registration is worth something only when it is allowed to be wrong.
- **Retraction in place.** A withdrawn claim keeps its original text under a header saying it is withdrawn and why. A deleted claim can still be met elsewhere, and then there is nothing to find. The same reasoning keeps the refuted depth estimator in the tree with its refutation in the docstring and its selftest as a regression guard.
- **Executable findings.** Each gate names the finding it locks. Prose rots; a gate that encodes a finding fails when the finding stops being true.

---

## 8. Corrections the record needed, and where they stand

**Landed, all eight, as CHANGELOG entry 56** (commit `1c15f0b`, tag `v0.7.4`, 23 December 2026), verified by reading the committed tree on 29 December. Earlier versions of this section read "drafted, not applied", which was true when it was written and has not been true since. The list is kept because it is the record of what the repository's own prose used to claim.

1. `RESULTS.md:8`, "It scales `2^(n/4)`" → it scales `2^(n/log2(budget))`; `2^(n/4)` is the budget-18 row, not a property of the construction.
2. `RESULTS.md:13`, "every curve here is a line of slope 0.25" → every curve here is a line because every curve here was measured at a fixed budget; the slope is `1/log2(budget)`.
3. `RESULTS.md:13`, "not of the sieve family" → overstated; replace with the positioning statement of §1.1.
4. `README.md:4` and `README.md:93`, the same `2^(n/4)` claim.
5. The conclusion "raising the budget changes the slope and not the shape" → the comparison cannot produce a bend, because the capacity floor fixes the shape at any fixed budget. **Its measurements stand; the inference does not.**
6. The naming gate, restated in terms of the rows Peikert actually simulated (Figures 2–3 on the real group order) rather than the extrapolated Figure 1 — see `02-results.md` §7.
7. **The word "law", repo-wide.** Forty-seven uses naming one of the project's own results now read "relation" where the quantity is fitted and "closed form" where it is exact. Ten uses stay, with reasons: "power law" as a mathematical form, a quoted verdict string, and seven sentences whose subject is the refusal or the error. Delivered as a patch rather than applied, because the session that produced it could not write into the repository; verified on the patched copy — 13 of 13 gates pass, golden trace byte-identical across 12 traces and 80 levels. **Landed in entry 56. The patch file itself remains on pc at `~/claude-science/results/law-wording.patch` and is not in this package.**

**What entry 56 did not reach**, read in the committed tree on 29 December 2026. Its first item names `RESULTS.md` only, so `FINDINGS.md`'s own scope note still reads that the simulator's "`2^(n/4)` cost is exponential where the sieve's `exp(O(√log N))` is not" — the same claim, uncorrected, in the file a reader opens first. `archive/carry-scheduling-ruin-note.md` still carries "every curve here is a line of slope 0.25", "not to the sieve family" and "The loss law"; leaving an archive note as written is defensible, but nothing in the repository says that is why. And the evidence notes in `notes/` were never put through the pass at all — see §1.4.

One drafting caution for wherever Peikert's Figure 1 is discussed: the paper's interval recursion as transcribed needs about twice the published depths, so the transcribed recursion and the closed form disagree and the closed form is the one matching the table. Point at the paper's section rather than restating a formula.

---

## 9. Provenance and reproduction

- **Tree:** these documents were written against `collimation-sieve` `737599a`, tag `v0.7.3`, CHANGELOG entry 55. The head has since moved to `e1ee60f`, tag `v0.7.5`, CHANGELOG entry 58, which carries this package itself at `1c15f0b`; `main` is two commits ahead of `origin/main`. Read on the machine 29 December 2026. The commit DAG and the signed, timestamped tags in `timestamps/` are the record.
- **Release discipline:** `release.sh` signs a tag, pushes it, timestamps it through OpenTimestamps and appends to `PROVENANCE.tsv`. Receipts are committed, because the receipt is the only proof the timestamp exists. The dirty-tree check **fails** rather than warns — it used to warn and carry on, which is how one tag was cut over a snapshot that did not contain the findings it certified. History is not rewritten: signed tags attest to specific commit hashes, so a wrong tag is corrected with a new tag, never a deleted one.
- **Priority:** `AUTHORS.md` separates what was derived here from what came from the literature, keyed to parent-child ordering in the DAG rather than to recollection. The depth relation was derived here before eprint 2019/725 was read, and is recorded as an **independent rediscovery of a published result**. Recording a rediscovery as a rediscovery costs nothing; claiming it as new costs the reader's trust in everything else.
- **Verification:** the five commands in [`README.md`](README.md). All five pass on tree `737599a` under CPython 3.12.16. They were **not** re-run on `e1ee60f` for this document.
- **This package is committed, and the committed copies are its first version.** `1c15f0b` landed the four documents, the 15 data files they footnote and four reproduction scripts; the corrections of 29 December are in the project-folder copies only. `README.md`, "Status of the repository", states what that leaves a reader to check.

## References

- C. Peikert. *He Gives C-Sieves on the CSIDH.* EUROCRYPT 2020. <https://doi.org/10.1007/978-3-030-45724-2_16>; eprint 2019/725. Reference implementation: <https://github.com/cpeikert/CollimationSieve> (not read here).
- G. Kuperberg. *A subexponential-time quantum algorithm for the dihedral hidden subgroup problem*, SIAM J. Comput. 2005, <https://doi.org/10.1137/S0097539703436345>; and the 2013 collimation-sieve variant, <https://doi.org/10.4230/LIPIcs.TQC.2013.20>.
- D. Wagner. *A generalized birthday problem.* CRYPTO 2002 — the classical k-tree algorithm whose `2^O(√n)` time-memory curve this construction shares.
- eprint 2026/1707 (collimation arity and T-gate cost for CSIDH-512); eprint 2025/376 (hidden-shift cost for CSI-SharK) — current work in the area, cited so a reader can see the project is not positioned against a 2019 snapshot.

*Citation practice here: cite the version actually read, give a DOI where one exists, and distinguish "the paper says" from "the paper's code does". The two Peikert artefacts in this project — the published figures and the Haskell implementation — are separate sources, and the implementation has not been read.*
