#!/usr/bin/env python3
"""L_min is an integer count of levels and bits per level is an integer, so
the closed form should be a ceiling, not a continuous fit:

    L_min = ceil(n / floor(log2 budget)) + growth     [zero free parameters]

growth = the (0,0) prefix: 2 for greedy, 3 for deferred.

L_min == pred iff max sum(t) reaches n at pred and fails at pred-1, so only
those two levels need testing per cell.
"""
import math, os, sys
from multiprocessing import Pool, cpu_count
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from querylaw import trial

NS, BUDGETS, SEEDS = (16, 20, 24, 28, 32, 36), (18, 22, 26), 40
GROWTH = {"greedy": 2, "deferred": 3}

def pred(m, n, b):
    return -(-n // int(math.log2(b))) + GROWTH[m]

if __name__ == "__main__":
    cells = [(m, n, b) for m in ("greedy", "deferred") for n in NS for b in BUDGETS]
    jobs = [(m, n, b, L, 300_000 + s) for (m, n, b) in cells
            for L in (pred(m, n, b) - 1, pred(m, n, b)) for s in range(SEEDS)]
    print(f"{len(jobs)} trials on {cpu_count()} cores", flush=True)
    with Pool(cpu_count()) as p:
        res = p.map(trial, jobs, chunksize=16)
    mx = {}
    for mode, n, b, L, st, pos in res:
        k = (mode, n, b, L)
        mx[k] = max(mx.get(k, 0), st)

    print(f"\n{'mode':>10}{'b':>4}{'bits/lvl':>9}{'n':>5}{'pred L':>8}"
          f"{'at L-1':>8}{'at L':>7}{'need':>6}{'verdict':>9}")
    hit = tot = 0
    for m, n, b in cells:
        p_ = pred(m, n, b)
        below, at = mx[(m, n, b, p_ - 1)], mx[(m, n, b, p_)]
        ok = below < n <= at
        hit += ok; tot += 1
        print(f"{m:>10}{b:>4}{int(math.log2(b)):>9}{n:>5}{p_:>8}"
              f"{below:>8}{at:>7}{n:>6}{('HIT' if ok else 'MISS'):>9}")
    print(f"\n  {hit} of {tot} exact, zero free parameters")
    bad = [(m, n, b) for m, n, b in cells
           if not (mx[(m, n, b, pred(m,n,b)-1)] < n <= mx[(m, n, b, pred(m,n,b))])]
    if bad:
        from collections import Counter
        print(f"  misses by budget: {dict(Counter(b for _,_,b in bad))}")
        print(f"  misses by mode:   {dict(Counter(m for m,_,_ in bad))}")
        print(f"  misses: {bad}")
