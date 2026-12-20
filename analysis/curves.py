#!/usr/bin/env python3
"""Measured query cost of our variants against n, next to the known methods.

Queries = arity^L_min, L_min measured by checking the closed-form prediction
and the level below it. Prints a table for plotting.
"""
import math, os, sys, time
from multiprocessing import Pool, cpu_count
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from sieve_modes import trial

GROWTH = {2: 3, 3: 1, 4: 1}
BUDGET, SEEDS = 18, 10

def ceiling(args):
    mode, r, n, L = args
    return max(trial((mode, "deferred", r, n, BUDGET, L, 7_000_000+s))["sum_t"]
               for s in range(SEEDS))

def main():
    rows = []
    jobs = []
    plan = []
    for mode in ("mask", "interval"):
        for r in (2, 3):
            for n in (16, 20, 24, 28, 32):
                tpl = int(math.log2(BUDGET)) * (r - 1)
                pred = -(-n // tpl) + GROWTH[r]
                if r ** pred > 30000: continue
                plan.append((mode, r, n, pred))
                jobs += [(mode, r, n, pred-1), (mode, r, n, pred)]
    print(f"{len(jobs)} ceiling measurements on {cpu_count()} cores", flush=True)
    t0 = time.time()
    with Pool(cpu_count()) as p:
        got = dict(zip(jobs, p.map(ceiling, jobs, chunksize=1)))
    print(f"  {time.time()-t0:.0f}s\n")
    print(f"{'mode':>9}{'r':>3}{'n':>4}{'pred L':>8}{'below':>7}{'at':>5}"
          f"{'need':>6}{'L_min':>7}{'log2 Q':>9}")
    for (mode, r, n, pred) in plan:
        below, at = got[(mode, r, n, pred-1)], got[(mode, r, n, pred)]
        if below >= n: Lm = pred - 1
        elif at >= n:  Lm = pred
        else:          Lm = None
        q = (Lm * math.log2(r)) if Lm else None
        print(f"{mode:>9}{r:>3}{n:>4}{pred:>8}{below:>7}{at:>5}{n:>6}"
              f"{(Lm if Lm else '--'):>7}{(f'{q:.2f}' if q else '--'):>9}")
        if Lm: rows.append((mode, r, n, Lm, q))
    print("\nCSV")
    print("mode,arity,n,L_min,log2_queries")
    for m, r, n, L, q in rows: print(f"{m},{r},{n},{L},{q:.3f}")

if __name__ == "__main__":
    main()
