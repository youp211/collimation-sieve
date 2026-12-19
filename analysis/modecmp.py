#!/usr/bin/env python3
"""Two questions, predictions fixed before running.

Q1  Are mask and interval collimation equivalent? Matched seeds, same t, so
    they differ only in `s & mask` vs `s // S`. The smoke test at one cell
    agreed; this checks it across cells.
    PREDICTION: equivalent at arity 2. If so, the day's low-bit results carry
    over to the published rule unchanged.

Q2  Does arity cut the level count by (r-1)?
    Per level, vectors sit at the budget, so product = budget^r and
    t = log2(product/budget) = (r-1)*log2(budget). Bits per level therefore
    scale with (r-1) -- which is exactly the (r-1) in Peikert's
    depth ~ log_L(N/S0)/(r-1).
    PREDICTION: L_min = ceil(n / ((r-1) * floor(log2 budget))) + growth.
"""
import argparse, math, os, sys
from collections import defaultdict
from multiprocessing import Pool, cpu_count
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from sieve_modes import trial

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=120)
    a = ap.parse_args()
    procs = cpu_count()
    print(f"seeds={a.seeds} procs={procs}\n")

    # ---- Q1: mask vs interval on matched seeds -------------------------
    print("Q1: mask vs interval, identical seeds")
    cells = [(n, b, L) for n in (20, 24) for b in (18, 22, 26) for L in (8, 9)]
    jobs = [(m, cm, 2, n, b, L, 80_000 + s)
            for (n, b, L) in cells for m in ("mask", "interval")
            for cm in ("greedy", "deferred") for s in range(a.seeds)]
    with Pool(procs) as p: res = p.map(trial, jobs, chunksize=16)
    agg = defaultdict(lambda: [0, 0, 0])
    for r in res:
        k = (r["n"], r["budget"], r["levels"], r["carry_mode"], r["mode"])
        d = agg[k]; d[0] += r["solved"]; d[1] += 1; d[2] = max(d[2], r["sum_t"])
    print(f"  {'n':>3}{'b':>4}{'L':>3}{'carry':>10}"
          f"{'mask':>8}{'interval':>10}{'delta':>8}{'maxt m/i':>11}")
    worst = 0.0
    for (n, b, L) in cells:
        for cm in ("greedy", "deferred"):
            m = agg[(n, b, L, cm, "mask")]; i = agg[(n, b, L, cm, "interval")]
            pm, pi = m[0]/m[1], i[0]/i[1]
            worst = max(worst, abs(pm - pi))
            print(f"  {n:>3}{b:>4}{L:>3}{cm:>10}{pm:>8.3f}{pi:>10.3f}"
                  f"{pi-pm:>+8.3f}{f'{m[2]}/{i[2]}':>11}")
    se = math.sqrt(2 * 0.25 / a.seeds)
    print(f"\n  largest |delta| {worst:.3f} against a per-cell SE of ~{se:.3f}")
    print(f"  Q1 {'EQUIVALENT at arity 2' if worst < 3*se else 'NOT equivalent -- the rules differ'}")

    # ---- Q2: arity ------------------------------------------------------
    print("\nQ2: does arity cut levels by (r-1)?")
    print(f"  {'mode':>9}{'r':>3}{'n':>4}{'b':>4}{'bits/lvl':>10}"
          f"{'pred core':>11}{'L_min':>7}{'growth':>8}")
    for mode in ("mask", "interval"):
        for r in (2, 3, 4):
            for n, b in ((20, 18), (20, 26), (24, 22)):
                tpl = int(math.log2(b)) * (r - 1)
                core = -(-n // tpl)
                found = None
                for L in range(1, 12):
                    if r ** L > 20000: break
                    rs = [trial((mode, "deferred", r, n, b, L, 90_000 + s))
                          for s in range(max(12, a.seeds // 10))]
                    if max(x["sum_t"] for x in rs) >= n:
                        found = L; break
                g = (found - core) if found else None
                print(f"  {mode:>9}{r:>3}{n:>4}{b:>4}{tpl:>10}{core:>11}"
                      f"{(found if found else '--'):>7}{(g if g is not None else '--'):>8}")

if __name__ == "__main__":
    main()
