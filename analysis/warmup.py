#!/usr/bin/env python3
"""The (0,0) prefix is NOT waste -- it is list growth. Collimation cannot
start until lists reach budget size, and lists start at 2.

So the real question is a trade: queries can buy MORE LEAVES (more levels) or
LONGER LEAVES (fewer growth levels, fewer levels overall). Total queries are
held fixed; only the split changes. A leaf of k labels costs k/2 queries.

  k=2  -> 256 leaves, 8 levels    (the current design)
  k=4  -> 128 leaves, 7 levels
  k=8  ->  64 leaves, 6 levels
  k=16 ->  32 leaves, 5 levels

Reports max achievable sum(t), which the mechanism test showed decides
feasibility outright.
"""
import os, random, sys
from multiprocessing import Pool, cpu_count
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from deferred import collimate, level_t

QUERIES = 256

def trial(args):
    mode, n, budget, k, seed = args
    leaves = QUERIES // (k // 2)
    rng = random.Random(seed)
    M, carry, ts = 1 << n, 0.0, []
    pool = [[0] + [rng.randrange(M) for _ in range(k - 1)] for _ in range(leaves)]
    while len(pool) > 1 and M > 1:
        t, carry = level_t(pool, M, budget, carry, mode)
        ts.append(t)
        out, nM = [], M
        for i in range(0, len(pool) - 1, 2):
            v, nM = collimate(pool[i], pool[i + 1], M, budget, rng, t)
            out.append(v)
        pool, M = out, nM
    return mode, budget, k, int(M == 1), sum(ts), tuple(ts)

if __name__ == "__main__":
    SEEDS = 300
    for n in (20, 24, 28):
        print(f"\n=== n={n}, {QUERIES} queries held fixed (need sum(t)={n}) ===")
        print(f"{'k':>4}{'leaves':>8}{'mode':>10}{'budget':>8}{'solve':>7}"
              f"{'max sum t':>11}{'feasible':>10}   {'example':<30}")
        for k in (2, 4, 8, 16):
            jobs = [(m, n, b, k, 700_000 + s)
                    for m in ("greedy", "deferred")
                    for b in (18, 22, 26) for s in range(SEEDS)]
            with Pool(cpu_count()) as p:
                res = p.map(trial, jobs, chunksize=32)
            agg = {}
            for mode, b, kk, solved, st, ts in res:
                d = agg.setdefault((mode, b), {"n": 0, "s": 0, "mx": 0, "ex": None})
                d["n"] += 1; d["s"] += solved; d["mx"] = max(d["mx"], st)
                if d["ex"] is None: d["ex"] = ts
            for b in (18, 22, 26):
                for m in ("greedy", "deferred"):
                    d = agg[(m, b)]
                    print(f"{k:>4}{QUERIES//(k//2):>8}{m:>10}{b:>8}"
                          f"{d['s']/d['n']:>7.3f}{d['mx']:>11}"
                          f"{('yes' if d['mx'] >= n else 'NO'):>10}   {str(d['ex'])[:30]:<30}")
