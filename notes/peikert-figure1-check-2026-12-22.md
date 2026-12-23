# Peikert's CSIDH-512 Figure 1, recomputed from the paper's own relations

Checked 2026-12-22. Source: Peikert, *He Gives C-Sieves on the CSIDH*, EUROCRYPT
2020 (<https://doi.org/10.1007/978-3-030-45724-2_16>, eprint 2019/725), Figure 1
and Sections 3-4.1. Nothing here is written into FINDINGS or CHANGELOG.

## What the 2^15.7 figure is

It is **not a simulation**. Figure 1 is an extrapolation from the paper's cost
model to CSIDH-512 parameters; the caption calls the rows estimates. The
simulated runs are Figures 2 and 3, which top out at log L = 28 and report
measured query counts Q̃ against model counts Q at those parameters. The 2^15.7
in RESULTS.md's scope gate therefore names a model output, and the thing the
simulator validated at smaller L is the model that produced it.

Inputs, all stated in the paper: arity r = 2, log N = 257.1 (the known CSIDH-512
class-group order), S = L, S_0 ≈ L with the interval sizes fixed in advance
rather than chosen at run time, α = 1/2, L̃max = 8L, discard δ ≈ 0.02 at
threshold 0.25, log S − 2 bits
recovered per run, 56 bits left to brute force, and a tolerance of 2^0.3 between
the model count Q and the simulated Q̃.

## The recomputation

Relations used: S0 ≈ S·L^((r−1)/r) (eq. 3.4); R = L_max·⌈max{(1+α)log(S0/S),
log L_max}⌉ bits (eq. 3.5); Q = (r/(1−δ))^depth · log L′ per run (eq. 3.3),
summed over (log N − 56)/(log S − 2) runs.

| log L | depth | log S0 | QRACM mine | QRACM pub | log Q̃tot mine | pub | diff |
|---|---|---|---|---|---|---|---|
| 23.6 | 11 | 35.40 | 31.35 → 32 | 32 | 19.10 | 18.7 | +0.40 |
| 27.4 | 9 | 41.10 | 35.35 → 36 | 36 | 17.02 | 17.0 | +0.02 |
| 31.3 | 8 | 46.95 | 39.43 → 40 | 40 | 15.98 | 15.7 | +0.28 |
| 35.1 | 7 | 52.65 | 43.39 → 44 | 44 | 14.94 | 14.9 | +0.04 |
| 39.0 | 6 | 58.50 | 47.39 → 48 | 48 | 13.90 | 14.1 | −0.20 |

- **QRACM: all five rows reproduce**, to the table's rounding up to the next
  whole bit. This pins S0 = S·L^(1/2), α = 1/2 and L̃max = 8L as read correctly.
- **Query count: all five rows reproduce within 0.4 bits**, two of them to
  within 0.02, every residual inside the paper's own 2^0.3 tolerance.
- **Depth: all five rows reproduce exactly**, as ⌈log(N/S_0) / log(2L/3)⌉ with
  S_0 ≈ L — 10.15, 8.57, 7.35, 6.43, 5.68 against the published 11, 9, 8, 7, 6.
  (Resolved 2026-12-22 from the publication-route thread's reading of the
  schedule; my earlier ⌊log N / log L⌋ fitted four of five and was wrong.)

So all three computed columns of Figure 1 reproduce from the stated relations.

**One internal discrepancy, flagged rather than resolved.** The interval
recursion as transcribed, S_{i+1} = min{S_i·L^((r−1)/r), N}, needs 20, 17, 15,
13 and 12 levels for these rows — about twice the published depths — because at
r = 2 its per-level step is L^(1/2), i.e. 0.5·log L, where the closed form's step
is log(2L/3) ≈ log L. The closed form matches the table at all five rows and the
recursion matches none, so the schedule operating in Figure 1 shrinks the
interval by about 2L/3 per level; L^((r−1)/r) is the length balance, not the
interval step. Anything that turns on the schedule's exact form should take this
from the paper's own text, not from either transcription.

## What this does and does not establish

It establishes that Figure 1 is arithmetic over stated assumptions, and that the
arithmetic is right: the headline CSIDH-512 cost follows from the model with no
hidden step. It establishes nothing about whether the model is right — that
rests on Figures 2 and 3, i.e. on the simulator, at L up to 2^28 and on the
real group order.

Two assumptions carry the figure and are not derived anywhere in it: the oracle
cost (taken from [BLMP19]'s best-conceivable case, with depth and width
unknown), and that Q̃ stays within 2^0.3 of Q out at CSIDH-512 parameters, which
the paper checks only for L ≥ 2^22.

## Bearing on the scope gate

RESULTS.md makes reproducing the 2^15.7 figure the gate at which "the model is
the sieve". Recomputing Figure 1 does not pass that gate and cannot: Figure 1
never ran a sieve. What would pass it is agreement with Figures 2-3 at shared
parameters on the real group order. The gate as written points at the wrong
object, and is worth restating in terms of Figure 2-3 rows before it is cited in
a writeup.
