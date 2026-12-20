#!/usr/bin/env python3
"""Re-measure scale-curve cells at a stated sensitivity, and record it.

FINDINGS 19 built the curve from `scalecurve.py`, which declares L_min as the
first depth at which ANY of 64 seeds solves. 64 seeds cannot see a rate below
roughly 3/64 = 4.7e-2; a cell solving at 1e-2 goes undetected with probability
0.99^64 = 0.53. The n=72 L=16 cell solves at about 1e-2, so the curve's
sensitivity sits right on top of the rates that decide it.

This re-measures a named cell at a stated seed count and writes the seed count
with the result, so no later reader has to reconstruct the sensitivity. Every
row carries its own bound.

  python3 sensitivity.py --cells 32:8,48:11 --seeds 20000
  python3 sensitivity.py --cells 56:12 --seeds 5000 --out results/sens.csv

Columns: n, budget, levels, seeds, solves, rate, bound95, best_sum_t, secs.
`bound95` is the rule-of-three bound when solves == 0, else blank.
"""
import argparse, csv, os, sys, time
from multiprocessing import Pool, cpu_count
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from sieve_modes import trial

FIELDS = ["n", "budget", "levels", "seeds", "base", "solves", "rate",
          "bound95", "best_sum_t", "secs"]


def job(a):
    n, b, L, s = a
    r = trial(("mask", "deferred", 2, n, b, L, s))
    return r["solved"], r["sum_t"]


def measure(n, b, L, seeds, procs, base=200_000_000):
    t0 = time.time()
    with Pool(procs) as p:
        res = p.map(job, [(n, b, L, base + s) for s in range(seeds)],
                    chunksize=64)
    solves = sum(x[0] for x in res)
    best = max(x[1] for x in res)
    return solves, best, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", required=True,
                    help="comma-separated n:levels, e.g. 32:8,48:11")
    ap.add_argument("--seeds", type=int, default=20000)
    ap.add_argument("--budget", type=int, default=64)
    ap.add_argument("--procs", type=int, default=0)
    ap.add_argument("--base", type=int, default=200_000_000,
                    help="seed base; 11000000 replays scalecurve.py's window")
    ap.add_argument("--out", default="results/sensitivity.csv")
    a = ap.parse_args()
    procs = a.procs or cpu_count()
    cells = [tuple(int(x) for x in c.split(":")) for c in a.cells.split(",")]
    out = os.path.join(HERE, "..", a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if not os.path.exists(out):
        with open(out, "w", newline="") as f:
            csv.writer(f).writerow(FIELDS)
    print(f"budget={a.budget} seeds={a.seeds} procs={procs} -> {a.out}\n")
    print(f"  {'cell':>12}{'solves':>8}{'rate':>11}{'bound95':>11}"
          f"{'best':>7}{'secs':>8}")
    for (n, L) in cells:
        solves, best, secs = measure(n, a.budget, L, a.seeds, procs, a.base)
        rate = solves / a.seeds
        bound = "" if solves else f"{3.0/a.seeds:.2e}"
        with open(out, "a", newline="") as f:
            csv.writer(f).writerow([n, a.budget, L, a.seeds, a.base, solves,
                                    f"{rate:.6f}", bound, best, f"{secs:.1f}"])
        print(f"  n={n:>2} L={L:>2}{solves:>8}{rate:>11.6f}{bound:>11}"
              f"{best:>7}{secs:>8.1f}", flush=True)
    print(f"\n  rows appended to {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
