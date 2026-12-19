#!/usr/bin/env python3
"""Test Q ~ 2^(n / t_per_level + c).

Feasibility is now computable from max sum(t), so this needs no solve rates
and few seeds: the ceiling is near-deterministic. For each (n, budget) find
the smallest L where max sum(t) >= n, then check whether L_min is linear in n
with slope 1/t_bar, where t_bar is the measured bits cleared per productive
level at that budget.
"""
import os, random, sys
from multiprocessing import Pool, cpu_count
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from deferred import collimate, level_t

def trial(args):
    mode, n, budget, L, seed = args
    rng = random.Random(seed)
    M, carry, ts = 1 << n, 0.0, []
    pool = [[0, rng.randrange(M)] for _ in range(1 << L)]
    while len(pool) > 1 and M > 1:
        t, carry = level_t(pool, M, budget, carry, mode)
        ts.append(t)
        out, nM = [], M
        for i in range(0, len(pool)-1, 2):
            v, nM = collimate(pool[i], pool[i+1], M, budget, rng, t)
            out.append(v)
        pool, M = out, nM
    return mode, n, budget, L, sum(ts), tuple(t for t in ts if t > 0)

if __name__ == "__main__":
    SEEDS, NS, BUDGETS, LS = 50, (16, 20, 24, 28), (18, 22, 26), range(4, 13)
    jobs = [(m, n, b, L, 500_000 + s) for m in ("greedy", "deferred")
            for n in NS for b in BUDGETS for L in LS for s in range(SEEDS)]
    print(f"{len(jobs)} trials on {cpu_count()} cores", flush=True)
    with Pool(cpu_count()) as p:
        res = p.map(trial, jobs, chunksize=32)

    mx, tvals = {}, {}
    for mode, n, b, L, st, pos in res:
        k = (mode, n, b, L)
        mx[k] = max(mx.get(k, 0), st)
        tvals.setdefault((mode, b), []).extend(pos)

    for mode in ("greedy", "deferred"):
        print(f"\n=== {mode} ===")
        print(f"{'budget':>7}{'t_bar':>7}{'n':>5}{'L_min':>7}{'Q_min':>8}"
              f"{'predicted L':>13}{'err':>7}")
        for b in BUDGETS:
            tb = sum(tvals[(mode, b)]) / len(tvals[(mode, b)])
            pts = []
            for n in NS:
                lm = next((L for L in LS if mx[(mode, n, b, L)] >= n), None)
                pts.append((n, lm))
            # fit L_min = n/t_bar + c  -> c from the points that exist
            ok = [(n, l) for n, l in pts if l is not None]
            c = (sum(l - n/tb for n, l in ok)/len(ok)) if ok else float("nan")
            for n, lm in pts:
                pred = n/tb + c
                s = f"{lm:>7}{1<<lm:>8}" if lm else f"{'none':>7}{'-':>8}"
                e = f"{lm-pred:>+7.2f}" if lm else f"{'':>7}"
                print(f"{b:>7}{tb:>7.2f}{n:>5}{s}{pred:>13.2f}{e}")
            print(f"{'':>7}{'':>7}{'fit:':>5} L_min = n/{tb:.2f} + {c:+.2f}")
