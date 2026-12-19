#!/usr/bin/env python3
"""Turn the fit into a prediction: the n<=28 fits are frozen, applied to
n=32 and n=36, and checked. Predictions are printed BEFORE the result.
"""
import os, random, sys
from multiprocessing import Pool, cpu_count
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from deferred import collimate, level_t
from querylaw import trial

FITS = {("greedy", 22): (3.48, 1.19), ("greedy", 26): (3.61, 1.41),
        ("deferred", 22): (3.47, 2.15), ("deferred", 26): (3.49, 2.20)}
NS, LS, SEEDS = (32, 36), range(9, 14), 50

if __name__ == "__main__":
    print("PREDICTIONS, fixed from the n<=28 fits")
    print(f"{'mode':>10}{'budget':>8}{'n':>5}{'pred L':>9}{'rounds to':>11}")
    for (m, b), (tb, c) in sorted(FITS.items()):
        for n in NS:
            p = n/tb + c
            print(f"{m:>10}{b:>8}{n:>5}{p:>9.2f}{round(p):>11}")

    jobs = [(m, n, b, L, 600_000 + s) for (m, b) in FITS
            for n in NS for L in LS for s in range(SEEDS)]
    print(f"\n{len(jobs)} trials...", flush=True)
    with Pool(cpu_count()) as p:
        res = p.map(trial, jobs, chunksize=16)
    mx = {}
    for mode, n, b, L, st, pos in res:
        k = (mode, n, b, L)
        mx[k] = max(mx.get(k, 0), st)

    print(f"\n{'mode':>10}{'budget':>8}{'n':>5}{'pred':>7}{'actual':>8}"
          f"{'Q_min':>8}{'verdict':>10}")
    hit = tot = 0
    for (m, b), (tb, c) in sorted(FITS.items()):
        for n in NS:
            p = n/tb + c
            lm = next((L for L in LS if mx[(m, n, b, L)] >= n), None)
            tot += 1
            if lm is None:
                print(f"{m:>10}{b:>8}{n:>5}{round(p):>7}{'>13':>8}{'-':>8}"
                      f"{'OUT OF RANGE':>10}")
                continue
            ok = lm == round(p)
            hit += ok
            print(f"{m:>10}{b:>8}{n:>5}{round(p):>7}{lm:>8}{1<<lm:>8}"
                  f"{('HIT' if ok else 'MISS'):>10}")
    print(f"\n  {hit} of {tot} exact hits on frozen predictions")
