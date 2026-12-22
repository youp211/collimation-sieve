# Results

Mason Bramer, December 2026. Derived in this repository; the commit DAG and the
signed, timestamped tags in `timestamps/` are the record.

## Scope, stated first because it governs everything below

This simulator is **not** the collimation sieve. It scales `2^(n/4)`, which is
exponential in `n`; the real sieve runs in `exp(O(sqrt(log N)))` time and
queries, i.e. `2^O(sqrt(n))`. The two disagree at every n measured --
2^2.1 apart at n=16, 2^9.2 at n=80, 2^35 at n=257 -- so they are not the same
cost function seen at different scales. In log space every curve here is a line
of slope 0.25, where the sieve's slope decays toward zero. This is a member of
the brute-force and kangaroo family, with a better constant than either, and not
of the sieve family.

**No result below is evidence about CSIDH, isogeny group actions, or any
deployed cryptosystem.** They are exact statements about a well-defined object
that is not the one the project is named after.

The object the sieve literature addresses is the dihedral hidden subgroup
problem, equivalently the abelian hidden shift problem; CSIDH's security rests
on the group action inverse problem, which is an instance of it because the
class-group action commutes. See the README scope note for the statement in
full, and `notes/peikert-2019-725.md` for what a faithful model would have to
contain. This simulator has no group action, no isogenies and no quantum state.

## Exact, zero fitted parameters

**1. The solve condition is an identity.**

    deficit = loss + carry_final - spare

Maximum absolute residual 0.000 over 250 seeds in each of four cells. Therefore
a run solves if and only if `loss + carry_final <= spare`, and
`P(loss + carry <= spare)` reproduces every measured solve rate exactly across
five cells at two budgets. The carry rules this describes -- greedy and deferred
-- are inventions of this project with no counterpart in the literature, so this
is a result about a construction made here.

**2. Closed form for the schedule's slack.**

    spare = (c - n) mod log2(budget),    c = 2^p - log2(budget) mod log2(budget)

where `2^p` is the first squared vector length exceeding the budget. Verified at
every integer n from 12 to 160 at budgets 16, 32, 64, 128, 256 and 512. `c` is
derived, not fitted. Spare is bounded by `log2(budget) - 1` at every budget while
productive levels grow like `n/log2(budget)`.

**3. Peak memory.**

    peak live elements = max over j of 2^(L-j) * min(2^(2^j), budget)

Exact in 15 of 18 measured cells, a tight upper bound in the remaining three, and
the predicted peak level correct in all 18. The peak occurs mid-run, at the level
where the budget cap first binds while the pool is still wide -- not at the leaf
pool and not inside collimation.

**4. A floor on depth.** `ideal_levels(n) <= L_min` at all nine measured points,
tight at three. Below the floor a solve is arithmetically impossible: at n=72,
L=14 has a best-case `sum_t` of 68 against 72 needed, so no sampling is
informative there. This is capacity arithmetic and it is cheap to check, which
makes it cheap to forget: the frontier run at n=136 budget 1024 L=16 has capacity
126 against n=136 and was queued for 200 seeds and 11 hours anyway (CHANGELOG 40).

## Measured laws, one fitted parameter or fewer

**5. Per-level loss is logarithmic in depth, as an average.**
`lambda(p) = 0.321*ln(p) - 0.328`, fitted over nine depths, SSE 6.3x lower than a
linear fit. The envelope is self-similar **among deep cells**: three depths
collapse onto one curve when position is normalised, mean spread 0.103 bits.

That average covers three mechanisms that move independently (FINDINGS 40). The
first lossy level saturates, rising 0.132 -> 1.860 over L = 6 to 12 and pinning
at exactly 2.0 from L=15 -- a feedback bound, since `m` reaching half the budget
makes the schedule adapt and stops the fall. The alternation is depth-dependent:
both parities lose at L=6 and 7, only one by L=12. The envelope is linear in
`log2(pool)` with a budget-dependent slope that decays at 0.73 then 0.64 per
doubling, which is a 12% residual rather than one rate. A logarithm is what the
average of those looks like; the fit is silent about each of them, and
`analysis/predict.py` consumes the average.

**6. L_min is the depth floor plus the loss.** Result 4 gives the floor:
`capacity(L)`, the loss-free total of per-level `t`, follows from the budget
alone, since vector length starts at 2 and squares until the cap binds. Result 5
gives the loss. The rule is

    L_min = smallest L with capacity(L) - n > total_loss(L)

Exact at all nine measured n from 16 to 80 at budget 64, and correct on 8 of 9
measured cells at budgets 16, 32, 128 and 1024. Confirmed against the superseded
form at n=136, budget 1024: the two disagree there, and the cell gives 0 solves
in 60 seeds (FINDINGS 41). It carries **no** fitted
structural constants: the `prefix`, `carry`, `+2` level offset and ~4-bit margin
threshold of the earlier form were a budget-64 encoding of this same arithmetic,
which is why two of them had no derivation and one had two refuted explanations
behind it (CHANGELOG 36, FINDINGS 39).

The one miss is a cell two bits from the threshold whose rate is 0.012. The rule
compares spare against the loss's **mean**, so it predicts whether the median run
clears and is silent about the rate near the threshold, where the lower tail of
the loss distribution decides. Result 2's `P(l + c <= spare)` rates those exactly.
**The rule classifies; it does not rate.**

Superseded form, kept because `analysis/predict.py` still implements it and its
selftest is a regression guard:

    L_min = root(f, n) + 2 + [margin < ~4 bits],
    f(p)  = p*log2(budget) - lambda(p)*p + prefix - carry

## Method

**7. Measure the mechanism, not the outcome.** When the target is rare, find an
exact identity for it and measure its terms, which are not rare. A loss profile
costs 300 seeds and contains no rare event; a solve hunt at n=80 L=17 spent 1,450
seconds across two carry policies to return nothing. The advantage scales as
`1/P(target)`, so it grows as the problem gets harder.

**8. Change the axis, don't buy more depth.** Extrapolation cost on the depth
axis grows as `2^p` while the lever arm grows as `ln(p)`. Raising the budget
instead moves the operating depth inside the measured range and moves lambda
toward a bounded floor, narrowing the n=257 estimate from a full level to half a
level on the same data.

**9. The knob taxonomy.** Control knobs, observable knobs, apparatus knobs, each
with its own failure mode. Of the fifteen defects logged on 2026-12-19, roughly
twelve were knob-handling errors rather than wrong science. See README.

## On naming

These are stated as an identity, closed forms, measured laws and a method,
because that is what each one is. None is named after anyone, and none is called
a law of the collimation sieve, because the object measured is demonstrably not
the collimation sieve -- see Scope.

The gate that changes this is specific: reproduce Peikert's published CSIDH-512
figures, around 2^15.7 queries at 2^40 QRACM at depth 8 (eprint 2019/725). At
that point the model is the sieve, every result above becomes a statement about
the real algorithm, and naming is a question worth asking. Before it, a name
would attach to the wrong object and would have to be withdrawn.

Independent rediscovery is recorded where it happened: the depth relation
`d ~ log_L(N/S0)/(r-1)` was derived here before 2019/725 was read, which the
commit DAG shows by parent-child ordering and tag v0.6.1 timestamps. See
`AUTHORS.md`.
