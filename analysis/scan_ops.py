#!/usr/bin/env python3
"""Stage 1: locate the operating points. Scans solve rate vs budget for both
carry modes on a seed range reserved for locating only.

Seeds 0..SEEDS-1 are the scan's. The stage-2 test must use TEST_BASE onward so
the scan contributes nothing to the test statistic.

Writes every trial to CSV -- the original run aggregated in memory and printed,
and the raw data is gone.
"""
import csv, os, sys
from multiprocessing import Pool, cpu_count
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "src"))
from deferred import trial

N, LEVELS, SEEDS = 20, 8, 1000
BUDGETS = list(range(13, 25))
SCAN_BASE, TEST_BASE = 0, 10_000_000
HERE = os.path.dirname(os.path.abspath(__file__))
# results/ is where this repository keeps run records (see .gitignore:
# "run records are evidence, not regenerable output"). The original
# "/home/claude/data/scan_ops.csv" was a path on another machine.
OUT = os.path.join(HERE, "..", "results", "scan_ops.csv")

if __name__ == "__main__":
    jobs = [(m, N, b, LEVELS, SCAN_BASE + s)
            for m in ("greedy", "deferred") for b in BUDGETS for s in range(SEEDS)]
    with Pool(cpu_count()) as p:
        res = p.map(trial, jobs, chunksize=64)

    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["mode", "n", "levels", "budget", "seed", "solved", "sched_var"])
        for (m, n, b, L, s), (mode, bb, solved, var) in zip(jobs, res):
            w.writerow([mode, n, L, bb, s, solved, f"{var:.6f}"])

    agg = {}
    for mode, b, solved, var in res:
        d = agg.setdefault((mode, b), [0, 0])
        d[0] += solved; d[1] += 1

    print(f"n={N} levels={LEVELS} seeds={SEEDS} per cell   scan seeds "
          f"{SCAN_BASE}..{SCAN_BASE+SEEDS-1}   test base {TEST_BASE}\n")
    print(f"{'budget':>7}{'greedy':>9}{'deferred':>10}{'delta':>9}")
    for b in BUDGETS:
        g, d_ = agg[("greedy", b)], agg[("deferred", b)]
        pg, pd = g[0]/g[1], d_[0]/d_[1]
        print(f"{b:>7}{pg:>9.3f}{pd:>10.3f}{pd-pg:>+9.3f}")

    def nearest(mode, target):
        return min(BUDGETS, key=lambda b: abs(agg[(mode, b)][0]/agg[(mode, b)][1] - target))
    print()
    for t in (0.50, 0.95):
        bg, bd = nearest("greedy", t), nearest("deferred", t)
        print(f"  nearest {t:.2f}:  greedy b={bg} "
              f"({agg[('greedy',bg)][0]/agg[('greedy',bg)][1]:.3f})   "
              f"deferred b={bd} ({agg[('deferred',bd)][0]/agg[('deferred',bd)][1]:.3f})")
    print(f"\nwrote {OUT}")
