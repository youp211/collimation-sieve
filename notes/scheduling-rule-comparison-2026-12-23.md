> **Scope note added 29 December 2026.** Working evidence note, body unchanged (source key
> N8). Its one use of "quantile law" predates CHANGELOG entry 56, which took that word out of
> the repository's prose; read it as *quantile relation*. The measured content — Peikert's
> per-node retry rule run beside `level_t`, with `src/sieve_modes.py` untouched — is unaffected.

# Two scheduling rules, measured beside each other

Mason Bramer / collimation-sieve. Measured 2026-12-23 against a work-folder copy
of tree `737599a`, tag `v0.7.3`. **Nothing was written into the repository and
`src/sieve_modes.py` is untouched**, so `lambda`, `DUTY`, the quantile law,
estimator D and the n=136 confirmation all still stand on the rule they were
calibrated against. Nothing here recalibrates or invalidates any of that.

## 0. Whose rule this is

The replacement rule is **Peikert's**, read off eprint 2019/725 and its README:
interval sizes fixed in advance by the schedule of his Section 3.3.2, with the
only run-time adaptation per node — a length is requested of each recursive call
and a short return is discarded and recomputed, at a discard threshold he sets to
0.25 or 0.40.

It is not an invention of this project's and not of this analysis's. Mason
offered credit for it; it is not mine to take. What was added here is the
translation into this simulator's mask rule, where the fixed quantity is the
t-schedule rather than a range size, plus the query accounting. Those two are
mine and they are small. Code: `src/depthfirst.py`, `trial_peikert_retry`.

## 1. The two rules are not comparable on solve rate

`level_t` fixes the query budget at `arity^L` leaves and reports a **rate**.
Peikert's rule fixes the schedule, retries short returns until the tree is good
enough, and reports a **cost**. They are dual formulations of the same cell,
which is why he publishes `log Q` and this repository publishes `L_min`. Putting
their solve rates in one column is a category error.

So the comparison below is cost at a fixed n: `log2(leaves)` for the retry rule
against the nominal `L`, which is `log2` of `level_t`'s query budget.

## 2. Results, 16 cells, 40 seeds each, mask rule, arity 2

| cell | `level_t` rate | retry log2 leaves | nominal L | premium | discard | dead nodes |
|---|---|---|---|---|---|---|
| n=24 b=64 L=7 | 0.950 | 7.00 | 7 | 1.00× | 0.000 | 0 |
| n=32 b=64 L=8 | **0.000** | 8.24 | 8 | 1.18× | 0.100 | 0 |
| n=32 b=64 L=9 | 1.000 | 8.24 | 9 | 0.59× | 0.100 | 0 |
| n=40 b=64 L=10 | 0.900 | 11.50 | 10 | 2.83× | 0.654 | 1 |
| n=48 b=64 L=11 | 0.000 | 15.56 | 11 | 23.5× | 1.822 | 54 |
| n=24 b=128 L=7 | 1.000 | 7.00 | 7 | 1.00× | 0.000 | 0 |
| n=32 b=128 L=8 | 1.000 | 8.00 | 8 | 1.00× | 0.000 | 0 |
| n=40 b=128 L=9 | 1.000 | 9.05 | 9 | 1.04× | 0.025 | 0 |
| n=48 b=128 L=10 | **0.475** | 10.58 | 10 | 1.50× | 0.272 | 0 |

All at threshold 0.25. Threshold 0.40 costs more everywhere, as Peikert's own
remark implies: mean `log2(leaves) − L` is **+0.367** at 0.25 and **+0.731** at
0.40, so the premium averages about 1.29× against 1.66×.

### 2.1 The headline

**At n = 32, budget 64, depth 8, `level_t` solves 0 of 40 seeds and the retry
rule solves 40 of 40, at 1.18× the leaves and with no dead nodes.** Nothing was
added to the model: same cell, same collimation rule, same budget, only the
scheduling rule swapped. The clean second case is n = 48, budget 128, depth 10,
where `level_t` gives 0.475 and the retry rule solves every seed at 1.50×.

The consequence is narrow and should not be overstated. Result 4's depth floor is
untouched, and it is still a floor. What this shows is that the **gap** between
that floor and the recorded `L_min` is partly a property of the scheduling rule
rather than of the mechanism: at that cell the recorded `L_min = 9` is the rule's
number, and the problem itself is solvable at depth 8.

### 2.2 Correlations

| | threshold 0.25 | threshold 0.40 |
|---|---|---|
| discard fraction vs depth | r = +0.741 | +0.829 |
| discard fraction vs n | r = +0.648 | +0.763 |
| discard fraction vs `level_t` rate | r = −0.364 | −0.377 |

The third row is the interesting one: the discard fraction rises where
`level_t`'s rate falls. **The two rules agree about which cells are hard**, by
different instruments and different definitions of difficulty. That is a
cross-validation of the loss mechanism from outside the calibrated path, and it
is the result here that is worth the most.

## 3. Where the retry rule breaks, stated plainly

- **It degrades rather than failing.** At n = 48, budget 64, depth 11 it hit the
  retry cap with 54 dead nodes across 40 seeds. The 1.000 in that row is the rule
  giving up, not solving. The success test checks that the modulus reached 1 and
  the root is non-empty; it does not check that the root is long enough to be
  useful. Any row with dead nodes above zero should be read as unresolved.
- **It has no effective depth parameter.** `log2(leaves)` is identical at depth L
  and L+1 in every cell measured, because the schedule trims to the same
  productive depth. `level_t`'s rate, by contrast, moves sharply with L. The two
  cannot share a table column without that being said.
- **The premium explodes near the capacity floor**: 1.00×, 1.18×, 1.50×, 2.83×,
  23.5× as cells approach it. Whether that is Peikert's rule's behaviour or an
  artefact of translating it onto the mask rule is not settled here.
- **One implementation, one session.** The whole table is a single
  implementation of each rule, measured in one sitting. The frozen-schedule
  bracket it builds on replicated on disjoint seeds (adaptive 0.620, 0.935,
  0.970, 0.985 against frozen 1.000 and 0.000), but that is also one
  implementation.
- **Mask rule only.** The interval rule cannot be run at any interesting budget:
  the hash join that makes large budgets affordable works because the mask
  condition is a congruence on low bits, and the interval condition is on high
  bits where carries couple the lanes. FINDINGS 22's decomposability asymmetry
  turns up here as a limit on what can be measured at all.

## 4. What this does not touch

Nothing in the calibrated path. `level_t` is unchanged in the repository, and
every result calibrated against it keeps its footing. If the two rules disagree
about rates near `L_min` — and §2.1 says they do — that is a finding to record,
not a licence to recalibrate anything.

What it does change is how `L_min` should be described: as the minimum depth
*under this repository's scheduling rule*, not as a property of the construction.
That wording belongs wherever `L_min` is defined.
