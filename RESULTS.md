# Results

Mason Bramer, December 2026. Derived in this repository; the commit DAG and the
signed, timestamped tags in `timestamps/` are the record.

## Scope, stated first because it governs everything below

This simulator is **not** the collimation sieve. It scales `2^(n/4)`; the real
sieve is subexponential in `sqrt(n)`. The two disagree at every n measured --
2^2.1 apart at n=16, 2^9.2 at n=80, 2^35 at n=257 -- so they are not the same
cost function seen at different scales. In log space every curve here is a line
of slope 0.25, where the sieve's slope decays toward zero. This is a member of
the brute-force and kangaroo family, with a better constant than either, and not
of the sieve family.

**No result below is evidence about CSIDH, isogeny group actions, or any
deployed cryptosystem.** They are exact statements about a well-defined object
that is not the one the project is named after.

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
informative there.

## Measured laws, one fitted parameter or fewer

**5. Per-level loss is logarithmic in depth.** `lambda(p) = 0.321*ln(p) - 0.328`,
fitted over nine depths, SSE 6.3x lower than a linear fit. The per-level profile
alternates and its envelope is self-similar: three depths collapse onto one curve
when position is normalised, mean spread 0.103 bits.

**6. L_min from the mechanism.**

    L_min = root(f, n) + 2 + [margin < ~4 bits],
    f(p)  = p*log2(budget) - lambda(p)*p + prefix - carry

Exact at all nine measured n from 16 to 80. Implemented in `analysis/predict.py`
with a selftest. Above n ~ 113 the margin branch is unreachable and it reduces to
`root + 3` with no free parameter. The threshold is bracketed by (2.91, 5.04) on
two cells and **has no derivation** -- two explanations were tested and refuted
(CHANGELOG 36).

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
