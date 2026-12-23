#!/usr/bin/env python3
"""Estimate feasibility from the DEFICIT tail, not the sample maximum.

sum(t) can never exceed n, so the sample max estimates a supremum: biased low,
converging slowly from below, with no stopping rule. "More seeds" is not a
method.

d = n - sum(t) is bounded below at 0, and solving means d = 0. The counts at
small d are cheap to observe and the tail can be extrapolated inward.

CALIBRATION RECORD -- read before using any number from this file.

  n=36 L=12 b=18   estimated 2.7e-02   truth 1.56e-02    1.7x high    PASS
  n=32 L=8  b=64   estimated 4.0e-02   truth <7.5e-04   >53x high    FAIL

The second cell had 0 solves in 4,000 brute-force trials and the estimator
claimed "25 seeds for a success". The difference between the two: cell A had
d=1 observed, cell B's lowest deficit was 2, so its extrapolation had to cross
two steps from an innermost ratio of 1.14x -- a nearly flat tail, which reads
as reachable when in fact there is a hard edge above 0.

So EXTRAPOLATION IS GATED to the case where d=1 is observed, which is close to
the case where you did not need it. With a lowest deficit of 2 or more this
refuses and reports the rule-of-three bound instead. That bound needs no model,
no fitted constant and no assumption about tail shape, and it states the claim
we are actually entitled to: not demonstrated above this level.

  python3 deficit.py --n 36 --levels 12 --budget 18 --seeds 32
"""
import argparse, os, sys, time
from collections import Counter
from multiprocessing import Pool, cpu_count
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from sieve_modes import trial

ACCEL = 2.9   # extra decay per step toward 0, beyond the innermost ratio

def one(a):
    """One trial's sum(t), packed for Pool.map.

    The large seed base keeps this run's seeds disjoint from the other
    sweeps', so no cell reuses another's trials.
    """
    n, b, L, s = a
    return trial(("mask", "deferred", 2, n, b, L, 14_000_000+s))["sum_t"]

def estimate(counts, seeds):
    """-> (p0, lo, r_inner, note) or (None, lo, None, why)

    `counts` maps the deficit d = n - sum(t) to how many trials landed on
    it. Four cases in order: no data; the deficit 0 was observed, so the
    rate needs no model at all; the smallest observed deficit is above 1,
    which is refused per the calibration record above; otherwise
    extrapolate one step inward from the innermost ratio.

    Note the scope of the refusal: it reads the observed deficits only.
    It does not consult the capacity closed form, so a cell whose depth
    cannot clear n is not refused here on that ground.
    """
    ks = sorted(k for k in counts if counts[k] > 0)
    if not ks: return None, None, None, "no data"
    lo = ks[0]
    if lo == 0:
        return counts[0]/seeds, 0, None, "observed directly"
    if lo > 1:
        return (None, lo, None,
                f"REFUSED: lowest deficit is {lo}, not 1. Extrapolating {lo} "
                f"steps from a possibly flat tail over-predicted by >53x on "
                f"n=32 L=8 b=64, whose true rate was zero. Use the rule-of-"
                f"three bound below, or spend the compute.")
    if counts.get(lo+1, 0) == 0:
        return None, lo, None, f"no count at d={lo+1}; cannot gauge the decay"
    # The decay toward 0 is steeper than the innermost observed ratio, so
    # ACCEL steepens it. Both are empirical: the result is an order of
    # magnitude, which is why the caller prints it as one.
    r = counts[lo+1]/counts[lo]
    if r <= 0: return None, lo, r, "degenerate ratio"
    p0 = (counts[lo]/seeds) / ((r*ACCEL) ** lo)
    return p0, lo, r, f"extrapolated {lo} step(s) inward"

def main():
    """Command line: run the seeds, tabulate the deficit tail, then report
    either the observed rate or the bound the refusal falls back to.

    Returns 0 only when the cell solved directly; any extrapolation or
    bound returns 1, so a caller cannot mistake either for a measured
    rate.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--levels", type=int, required=True)
    ap.add_argument("--budget", type=int, default=64)
    ap.add_argument("--seeds", type=int, default=200)
    a = ap.parse_args()
    t0 = time.time()
    with Pool(cpu_count()) as p:
        sums = p.map(one, [(a.n, a.budget, a.levels, s) for s in range(a.seeds)],
                     chunksize=1)
    c = Counter(a.n - s for s in sums)
    print(f"n={a.n} L={a.levels} budget={a.budget} seeds={a.seeds}  "
          f"({time.time()-t0:.0f}s)\n  {'deficit':>8}{'count':>7}{'rate':>9}")
    for k in sorted(c)[:9]:
        print(f"  {k:>8}{c[k]:>7}{c[k]/a.seeds:>9.4f}")
    p0, lo, r, note = estimate(c, a.seeds)
    print()
    if p0 is not None and lo == 0:
        print(f"  SOLVED DIRECTLY: {c[0]} of {a.seeds}, rate {p0:.4f}")
        return 0
    print(f"  lowest observed deficit  {lo}  ({c[lo]} of {a.seeds})")
    if p0 is None:
        print(f"  cannot extrapolate: {note}")
    else:
        print(f"  innermost ratio d{lo+1}/d{lo}   {r:.2f}x, accel {ACCEL}x per step")
        print(f"  P(d=0) ~ {p0:.2e}   ({note}; order of magnitude only)")
        print(f"  seeds for ~1 success     {int(1/p0):,}" if p0 > 0 else "")
    print(f"  rule of three: 0 of {a.seeds} bounds the true rate under "
          f"{3/a.seeds:.5f} at 95%")
    return 1

if __name__ == "__main__":
    sys.exit(main())
