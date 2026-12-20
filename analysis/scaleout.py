#!/usr/bin/env python3
"""Does the straight line continue? Extends n past the measured window.

Arity 2, mask, deferred, budget 18 -- the cell the closed form was fitted on.
For each n, check the ceiling at the predicted L and one below, so L_min is
bracketed rather than searched. Prints each n as it finishes.
"""
import math, os, sys, time
from multiprocessing import Pool, cpu_count
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from sieve_modes import trial

BUDGET, SEEDS, TPL, GROWTH = 18, 8, 4, 3

def ceiling(a):
    n, L = a
    return max(trial(("mask", "deferred", 2, n, BUDGET, L, 8_000_000+s))["sum_t"]
               for s in range(SEEDS))

if __name__ == "__main__":
    print(f"{'n':>4}{'pred L':>8}{'below':>7}{'at':>5}{'need':>6}{'L_min':>7}"
          f"{'log2 Q':>9}{'resid':>8}{'secs':>7}", flush=True)
    for n in (16, 20, 24, 28, 32, 36, 40, 44, 48):
        pred = -(-n // TPL) + GROWTH
        t0 = time.time()
        with Pool(min(cpu_count(), 2)) as p:
            below, at = p.map(ceiling, [(n, pred-1), (n, pred)])
        Lm = pred-1 if below >= n else (pred if at >= n else None)
        q = Lm if Lm else None          # arity 2 -> log2 Q = L
        resid = (Lm - (n/TPL + GROWTH)) if Lm else None
        print(f"{n:>4}{pred:>8}{below:>7}{at:>5}{n:>6}"
              f"{(Lm if Lm else '--'):>7}{(q if q else '--'):>9}"
              f"{(f'{resid:+.2f}' if resid is not None else '--'):>8}"
              f"{time.time()-t0:>7.1f}", flush=True)
