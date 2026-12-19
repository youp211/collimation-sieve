#!/usr/bin/env python3
"""Does t_bar drift, and with what -- n or L?

Hypothesis behind the n=36 over-prediction: more levels let lists fill more
completely, so bits cleared per productive level rises. If so t_bar should
track L, not n directly, and n enters only because L_min rises with n.

Measures t_bar on an (n, L, budget) grid to separate the two, then re-predicts
n=36 using t_bar evaluated at the L actually used.
"""
import os, sys
from multiprocessing import Pool, cpu_count
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from querylaw import trial

NS, LS, BUDGETS, SEEDS = (20, 28, 36), (8, 10, 12), (22, 26), 50

if __name__ == "__main__":
    jobs = [(m, n, b, L, 400_000 + s) for m in ("greedy", "deferred")
            for n in NS for b in BUDGETS for L in LS for s in range(SEEDS)]
    print(f"{len(jobs)} trials on {cpu_count()} cores", flush=True)
    with Pool(cpu_count()) as p:
        res = p.map(trial, jobs, chunksize=16)

    tv = {}
    for mode, n, b, L, st, pos in res:
        tv.setdefault((mode, b, n, L), []).extend(pos)
    tbar = {k: sum(v)/len(v) for k, v in tv.items()}

    for m in ("greedy", "deferred"):
        for b in BUDGETS:
            print(f"\n=== {m} budget={b} : t_bar ===")
            print(f"{'':>6}" + "".join(f"{'L='+str(L):>9}" for L in LS)
                  + f"{'spread':>9}")
            for n in NS:
                row = [tbar[(m, b, n, L)] for L in LS]
                print(f"{'n='+str(n):>6}" + "".join(f"{x:>9.3f}" for x in row)
                      + f"{max(row)-min(row):>9.3f}")
            # does it track L or n?
            byL = [sum(tbar[(m, b, n, L)] for n in NS)/len(NS) for L in LS]
            byN = [sum(tbar[(m, b, n, L)] for L in LS)/len(LS) for n in NS]
            print(f"  mean by L: {['%.3f' % x for x in byL]}  "
                  f"range {max(byL)-min(byL):.3f}")
            print(f"  mean by n: {['%.3f' % x for x in byN]}  "
                  f"range {max(byN)-min(byN):.3f}")

    print("\n=== re-predicting n=36 with t_bar at the L actually used ===")
    print(f"{'mode':>10}{'budget':>8}{'old pred':>10}{'t_bar@12':>10}"
          f"{'new pred':>10}{'actual':>8}{'verdict':>9}")
    OLD = {("greedy", 22): (3.48, 1.19, 12, 11), ("greedy", 26): (3.61, 1.41, 11, 11),
           ("deferred", 22): (3.47, 2.15, 13, 12), ("deferred", 26): (3.49, 2.20, 13, 12)}
    for (m, b), (tb0, c, oldp, act) in sorted(OLD.items()):
        tb = tbar[(m, b, 36, 12)]
        new = 36/tb + c
        print(f"{m:>10}{b:>8}{oldp:>10}{tb:>10.3f}{round(new):>10}{act:>8}"
              f"{('HIT' if round(new)==act else 'MISS'):>9}")
