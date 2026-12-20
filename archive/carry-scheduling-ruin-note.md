# Carry-Scheduled Bit Clearing as a Discrete Ruin Process

**Mason Bramer**
December 2026

Working note. Derivations and measurements are in `collimation-sieve`; the
commit DAG and the signed, OpenTimestamps-attested tags in `timestamps/` are
the provenance record.

---

## Summary

A bit-clearing schedule with fractional-carry accounting and a hard cap on
surviving elements satisfies an exact identity:

    deficit = loss + carry_final - spare

with a measured maximum absolute residual of 0.000 over 250 trials in each of
four parameter cells. The schedule succeeds if and only if
`loss + carry_final <= spare`.

That is the survival condition of a **discrete ruin process**: a bounded reserve
(`spare`) consumed by accumulating losses (`loss`), with success defined as
never crossing zero. This note states the identity, gives the closed forms for
its terms, and proposes the identification with classical risk theory, which
would supply a derivation for the one quantity measurement could not close.

## Scope

**The simulator these results were measured in is not the collimation sieve.**
It scales `2^(n/4)`; the real sieve is subexponential in `sqrt(n)`. The two
disagree at every measured n -- a factor of 2^2.1 at n=16, 2^9.2 at n=80, 2^35
extrapolated to n=257 -- so they are not one cost function observed at different
scales. In log space every curve here is a line of slope 0.25, where the sieve's
slope decays toward zero. This construction belongs to the brute-force and
kangaroo family, with a better constant than either, and not to the sieve family.
The reason is structural: labels are classically known to the simulator, so it
solves an easier problem than an attacker faces.

**Nothing here is evidence about CSIDH, isogeny-based group actions, or any
deployed cryptosystem.** The results are exact statements about a scheduling
construction, and the construction is the contribution.

## The construction

Elements are combined pairwise. At each level the schedule clears `t` whole bits,
where `t = floor(want + carry)` and `want = log2(product / budget)`. The
fractional remainder is banked as `carry` rather than discarded. Two policies:
**greedy** spends the carried bit as soon as it accumulates; **deferred** banks
it unless spending would drop survivors below the budget. Both are introduced
here and have no counterpart in the literature this work was measured against.

Surviving elements are capped at `budget` each level, which is what makes the
reserve bounded.

## Results

### 1. The identity

    deficit = loss + carry_final - spare        max |residual| 0.000

over 250 trials in each of four cells. `loss` is the realised shortfall measured
against the ideal schedule's own per-level survivor count; `carry_final` is the
banked fraction left unspent; `spare` is the schedule's slack. Since `t` cannot
overshoot the remaining modulus, `deficit` is a non-negative integer, so
`loss + carry_final` is supported on `{spare, spare+1, ...}` and success is
exactly `P(deficit = 0)`. Measured, `P(loss + carry <= spare)` reproduces the
observed success rate in all five cells tested across two budgets.

### 2. Closed form for the reserve

    spare = (c - n) mod log2(budget),   c = (2^p - log2 budget) mod log2 budget

where `2^p` is the first squared element count exceeding the budget. Verified at
every integer n from 12 to 160 at budgets 16, 32, 64, 128, 256 and 512. The
constant is derived, not fitted. **The reserve is bounded by
`log2(budget) - 1`** while the number of loss-bearing levels grows like
`n / log2(budget)` -- an accumulating drain against a bounded reserve.

### 3. The loss law

`lambda(p) = 0.321 ln(p) - 0.328` per level, fitted over nine depths, with
residual sum of squares 6.3x lower than a linear fit. The per-level loss profile
alternates -- a level loses heavily, the next recovers to near the cap -- and the
envelope is self-similar: three depths collapse onto one curve when position is
normalised by depth, mean spread 0.103 bits.

### 4. Two regimes, separated by dispersion

The deficit is Poisson-like while its mean is below about one unit: Fano factor
0.79 to 1.00, and the success rate is `e^-mu` to within 0.03 with no fitted
parameter. Above that the deficit is sharply under-dispersed, Fano near 0.2, and
the rate collapses an order of magnitude below `e^-mu`. Below the gate most
trials lose nothing and a few lose one unit; above it every trial loses and the
floor itself has lifted off zero.

### 5. Depth prediction

    L_min = root(f, n) + 2 + [margin < ~4],
    f(p)  = p log2(budget) - lambda(p) p + prefix - carry

Exact at all nine measured n from 16 to 80, implemented with a selftest. Above
n ~ 113 the bracketed term is unreachable and the expression reduces to
`root + 3` with no free parameter. **The threshold is bracketed by (2.91, 5.04)
on two cells and has no derivation.** Two candidate explanations -- censoring,
and the dispersion gate above -- were tested and both refuted.

## The proposed identification

The structure above is a discrete ruin process:

| this construction | classical risk theory |
| --- | --- |
| `spare`, bounded | initial capital `u` |
| `loss` accumulating per level | accumulated claims `S(t)` |
| success: `loss + carry <= spare` | survival, no ruin |
| `deficit = loss + carry - spare` | deficit at the time of ruin |
| `P(deficit = 0)` | survival probability `1 - psi(u)` |

The distribution of surplus immediately before ruin, and the deficit at ruin, are
named central quantities of that field. The discrete case here was derived
independently of it.

**What the identification would buy.** Lundberg's inequality bounds the ruin
probability by `psi(u) <= e^(-R u)`, where the adjustment coefficient `R` solves a
moment-generating equation in the claim and premium distributions. Result 5's
threshold -- bracketed on two cells, with no derivation, recorded as a defect --
has the shape of a quantity that falls out of that equation. If the mapping
holds, the one result measurement could not close has a closed form already in
print.

The regime split in result 4 would map to the light-tailed versus heavy-tailed
distinction, which is the first separation risk theory makes and the reason the
two regimes have different asymptotics rather than different constants.

**What would confirm or refute it.** Three checks, in order of cost: whether the
per-level loss distribution satisfies the moment condition Lundberg's `R`
requires; whether `R` computed from that distribution reproduces the measured
threshold in (2.91, 5.04); and whether the Pollaczeck-Khinchine formula predicts
the measured success rates in the under-dispersed regime where `e^-mu` fails.
Any of the three failing localises where the analogy breaks.

## Open

The threshold's derivation, pending the checks above. Whether the identity's
terms hold at budgets above 256, where the loss surface stops being planar in
`(ln p, log2 budget)` -- a planar fit predicts 0.000 against 0.1414 measured.
Whether any of this survives a reconstruction that reproduces published
CSIDH-512 figures, which is the gate that would make it a statement about the
collimation sieve rather than about this construction.

## Acknowledgments

Chris Peikert, *He Gives C-Sieves on the CSIDH* (IACR ePrint 2019/725,
EUROCRYPT 2020) -- the analysis this work is measured against. The depth
relation `d ~ log_L(N/S_0)/(r-1)` was derived here before that paper was read,
which the commit DAG shows by parent-child ordering and tag v0.6.1 attests by
timestamp; it is a rediscovery and is recorded as one.

Claude (Anthropic) -- implementation: the simulator variants, measurement
harnesses, analysis code, and the thirty-seven defects recorded in `CHANGELOG.md`.
