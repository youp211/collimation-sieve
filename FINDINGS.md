# Findings

All results are about the simulator in `src/`, which is **not** a faithful
model of Kuperberg's collimation sieve (see README scope note). Figures are
from runs on 2026-12-19 totalling roughly 500,000 trials.

## Established

### 1. Policy variants are statistically indistinguishable

Three scheduling policies — `blind` (no free growth), `grow` (keep all sums
while the tensor product fits the budget), `paired` (pair vectors by
complementary dominant low-bit residue) — show no measurable difference.

Across 120 matched cells per comparison, every pairwise Bonferroni-corrected
p-value is 1.00, and the z-distributions are *under*-dispersed: 2 cells above
|z| > 1.96 against a chance expectation of 6.0, none above 2.58 against 1.2.
Aggregate differences in the threshold measure are bounded under ~0.04 levels
at 95%.

Under uniform random labels, residue pairing is a relabeling of which vectors
meet, so an identical output distribution is the expected result rather than a
surprising one.

### 2. The time-memory product is not conserved

`c = levels + log2(budget50) - n/4` rises with the level count in every run,
every variant and every n. Representative, n = 28, windowed estimator:

| variant | c at L9 | c at L10 | spread | verdict |
| --- | --- | --- | --- | --- |
| blind | 6.759 | 7.288 | 0.529 | not conserved, z 28.3 |
| grow | 6.742 | 7.258 | 0.516 | not conserved, z 30.6 |

Measured spreads range 0.5 to 2.3 against a known grid bias of 0.086, so the
direction and existence are robust. Memory is worth strictly more than queries:
trading queries for budget costs total work.

### 3. Two correctness requirements of the model

- **Fractional bit accounting must carry.** Computing `t = floor(log2(product /
  budget))` independently per level discards the fractional bit every time.
  Powers of two are the only budgets where that fraction is identically zero,
  so every other budget bleeds 2-3 bits across a run and fails to clear `n`.
- **Levels must be atomic.** Pairs within a level can have different survivor
  counts, hence different products, hence different `t`. Taking the modulus
  from one pair lets the pool go moduli-inconsistent while the code treats it
  as uniform.

## Retired

| Claim | Why it fell |
| --- | --- |
| `queries x budget = 2^(n/4 + 7)`, exact | Artifact of power-of-two quantization; only those budgets solved at all |
| `T x M^2` invariant | Spread improves at one n, worsens at two others |
| `T x M^4.6`, slope 0.78/level | Fitted to grid-biased crossings |
| Memory floor at budget ~13 | Log-differences hold steady rather than decaying; no asymptote |
| Variant difference at p ~ 0.00 | Stale bucketing mask plus non-atomic level |

## Open

Fitting any exponent requires every `(n, levels)` cell measured on a grid fine
enough to pass `strict_crossing` — a two-pass design, coarse scan to locate
`budget50` then a tight window around it at high seeds. Until then the drift is
characterized only by direction and rough magnitude.

Upstream of that: the model's `2^(n/4)` scaling does not match the real sieve's
`2^O(sqrt n)`. Closing that gap means rebuilding phase vectors as genuine
label-set superpositions and validating against published CSIDH-512 figures
(Peikert, eprint 2019/725). Until that is done, no result here transfers.
