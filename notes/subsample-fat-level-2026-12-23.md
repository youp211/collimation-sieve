> **Scope note added 29 December 2026.** Working evidence note, body unchanged. **The
> "4.5 PiB fat level" figure below is withdrawn as a figure**: the release package states
> widths past n = 257 as potential reach and quotes no memory cost for them. The measured
> content of this note — that cutting the fat level's count by a fraction `f` costs about
> `r*log2(1/f)` bits at that level, so `f = 0.5` needs spare >= 4 and `f = 0.25` needs >= 6 —
> is unaffected and is what `writeups/release/02-results.md` §6.1 cites it for.

# Subsampling the fattest memory level — measured (2026-12-23)

Mason asked to test his idea: "skip the biggest memory gate for 512 based on
pattern guesses and then merge the survivors at a feasible end but with seeds."
This is the measured answer, run on the untouched repo harness (work-folder
`repo/src/joincollimate.py`, mask rule, arity 2, greedy carry). Nothing
committed. Data: `data/subsample-fat-level-2026-12-23.csv`; pc
`results/out/subsample-fat-level-2026-12-23.csv`.

Framing (Mason's, standing): this is his idea and his system; our work is deep
regression realizing its potential. Reported as measured, not discovered, and
not called a law.

## The idea splits in two

1. **"Pattern-guess the survivors at the fat level."** Not testable and cannot
   work: what the model makes predictable about a level is *how many* survivors
   there are (capacity / loss relation), never *which* ones — the survivor
   values are pseudorandom sums, and guessing them is the hidden-shift search
   itself. So there is no pattern to read off.
2. **"Subsample the fat level, recover with seeds."** Testable, and tested
   below. The real question: does keeping only a fraction of each survivor list
   at the fattest level save memory that reseeding can buy back?

## Method

`trial_join_thinned`: run the real `trial_join`, and after the merge that
produces the level with the most live elements (the peak-memory level), keep a
seeded random fraction `f` of each node's survivor list (order preserved), then
let the harness continue untouched. `f = 1.0` is an exact no-op — verified
byte-identical to `trial_join` (same solved, same sum_t). Thinning uses a
separate seeded RNG so the collimation RNG stream is unchanged; the divergence
after thinning is the genuine downstream effect, not stream drift.

Solve rate over seeds at two cells, thinning only the fattest level.

## Result — it is a hard step, and spare pays for it, not seeds

budget 2^8, L=9, capacity 48, fat level 2 (200 seeds):

| n (spare) | f=1.00 | f=0.75 | f=0.50 | f=0.25 |
|-----------|--------|--------|--------|--------|
| 46 (+2)   | 0.960  | 0.740  | 0.000  | 0.000  |
| 44 (+4)   | 1.000  | 1.000  | 0.995  | 0.000  |
| 42 (+6)   | 1.000  | 1.000  | 1.000  | 0.995  |
| 38 (+10)  | 1.000  | 1.000  | 1.000  | 1.000  |

budget 2^10, L=9, capacity 56, fat level 3 (150 seeds):

| n (spare) | f=1.00 | f=0.50 | f=0.25 | f=0.10 |
|-----------|--------|--------|--------|--------|
| 54 (+2)   | 1.000  | 0.000  | 0.000  | 0.000  |
| 52 (+4)   | 1.000  | 1.000  | 0.000  | 0.000  |
| 50 (+6)   | 1.000  | 1.000  | 1.000  | 0.000  |
| 46 (+10)  | 1.000  | 1.000  | 1.000  | 1.000  |

Two facts, both clean:

- **Seeds never recover a thinned level.** Where thinning kills it, it is
  0/200 (and 0/150) — a hard step from 1.000 to 0.000, never a graded "a few
  seeds squeak through." So running more seeds buys nothing; the loss is in the
  schedule, not the luck.
- **Spare does recover it, at ~2·log2(1/f) bits of capacity.** f=0.5 (−1 bit of
  log2 length) costs ~3 bits of capacity (dies at +2, lives at +4); f=0.25
  (−2) costs ~5 bits; f=0.1 (−3.3) costs ~7-8 bits. The second budget
  reproduces the same ladder.

## Mechanism

`level_t` clears about `2·log2(min_len) − log2(budget)` bits per level. Cutting
the fat level's lengths by factor f cuts log2(len) by log2(1/f); because two
shortened operands meet at the next merge, ~2·log2(1/f) bits of total capacity
are lost, and that shortfall cascades down every remaining level. A thinned
schedule is simply a lower-capacity schedule — reseeding re-rolls the same
lower capacity.

## What it means for n=512

Subsampling the fat level is real, but it does not trade memory for seeds; it
trades memory for capacity (spare). You pay back the thinning with a deeper tree
or a bigger budget — which re-inflates the very memory you were trying to save,
the budget lever that already turns at √n (see
`budget-lever-and-memory-floor.md`, `budget-lever-measured.md`). The cheapest
512 setting (budget 2^22, depth 28) sits at ~2.8 bits of loss against 512, i.e.
almost no spare, so there is no capacity to spend on thinning. **The subsampling
route to dodging the 4.5 PiB fat level is closed by measurement, consistent with
the lever finding.** 512 remains a storage problem.

## Caveats

- Two small cells (capacity 48 and 56), L=9; the ladder is clean and consistent
  across both budgets, but it is not swept across depths or at large n.
- "Thinning" here is uniform random subsampling of each node's survivor list.
  A non-uniform or structure-aware keep-rule was not tested — but §1 above is
  why value-based selection can't help: there is no readable structure to keep.
