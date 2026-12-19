#!/usr/bin/env python3
"""Is the floor arithmetic? Records the per-level t schedule, not just the
outcome. Solving needs the cleared bits to sum to n across L levels, so if
the mechanism is right, infeasibility must coincide exactly with
max achievable sum(t) < n -- no statistics required.
"""
import math, os, random, sys
from multiprocessing import Pool, cpu_count
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from deferred import collimate, level_t

def trial_ts(args):
    mode, n, budget, levels, seed = args
    rng = random.Random(seed)
    M, carry, ts = 1 << n, 0.0, []
    pool = [[0, rng.randrange(M)] for _ in range(1 << levels)]
    while len(pool) > 1 and M > 1:
        t, carry = level_t(pool, M, budget, carry, mode)
        ts.append(t)
        out, nM = [], M
        for i in range(0, len(pool)-1, 2):
            v, nM = collimate(pool[i], pool[i+1], M, budget, rng, t)
            out.append(v)
        pool, M = out, nM
    return mode, budget, int(M == 1), sum(ts), len(ts), tuple(ts)

if __name__ == "__main__":
    LEVELS, SEEDS = 8, 300
    for n, budgets in ((20, range(13, 25)), (24, range(17, 29))):
        jobs = [(m, n, b, LEVELS, 900_000 + s) for m in ("greedy", "deferred")
                for b in budgets for s in range(SEEDS)]
        with Pool(cpu_count()) as p:
            res = p.map(trial_ts, jobs, chunksize=32)
        agg = {}
        for mode, b, solved, st, nl, ts in res:
            d = agg.setdefault((mode, b), {"n": 0, "solved": 0, "maxsum": 0,
                                           "sums": [], "ex": None})
            d["n"] += 1; d["solved"] += solved
            d["maxsum"] = max(d["maxsum"], st); d["sums"].append(st)
            if d["ex"] is None: d["ex"] = ts

        print(f"\n=== n={n} L={LEVELS} (need sum(t) = {n} to solve) ===")
        print(f"{'budget':>7}{'mode':>10}{'solve':>7}{'max sum t':>11}"
              f"{'mean sum t':>12}   {'example schedule':<34}{'verdict':>10}")
        for b in budgets:
            for m in ("greedy", "deferred"):
                d = agg[(m, b)]
                rate = d["solved"]/d["n"]
                mean = sum(d["sums"])/len(d["sums"])
                # the prediction: unsolvable exactly when max sum(t) < n
                pred_dead = d["maxsum"] < n
                obs_dead = d["solved"] == 0
                v = "ok" if pred_dead == obs_dead else "MISMATCH"
                print(f"{b:>7}{m:>10}{rate:>7.3f}{d['maxsum']:>11}{mean:>12.2f}"
                      f"   {str(d['ex']):<34}{v:>10}")
        mism = [(m, b) for (m, b), d in agg.items()
                if (d["maxsum"] < n) != (d["solved"] == 0)]
        print(f"\n  cells where 'max sum t < n' disagrees with 'never solved': "
              f"{len(mism)} of {len(agg)}  {mism if mism else ''}")
