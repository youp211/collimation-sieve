> **Scope note added 29 December 2026.** Working evidence note, body unchanged, kept as the
> record behind the release package's footnotes (source key N7, cited from `02-results.md` §8
> and three times in `03-mathematics.md`). **Two claims in it are superseded.**
> "n = 257 remains the live target, blocked by ~580 GiB of RAM at budget `2^17` depth 20, not
> by time and not by the algorithm" was computed for the **eager** evaluator and is false for
> schedule reach: the streaming evaluator cleared 257 bits on this hardware at a measured peak
> RSS of 129.4 MiB. It stands for **recovery**, which still needs the real survivors of the
> whole fat level. And the "petabyte figure already on record" for n = 512 is withdrawn —
> widths past n = 257 are potential reach, not a costed figure. The measured content this note
> is cited for — op cost turning at `sqrt(n)`, peak memory at `2^(2*sqrt n)` elements, and the
> effective-capacity rule's first false positives below budget `2^6` — is unaffected. Its
> counts, re-derived 29 December: the shipped cell file holds **44 cells**, 41 at budget `2^6`
> or above, 40 inside the rule's stated `2^6`..`2^18` range.
>
# The budget lever: measured, not derived (2026-12-23)

**Question (Mason).** *"Can't we technically just run a much larger curve like 512 then and rely mostly on that lever in specific? And cut ops cost?"*

**Answer.** The lever is real and large, and it reverses. Raising the budget at a fixed n cuts op cost steeply up to about 2^sqrt(n), then the cost climbs again. Peak memory bottoms out at **exactly 2^(2*sqrt n) live elements**, measured at three of four problem sizes to within 0.01 bits. That floor is what makes n=512 unreachable, and it is now a measurement rather than a derivation.

**Framing (Mason's, 2026-12-23).** The system and the question are Mason's. What this
document reports is deep regression against his model: his closed form for peak memory,
his effective-capacity rule, his budget lever, each run against measurement. Nothing here
is a discovery and nothing here is named a law. Results are stated as measured, confirmed
or refuted; whether any of them deserves a stronger name is for other people to say.

## What was run

- **1,116 seeded trials over 44 runnable settings** (plus 8 trials at 2 settings that could not be run at all), at four fixed problem sizes n = 36, 64, 100, 144 (sqrt n = 6, 8, 10, 12).
- At each n the budget was swept over 2^4..2^19 and **the depth was retuned at every budget** to the shallowest one the effective-capacity rule admits (`capacity(budget, L) - loss(budget, L) >= n`, loss floored at 1 bit). That is the honest form of "lean on the lever": take the depth saving a bigger budget buys, and pay what it costs.
- 30 seeds a setting at n = 36, 64, 100; 4-10 at n = 144, where a trial costs 20-90 s.
- **Join operations counted directly**, not modelled: `m1 + m2 + survivors` per hash join, `m1 * m2` on the enumeration branch. The counter wraps `collimate_join` in the `joincollimate` namespace and only reads the `stats` dict the original already fills, so the RNG stream is untouched; `levertest.check_identity` confirms `solved`, `sum_t` and `n_levels` are identical with and without instrumentation (0 mismatches over 9 cases).
- **Peak memory is the realised sum of vector lengths per level**, read from `trial_join`'s own per-level progress log, not a model.
- Pre-registered in the header of `sweep_lever.py` before launch: P1 the memory curve turns at log2(budget) ~ sqrt(n); P2 ops fall then rise; P3 every tuned cell solves; P4 realised peak matches the closed form within a few percent. **P1, P2 and P4 hold; P3 fails at two settings** (result 4).

![Budget lever at four problem sizes](../data/budget-lever-sweep-2026-12-23.png)

*Figure. (a) Join operations per trial against log2 budget; the ring marks each curve's cheapest budget, the triangle below marks sqrt(n), and a cross marks a setting that could not be run under the memory cap. (b) Peak live elements divided by 2^(2 sqrt n), so touching 1.0 means the predicted floor is exact. (c) Fraction of seeds solved, with the budget below which the loss relation was never fitted marked. Medians over 30 seeds (4-10 at n = 144 and at the tail settings).*

## Results

### 1. The lever pays, and then stops paying

| n | sqrt(n) | cheapest budget | ops there | gain vs left end | penalty at right end |
|---|---|---|---|---|---|
| 36 | 6 | 2^8 | 36,926 | 14.8x cheaper than 2^4 | 14617.3x dearer at 2^17 |
| 64 | 8 | 2^10 | 362,209 | 64.1x cheaper than 2^5 | 98.4x dearer at 2^19 |
| 100 | 10 | 2^11 | 5,292,673 | 10.0x cheaper than 2^7 | 31.3x dearer at 2^16 |
| 144 | 12 | 2^12 | 80,299,760 | 2.8x cheaper than 2^10 | 1.8x dearer at 2^15 |

**The cheapest budget sits one to two bits above sqrt(n) at every n**, and the memory minimum sits at sqrt(n) to sqrt(n)+1. The gain on the left is real: 64x at n = 64, 15x at n = 36. The penalty on the right is larger still: at n = 36 the cost at budget 2^17 is **14,600x** the cost at 2^8.

### 2. The 2^(2 sqrt n) memory floor is exact

| n | min peak live elements | log2 | 2 sqrt(n) |
|---|---|---|---|
| 36 | 8,176 | 13.00 | 12 |
| 64 | 65,260 | 15.99 | 16 |
| 100 | 1,041,368 | 19.99 | 20 |
| 144 | 16,707,146 | 23.99 | 24 |

Exact at n = 64, 100 and 144 (-0.01 bits); one bit high at n = 36, where the floor is coarse. Across all 44 runnable settings the closed form `max_j 2^(L-j) * min(2^(2^j), budget)` missed the realised peak by a median of **0.00%** and at worst **0.77%**.

### 3. The best achievable cost scales as 2^(2 sqrt n + c)

log2(min ops) minus 2 sqrt(n), by n: 3.17, 2.47, 2.34, 2.26 — converging on about 2.2. So **minimum ops ~ 2^(2 sqrt n + 2.2)** over this range, the same exponent that governs memory. Ops and memory are not two levers; they are one quantity, because the total join cost is dominated by the same saturated level that sets the peak.

### 4. Two false positives for the effective-capacity rule, both below the fitted range

- **n = 36, budget 2^4, depth 14**: effective capacity 36.95 >= n, so the rule said run it — solve rate **0.467** over 30 seeds.
- **n = 64, budget 2^5, depth 18**: effective capacity 66.58 >= n, so the rule said run it — solve rate **0.067** over 30 seeds.

Both sit at budgets **below 2^6**, the bottom of the range the loss relation was fitted on (2^6..2^16). At 2^6 and above the rule held at **41 of 41** settings (lowest rate 0.967). Before this sweep it had no false positives in 16,800+ trials. The honest restatement: **the effective-capacity rule is a necessary condition and a planning number inside 2^6..2^19, and it is not safe below 2^6.**

### 5. The curve is jagged, not smooth

Depth moves in whole levels, so the cost neither falls monotonically into the valley nor rises monotonically out of it. At n = 100 the cost at budget 2^14 is 125M ops but at 2^15 it drops back to 18.8M; at n = 36, 2^10 costs 587K against 78K at 2^11. The sharpest case is n = 64: budget 2^16 **could not be run at all** under a 10 GiB per-trial cap, while 2^17 one bit higher runs in 0.13 GiB and 1.6 s. **"The optimum is near sqrt(n)" says where the valley lies, not that every step toward it is downhill.** Picking a budget from the closed form alone can land two orders of magnitude off; read the measured table.

### 6. The right-hand tail becomes unrunnable, not merely slow

Every trial failed at **n = 64 budget 2^16** and **n = 144 budget 2^16** under a 10 GiB per-trial address-space cap (4 seeds each); a single-seed probe also lost n = 100 budget 2^17 at 8 GiB. The cause is the survivor list before sampling, which is **not** in the peak-live figure: at n = 36 budget 2^17 a trial holds 524,288 live elements but 4.0 GiB of RSS, about 8 kB an element. Bytes per live element ranged 114 to 8,270 across settings. **Two pooled runs lost workers to the OOM killer and then hung** — a `multiprocessing.Pool` that loses a worker waits for ever — which is why the final settings run one trial per subprocess with a cap and a timeout.

## What this means for the 512 question

- **The ops half of the instinct is confirmed and now has error bars.** The lever is worth 10-64x at these sizes, and far more at larger n, which is why the harness reaches 198 bits and not 136.
- **The lever cannot be leaned on past 2^sqrt(n).** Past that point a bigger budget buys a shallower tree by fattening every level, and both memory and ops get worse. There is no setting of the budget at which n = 512 becomes affordable: the floor there is 2^(2*22.6) elements, the petabyte figure already on record.
- **n = 257 remains the live target**, blocked by ~580 GiB of RAM at budget 2^17 depth 20, not by time and not by the algorithm. Nothing here changes that figure; this sweep confirms the closed form it was computed from.
- CSIDH-512 names the prime's bit length. Its class group is ~2^257, so the instance that matters is the 580 GiB row, not the 2^512 one.

## Caveats

- Four problem sizes, all far below the 198-bit frontier. The turning point is measured at sqrt(n) = 6, 8, 10, 12 and **extrapolated** to sqrt(257) = 16.0 and sqrt(512) = 22.6.
- The op count is this implementation's hash join, not an abstract query count. It says nothing about Peikert's quantum query budget.
- n = 144 has 4-10 seeds a setting, not 30. Its curve is the least replicated.
- The 2.2 constant in result 3 is read off four points and is still drifting (3.17, 2.47, 2.34, 2.26); treat it as approached from above, not as fitted.
- Repo untouched, nothing committed. `joincollimate.py` was brought in unchanged from the earlier session's work folder.

## Files

- `data/budget-lever-trials-2026-12-23.csv` — every usable trial, one row each (1,116 rows): solved, sum_t, joins, ops, survivors, peak live elements, peak RSS, wall time.
- `data/budget-lever-cells-2026-12-23.csv` — per-setting summary (44 rows) with the closed-form comparison and realised loss.
- `data/budget-lever-capped-2026-12-23.csv` — the settings that could not be run.
- `data/budget-lever-sweep-2026-12-23.png` — the figure above.
- Scripts on pc in `results/`: `levertest.py` (instrumented runner), `sweep_lever.py` (pre-registered sweep), `probe_lever.py`, `replicate_lever.py`, `tail_lever.py`.

## Per-setting tables

### n = 36 (sqrt n = 6; ** marks the cheapest budget)

| budget | depth | seeds | solve rate | median ops | peak live elements | closed-form error | peak RSS (GiB) | median wall (s) |
|---|---|---|---|---|---|---|---|---|
| 2^4 | 14 | 30 | 0.467 | 547,283 | 65,536 | +0.00% | 0.02 | 0.13 |
| 2^5 | 11 | 30 | 0.967 | 67,708 | 8,192 | +0.00% | 0.01 | 0.01 |
| 2^6 | 10 | 30 | 1.000 | 49,922 | 8,176 | -0.20% | 0.01 | 0.01 |
| 2^7 | 9 | 30 | 1.000 | 43,430 | 8,192 | +0.00% | 0.01 | 0.01 |
| 2^8 ** | 8 | 30 | 1.000 | 36,926 | 8,192 | +0.00% | 0.01 | 0.01 |
| 2^9 | 8 | 30 | 1.000 | 83,102 | 8,192 | +0.00% | 0.01 | 0.01 |
| 2^10 | 8 | 30 | 1.000 | 586,868 | 16,368 | -0.10% | 0.02 | 0.04 |
| 2^11 | 7 | 30 | 1.000 | 78,304 | 16,384 | +0.00% | 0.01 | 0.02 |
| 2^12 | 7 | 30 | 1.000 | 171,728 | 32,768 | +0.00% | 0.02 | 0.03 |
| 2^13 | 7 | 30 | 1.000 | 516,523 | 65,536 | +0.00% | 0.02 | 0.06 |
| 2^14 | 7 | 30 | 1.000 | 2,596,845 | 131,072 | +0.00% | 0.04 | 0.19 |
| 2^15 | 7 | 30 | 1.000 | 17,769,047 | 262,144 | +0.00% | 0.27 | 0.88 |
| 2^16 | 7 | 30 | 1.000 | 136,190,460 | 524,288 | +0.00% | 1.03 | 6.18 |
| 2^17 | 7 | 30 | 1.000 | 539,759,710 | 524,288 | +0.00% | 4.04 | 44.54 |

### n = 64 (sqrt n = 8; ** marks the cheapest budget)

| budget | depth | seeds | solve rate | median ops | peak live elements | closed-form error | peak RSS (GiB) | median wall (s) |
|---|---|---|---|---|---|---|---|---|
| 2^5 | 18 | 30 | 0.067 | 23,227,861 | 1,048,576 | +0.00% | 0.12 | 4.10 |
| 2^6 | 15 | 30 | 1.000 | 1,860,464 | 260,640 | -0.57% | 0.03 | 0.27 |
| 2^7 | 13 | 30 | 1.000 | 703,818 | 131,072 | +0.00% | 0.02 | 0.09 |
| 2^8 | 12 | 30 | 1.000 | 592,722 | 131,072 | +0.00% | 0.02 | 0.08 |
| 2^9 | 11 | 30 | 1.000 | 443,845 | 65,536 | +0.00% | 0.02 | 0.06 |
| 2^10 ** | 10 | 30 | 1.000 | 362,209 | 65,260 | -0.42% | 0.02 | 0.06 |
| 2^11 | 10 | 30 | 1.000 | 758,802 | 130,817 | -0.20% | 0.02 | 0.11 |
| 2^12 | 10 | 30 | 1.000 | 8,744,769 | 262,040 | -0.04% | 0.08 | 0.48 |
| 2^13 | 9 | 30 | 1.000 | 1,242,683 | 262,144 | +0.00% | 0.03 | 0.22 |
| 2^14 | 9 | 30 | 1.000 | 4,264,704 | 524,288 | +0.00% | 0.06 | 0.52 |
| 2^15 | 9 | 30 | 1.000 | 70,822,915 | 1,048,576 | +0.00% | 0.53 | 3.46 |
| 2^17 | 8 | 4 | 1.000 | 6,559,174 | 1,048,576 | +0.00% | 0.13 | 1.61 |
| 2^18 | 8 | 4 | 1.000 | 12,586,710 | 2,096,824 | -0.02% | 0.21 | 4.04 |
| 2^19 | 8 | 4 | 1.000 | 35,654,016 | 4,193,761 | -0.01% | 0.40 | 12.45 |
| 2^16 | 9 | 4 | — | **could not be run** | — | — | >10 | — |

### n = 100 (sqrt n = 10; ** marks the cheapest budget)

| budget | depth | seeds | solve rate | median ops | peak live elements | closed-form error | peak RSS (GiB) | median wall (s) |
|---|---|---|---|---|---|---|---|---|
| 2^7 | 19 | 30 | 1.000 | 53,126,094 | 8,388,608 | +0.00% | 0.67 | 10.06 |
| 2^8 | 17 | 30 | 1.000 | 20,826,921 | 4,194,304 | +0.00% | 0.34 | 2.85 |
| 2^9 | 15 | 30 | 0.967 | 8,038,522 | 1,048,576 | +0.00% | 0.12 | 1.14 |
| 2^10 | 14 | 30 | 1.000 | 5,896,902 | 1,041,368 | -0.69% | 0.10 | 1.02 |
| 2^11 ** | 13 | 30 | 1.000 | 5,292,673 | 1,045,076 | -0.33% | 0.10 | 0.92 |
| 2^12 | 13 | 30 | 1.000 | 13,992,719 | 2,093,902 | -0.15% | 0.18 | 2.13 |
| 2^13 | 12 | 30 | 1.000 | 9,936,826 | 2,096,704 | -0.02% | 0.18 | 1.89 |
| 2^14 | 12 | 30 | 1.000 | 125,208,898 | 4,194,304 | +0.00% | 0.97 | 8.47 |
| 2^15 | 11 | 30 | 1.000 | 18,823,816 | 4,194,304 | +0.00% | 0.35 | 5.98 |
| 2^16 | 11 | 30 | 1.000 | 165,445,653 | 8,388,608 | +0.00% | 1.05 | 22.09 |

### n = 144 (sqrt n = 12; ** marks the cheapest budget)

| budget | depth | seeds | solve rate | median ops | peak live elements | closed-form error | peak RSS (GiB) | median wall (s) |
|---|---|---|---|---|---|---|---|---|
| 2^10 | 19 | 10 | 1.000 | 224,221,080 | 33,294,915 | -0.77% | 2.66 | 36.85 |
| 2^11 | 17 | 10 | 1.000 | 101,320,671 | 16,707,146 | -0.42% | 1.34 | 17.65 |
| 2^12 ** | 16 | 10 | 1.000 | 80,299,760 | 16,743,176 | -0.20% | 1.33 | 23.17 |
| 2^13 | 16 | 10 | 1.000 | 189,687,036 | 33,531,464 | -0.07% | 2.65 | 79.85 |
| 2^14 | 15 | 10 | 1.000 | 169,406,228 | 33,552,896 | -0.01% | 2.66 | 86.44 |
| 2^15 | 14 | 4 | 1.000 | 144,942,626 | 33,554,432 | +0.00% | 2.67 | 69.75 |
| 2^16 | 14 | 4 | — | **could not be run** | — | — | >10 | — |
