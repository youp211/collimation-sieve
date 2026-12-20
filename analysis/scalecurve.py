#!/usr/bin/env python3
"""L_min versus n at a FIXED budget, out to large n. Resumable.

Budget 64 -> floor(log2 64) = 6 bits per level, so n=78 lands near L=16
(~65k leaves) instead of the L=23 that budget 18 would need.

Appends to analysis/scalecurve.csv and skips n values already recorded, so it
can be called repeatedly until the sweep finishes.

  python3 scalecurve.py --upto 48
"""
import argparse, csv, math, os, sys, time
from multiprocessing import Pool, cpu_count
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from sieve_modes import trial

BUDGET, TPL, SEEDS = 64, 6, 64
OUT = os.path.join(HERE, "scalecurve.csv")
NS = [16, 24, 32, 40, 48, 56, 64, 72, 78]

def ceiling(a):
    n, L, s = a
    return trial(("mask", "deferred", 2, n, BUDGET, L, 11_000_000+s))["sum_t"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--upto", type=int, default=78)
    ap.add_argument("--seeds", type=int, default=SEEDS)
    a = ap.parse_args()

    done = {}
    if os.path.exists(OUT):
        for r in csv.DictReader(open(OUT)):
            done[int(r["n"])] = r
    else:
        with open(OUT, "w", newline="") as f:
            csv.writer(f).writerow(["n", "budget", "seeds", "L_min",
                                    "ceiling_at_Lmin", "secs"])

    print(f"budget={BUDGET} bits/level={TPL} seeds={a.seeds}  "
          f"already done: {sorted(done)}", flush=True)
    print(f"{'n':>4}{'L':>4}{'ceiling':>9}{'need':>6}{'L_min':>7}{'secs':>8}",
          flush=True)
    for n in NS:
        if n > a.upto: break
        if n in done:
            d = done[n]
            print(f"{n:>4}{'':>4}{d['ceiling_at_Lmin']:>9}{n:>6}"
                  f"{d['L_min']:>7}{'cached':>8}", flush=True)
            continue
        t0 = time.time(); L = max(1, -(-n // TPL) - 1); found = None
        while L <= -(-n // TPL) + 8:
            with Pool(cpu_count()) as p:
                vals = p.map(ceiling, [(n, L, s) for s in range(a.seeds)],
                             chunksize=2)
            c = max(vals)
            print(f"{n:>4}{L:>4}{c:>9}{n:>6}{'':>7}{time.time()-t0:>8.1f}",
                  flush=True)
            if c >= n: found = (L, c); break
            L += 1
        secs = time.time() - t0
        if found:
            with open(OUT, "a", newline="") as f:
                csv.writer(f).writerow([n, BUDGET, a.seeds, found[0], found[1],
                                        f"{secs:.1f}"])
            print(f"{n:>4}{'':>4}{'':>9}{'':>6}{found[0]:>7}{secs:>8.1f}  <= recorded",
                  flush=True)
        else:
            print(f"{n:>4}  no L_min within the search window", flush=True)

if __name__ == "__main__":
    main()
