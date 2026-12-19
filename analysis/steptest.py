#!/usr/bin/env python3
"""Analyze any stage2 CSV. Same code for every shard, whoever ran it.

  python3 steptest.py FILE [FILE ...]
"""
import csv, math, sys
from collections import defaultdict

def main(paths):
    agg = defaultdict(lambda: [0, 0]); meta = set()
    for p in paths:
        for r in csv.DictReader(open(p)):
            k = (int(r["n"]), int(r["levels"]), r["mode"], int(r["budget"]))
            d = agg[k]; d[0] += int(r["solved"]); d[1] += 1
            meta.add((int(r["n"]), int(r["levels"])))

    for n, L in sorted(meta):
        B = sorted({b for (nn, LL, _, b) in agg if (nn, LL) == (n, L)})
        nsteps = (len(B) - 1) * 2
        zcrit = abs(__import__("statistics").NormalDist().inv_cdf(0.025 / nsteps))
        print(f"\n=== n={n} levels={L} ===")
        print(f"{nsteps} tests, Bonferroni |z| > {zcrit:.2f} for alpha=0.05\n")
        print(f"{'step':>10}{'greedy d':>11}{'|z|':>7}{'':>4}"
              f"{'deferred d':>12}{'|z|':>7}")
        dec = defaultdict(list)
        for x, y in zip(B, B[1:]):
            row = []
            for m in ("greedy", "deferred"):
                A, C = agg[(n, L, m, x)], agg[(n, L, m, y)]
                pa, pb = A[0]/A[1], C[0]/C[1]
                pp = (A[0] + C[0]) / (A[1] + C[1])
                se = math.sqrt(max(pp*(1-pp), 1e-12) * (1/A[1] + 1/C[1]))
                z = abs(pb - pa)/se if se else 0.0
                row.append((pb - pa, z))
                if pb < pa and z > zcrit:
                    dec[m].append((x, y, pb - pa, z))
            f = "  <" if any(r[0] < 0 and r[1] > zcrit for r in row) else ""
            print(f"{x:>5}->{y:<5}{row[0][0]:>+11.3f}{row[0][1]:>7.1f}{'':>4}"
                  f"{row[1][0]:>+12.3f}{row[1][1]:>7.1f}{f}")

        print()
        for m in ("greedy", "deferred"):
            z = [b for b in B if agg[(n, L, m, b)][0] == 0]
            floor = f"floor at {max(z)}" if z else "no floor in range"
            print(f"  {m:<9} significant decreases: {len(dec[m])}"
                  f"{' ' + str([(x, y, round(d,3)) for x, y, d, _ in dec[m]]) if dec[m] else ''}"
                  f"   {floor}")
        gd, dd = len(dec["greedy"]), len(dec["deferred"])
        print(f"\n  H1 greedy decreases somewhere : {'SUPPORTED' if gd else 'not supported'}")
        print(f"  H2 deferred decreases nowhere : {'SUPPORTED' if not dd else 'REFUTED'}")

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1:])
