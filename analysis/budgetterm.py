#!/usr/bin/env python3
"""Budgets 18, 22 and 26 all have floor(log2 b) = 4, so the previous test
never exercised the budget term at all -- it only tested n-dependence.

This tests budgets whose floor(log2 b) is 5 and 6. If the log scale is real,
L_min must step DOWN as bits-per-level steps up.
"""
import math, os, sys
from multiprocessing import Pool, cpu_count
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from querylaw import trial

NS, BUDGETS, SEEDS = (20, 28, 36), (26, 36, 48, 70), 30
GROWTH = {"greedy": 2, "deferred": 3}

def pred(m, n, b):
    return -(-n // int(math.log2(b))) + GROWTH[m]

if __name__ == "__main__":
    cells = [(m, n, b) for m in ("greedy", "deferred") for n in NS for b in BUDGETS]
    jobs = [(m, n, b, L, 200_000 + s) for (m, n, b) in cells
            for L in (pred(m, n, b) - 1, pred(m, n, b)) for s in range(SEEDS)]
    print(f"{len(jobs)} trials on {cpu_count()} cores", flush=True)
    with Pool(cpu_count()) as p:
        res = p.map(trial, jobs, chunksize=1)
    mx = {}
    for mode, n, b, L, st, pos in res:
        k = (mode, n, b, L)
        mx[k] = max(mx.get(k, 0), st)

    print(f"\n{'mode':>10}{'b':>4}{'bits/lvl':>9}{'n':>5}{'pred L':>8}"
          f"{'at L-1':>8}{'at L':>7}{'verdict':>9}")
    hit = tot = 0
    for m, n, b in cells:
        p_ = pred(m, n, b)
        below, at = mx[(m, n, b, p_-1)], mx[(m, n, b, p_)]
        ok = below < n <= at
        hit += ok; tot += 1
        print(f"{m:>10}{b:>4}{int(math.log2(b)):>9}{n:>5}{p_:>8}"
              f"{below:>8}{at:>7}{('HIT' if ok else 'MISS'):>9}")
    print(f"\n  {hit} of {tot}")
    for m in ("greedy", "deferred"):
        sub = [(n, b) for (mm, n, b) in cells if mm == m
               and mx[(m,n,b,pred(m,n,b)-1)] < n <= mx[(m,n,b,pred(m,n,b))]]
        print(f"  {m:<9} {len(sub)} of {len(NS)*len(BUDGETS)}")
