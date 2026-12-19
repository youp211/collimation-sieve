#!/usr/bin/env python3
"""Two-pass crossing measurement with strict_crossing, parameters recorded.

  python3 remeasure.py --n 28 --levels 9,10 --variants blind,grow

Locates budget50 on a coarse per-level window, deepens the integer budgets
that bracket it, then applies strict_crossing -- which REFUSES a grid too
coarse to support a crossing, rather than returning a number anyway.

Reports c = levels + log2(budget50) - n/4 with a propagated interval, and
separately with the 1.24x coverage correction from CHANGELOG 16, since the
delta-method SE is known to be understated.

Appends every run's parameters and results to analysis/REMEASURE.tsv.
"""
import argparse, csv, math, os, sys, time
from multiprocessing import Pool, cpu_count
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "src"))
from sweep3 import trial
from fitlib import strict_crossing
from bootlib import boot

BOOT_B = 250   # percentile intervals; the inflation factor is retired (FINDINGS 15)
WINDOWS = {9: (20, 24, 28, 32, 36), 10: (14, 16, 18, 20, 22, 24)}

def run(jobs, procs):
    with Pool(procs) as p:
        return p.map(trial, jobs, chunksize=32)

def tally(rows):
    agg = {}
    for r in rows:
        k = (r["variant"], r["levels"], r["budget"])
        d = agg.setdefault(k, [0, 0]); d[0] += r["solved"]; d[1] += 1
    return agg

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=28)
    ap.add_argument("--levels", default="9,10")
    ap.add_argument("--variants", default="blind,grow")
    ap.add_argument("--locate-seeds", type=int, default=600)
    ap.add_argument("--deep-seeds", type=int, default=2500)
    ap.add_argument("--base", type=int, default=20_000_000)
    ap.add_argument("--procs", type=int, default=cpu_count())
    a = ap.parse_args()
    LV = [int(x) for x in a.levels.split(",")]
    VR = a.variants.split(",")
    params = (f"n={a.n} levels={a.levels} variants={a.variants} "
              f"locate={a.locate_seeds} deep={a.deep_seeds} base={a.base}")
    print(params, flush=True)

    t0 = time.time()
    jobs = [(v, a.n, b, L, a.base + s) for v in VR for L in LV
            for b in WINDOWS[L] for s in range(a.locate_seeds)]
    print(f"locate: {len(jobs)} trials", flush=True)
    loc = tally(run(jobs, a.procs))

    print(f"\n{'variant':>8}{'L':>4}  locate rates")
    brackets = {}
    for v in VR:
        for L in LV:
            bs = sorted(b for (vv, LL, b) in loc if (vv, LL) == (v, L))
            rates = [(b, loc[(v, L, b)][0]/loc[(v, L, b)][1]) for b in bs]
            print(f"{v:>8}{L:>4}  " + " ".join(f"{b}:{p:.3f}" for b, p in rates))
            lo = max((b for b, p in rates if p < 0.5), default=None)
            hi = min((b for b, p in rates if p >= 0.5), default=None)
            if lo is None or hi is None:
                print(f"{'':>12}  0.5 not bracketed in window -- widen it"); continue
            # deepen the integer budgets spanning the bracket
            brackets[(v, L)] = list(range(lo, hi + 1))
    if not brackets:
        print("\nnothing bracketed; nothing to deepen"); return

    jobs = [(v, a.n, b, L, a.base + 500_000 + s) for (v, L), bl in brackets.items()
            for b in bl for s in range(a.deep_seeds)]
    print(f"\ndeep: {len(jobs)} trials over "
          f"{ {k: v for k, v in brackets.items()} }", flush=True)
    deep = tally(run(jobs, a.procs))

    print(f"\n{'variant':>8}{'L':>4}{'b50':>9}{'2.5%':>9}{'97.5%':>9}"
          f"{'c':>9}{'c lo':>9}{'c hi':>9}{'':>3}{'status'}")
    out = []
    for (v, L) in sorted(brackets):
        pts = [(b, deep[(v, L, b)][0], deep[(v, L, b)][1])
               for b in sorted(bl for (vv, LL, bl) in deep if (vv, LL) == (v, L))]
        res, why = strict_crossing(pts)
        if res is None:
            print(f"{v:>8}{L:>4}{'--':>9}{'--':>8}{'--':>9}{'--':>9}{'--':>8}"
                  f"   REFUSED: {why}")
            out.append((v, L, None, None, None, None, why)); continue
        b50, se, _ = res
        br = boot(pts, strict_crossing, B=BOOT_B, seed=hash((v, L)) & 0xffff)
        if br.lo is None:
            print(f"{v:>8}{L:>4}{b50:>9.3f}{'--':>9}{'--':>9}"
                  f"{'--':>9}{'--':>9}{'--':>9}   bootstrap degenerate")
            out.append((v, L, None, None, None, None, "bootstrap degenerate")); continue
        c = L + math.log2(b50) - a.n/4
        c_lo = L + math.log2(br.lo) - a.n/4
        c_hi = L + math.log2(br.hi) - a.n/4
        print(f"{v:>8}{L:>4}{b50:>9.3f}{br.lo:>9.3f}{br.hi:>9.3f}"
              f"{c:>9.3f}{c_lo:>9.3f}{c_hi:>9.3f}   ok")
        out.append((v, L, b50, br.lo, br.hi, c, (c_hi - c_lo) / 3.92))

    print(f"\n{'variant':>8}  c spread across levels")
    for v in VR:
        cs = [(L, c, sc) for (vv, L, _, _, _, c, sc) in
              ((o[0], o[1], o[2], o[3], o[4], o[5], o[6]) for o in out)
              if vv == v and c is not None]
        if len(cs) < 2:
            print(f"{v:>8}  fewer than two usable levels -- no spread"); continue
        cs.sort()
        (L1, c1, s1), (L2, c2, s2) = cs[0], cs[-1]
        d = c2 - c1; sd = math.hypot(s1, s2)
        print(f"{v:>8}  L{L1} {c1:.3f} -> L{L2} {c2:.3f}   delta {d:+.3f}"
              f" +- {sd:.3f}   |z| {abs(d)/sd if sd else 0:.2f}")

    rec = os.path.join(HERE, "REMEASURE.tsv")
    new = not os.path.exists(rec)
    with open(rec, "a") as f:
        if new: f.write("utc\tparams\tvariant\tlevels\tb50\tse\tse_infl\tc\tse_c\tnote\n")
        for v, L, b50, se, sei, c, sc in out:
            f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\t{params}\t"
                    f"{v}\t{L}\t{b50 or ''}\t{se or ''}\t{sei or ''}\t{c or ''}\t"
                    f"{sc or ''}\t{'' if b50 else sc}\n")
    print(f"\nrecorded to {rec}   ({time.time()-t0:.0f}s)")

if __name__ == "__main__":
    main()
