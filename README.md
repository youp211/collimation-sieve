# collimation-sieve

**Scope, first: this is not a faithful model of Kuperberg's collimation sieve.**
It scales as roughly `2^(n/4)`; the real sieve is subexponential in `sqrt(n)`.
Those are different scaling laws, so this simulates the *shape* of a
collimation-style search, not the algorithm it is named after. Nothing measured
here is evidence about collimation sieves, CSIDH, or isogeny-based
cryptography. It is a learning artifact plus a reusable measurement harness.

## What is here

| Path | What it is |
| --- | --- |
| `src/csieve2.py` | Minimal simulator. Phase vectors as label sets, collimation by measured low-bit bucket, carried fractional bit accounting. |
| `src/sweep3.py` | Parameter sweep. Multiprocess, resumable, atomic levels. Policy variants plug in as schedule functions. |
| `analysis/analyze.py` | Variant comparison with Bonferroni correction and dispersion checks; interpolated 50% crossings on both axes. |
| `analysis/fitlib.py` | Crossing estimators. `strict_crossing` refuses an inadequate grid rather than returning a biased number. |
| `analysis/gridtest.py` | Grid-sensitivity harness: same seeds, two budget grids, measures the disagreement. |
| `analysis/lawfit.py` | Candidate-law fitting against measured crossings. |

See `FINDINGS.md` for results and `CHANGELOG.md` for the defect history, which
is the part that makes the rest legible.

## Reproducing

```bash
python3 src/sweep3.py --out results.csv --variants blind,grow,paired \
  --seeds 300 --ns 24,28,32 --levels 8,9,10,11 \
  --budgets 12,16,20,24,28,32,40,48,64,80

python3 analysis/analyze.py results.csv
```

Resumable: re-run the identical command and it skips rows already in the CSV.
`--max-ops` guards against configs that would wedge a core.

Grid-sensitivity check, which any crossing estimate should pass before it is
quoted:

```bash
python3 src/sweep3.py --out gA.csv --variants blind --seeds 600 \
  --ns 28 --levels 10 --budgets 12,16,20,24,28,32
python3 src/sweep3.py --out gB.csv --variants blind --seeds 600 \
  --ns 28 --levels 10 --budgets 16,17,18,19,20,21,22
python3 analysis/gridtest.py gA.csv gB.csv
```

## The one methodological lesson

The solve-rate curve is monotone in budget but **not logistic** in
`log2(budget)`: measured local slopes of `logit(rate)` run 21 -> 4 -> 10 across
a single transition. Any straight-line fit across a wide span is therefore
misspecified and grid-biased. Using *more* points makes it worse, not better.
Local interpolation between an adjacent straddling pair on a fine grid is the
only estimator here that agrees with itself across grids.

Python 3.9+, standard library only.
