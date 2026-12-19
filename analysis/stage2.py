#!/usr/bin/env python3
"""Stage 2: pre-registered monotonicity test. Fresh seeds, per-trial CSV.

  python3 stage2.py --n 20 --levels 8 --seeds 5000 --budgets 13-24 --out FILE

Seeds come from a reserved base disjoint from any locating scan, offset per
(n, levels) so shards run on different sizes never share a seed.

Hypotheses, fixed before the run:
  H1  greedy's solve rate DECREASES at one or more budget steps
  H2  deferred's rate decreases at NO step above its floor
  H3  deferred's floor -- the largest budget with zero successes
Tested across all 11 adjacent steps in each mode, Bonferroni over 22 tests.
"""
import argparse, csv, os, sys
from multiprocessing import Pool, cpu_count
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deferred import trial

TEST_BASE = 10_000_000

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--levels", type=int, required=True)
    ap.add_argument("--seeds", type=int, default=5000)
    ap.add_argument("--budgets", required=True, help="lo-hi inclusive, e.g. 13-24")
    ap.add_argument("--procs", type=int, default=cpu_count())
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    lo, hi = (int(x) for x in a.budgets.split("-"))
    budgets = list(range(lo, hi + 1))
    base = TEST_BASE + 1_000_000 * a.n + 10_000 * a.levels

    jobs = [(m, a.n, b, a.levels, base + s)
            for m in ("greedy", "deferred") for b in budgets for s in range(a.seeds)]
    print(f"n={a.n} levels={a.levels} budgets={lo}-{hi} seeds={a.seeds} "
          f"procs={a.procs}\nseed range {base}..{base + a.seeds - 1}  "
          f"({len(jobs)} trials)", flush=True)

    with Pool(a.procs) as p:
        res = p.map(trial, jobs, chunksize=64)

    os.makedirs(os.path.dirname(os.path.abspath(a.out)) or ".", exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["mode", "n", "levels", "budget", "seed", "solved", "sched_var"])
        for (m, n, b, L, s), (mode, bb, solved, var) in zip(jobs, res):
            w.writerow([mode, n, L, bb, s, solved, f"{var:.6f}"])
    print(f"wrote {a.out}")

if __name__ == "__main__":
    main()
