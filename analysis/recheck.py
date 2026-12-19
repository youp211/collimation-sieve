#!/usr/bin/env python3
"""Adversarial re-measurement of the mode and arity results.

Flaws in the first pass, each addressed here:

  F1  "identical seeds" was false. The two modes consume the RNG differently
      (rng.choices over different key sets, rng.sample on truncation), so the
      streams diverge after level 1. It was an unpaired comparison described as
      a paired one.
  F2  equivalence was declared on a MAX over 24 cells with no multiplicity
      correction -- the same defect catalogued as CHANGELOG 4 this morning --
      against an arbitrary 3*SE threshold.
  F3  most cells were saturated at 1.000/1.000 and carried no information.
  F4  L_min for arity used 12 seeds, where the closed-form work used 30-40, and
      `growth` was inferred as (found - core), a residual rather than a
      measurement.
"""
import argparse, math, os, sys, time
from collections import defaultdict
from multiprocessing import Pool, cpu_count
from statistics import NormalDist
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from sieve_modes import trial

ND = NormalDist()

def growth_levels(res):
    """Measured, not inferred: how many leading levels clear zero bits."""
    g = []
    for r in res:
        k = 0
        for t in r["ts"]:
            if t == 0: k += 1
            else: break
        g.append(k)
    return sum(g)/len(g), max(g)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=1000)
    a = ap.parse_args()
    P = cpu_count(); print(f"seeds={a.seeds} procs={P}\n")

    # F3: find the informative cells first, cheaply
    scout = [(m, cm, 2, n, b, L, 1_000_000+s)
             for n in (20, 24) for b in (16, 18, 20, 22, 26) for L in (8, 9)
             for m in ("mask",) for cm in ("greedy", "deferred")
             for s in range(60)]
    with Pool(P) as p: sc = p.map(trial, scout, chunksize=16)
    rate = defaultdict(lambda: [0, 0])
    for r in sc:
        d = rate[(r["n"], r["budget"], r["levels"], r["carry_mode"])]
        d[0] += r["solved"]; d[1] += 1
    live = [k for k, d in rate.items() if 0.08 <= d[0]/d[1] <= 0.92]
    print(f"F3: {len(live)} informative cells of {len(rate)} "
          f"(rate in 0.08..0.92); the rest are saturated and carry nothing")
    if not live: print("  none informative -- widen the scout grid"); return

    # F1+F2: unpaired by construction, so say so; correct for multiplicity
    jobs = [(m, cm, 2, n, b, L, 2_000_000+s) for (n, b, L, cm) in live
            for m in ("mask", "interval") for s in range(a.seeds)]
    print(f"\nQ1 re-measured: {len(jobs)} trials over the informative cells")
    with Pool(P) as p: res = p.map(trial, jobs, chunksize=32)
    agg = defaultdict(lambda: [0, 0])
    sched = defaultdict(set)
    for r in res:
        k = (r["n"], r["budget"], r["levels"], r["carry_mode"], r["mode"])
        d = agg[k]; d[0] += r["solved"]; d[1] += 1
        sched[k].add(r["ts"])
    ntest = len(live)
    zcrit = abs(ND.inv_cdf(0.025/ntest))
    print(f"  {ntest} tests, Bonferroni |z| > {zcrit:.2f}\n")
    print(f"  {'n':>3}{'b':>4}{'L':>3}{'carry':>10}{'mask':>8}{'interval':>10}"
          f"{'delta':>8}{'|z|':>7}{'95% bound':>11}")
    bad = 0
    for (n, b, L, cm) in live:
        m = agg[(n, b, L, cm, "mask")]; i = agg[(n, b, L, cm, "interval")]
        pm, pi = m[0]/m[1], i[0]/i[1]
        pp = (m[0]+i[0])/(m[1]+i[1])
        se = math.sqrt(max(pp*(1-pp), 1e-12)*(1/m[1]+1/i[1]))
        z = abs(pi-pm)/se if se else 0
        bound = abs(pi-pm) + 1.96*se
        if z > zcrit: bad += 1
        print(f"  {n:>3}{b:>4}{L:>3}{cm:>10}{pm:>8.3f}{pi:>10.3f}"
              f"{pi-pm:>+8.3f}{z:>7.2f}{bound:>11.3f}")
    worstb = max(abs(agg[(n,b,L,cm,'interval')][0]/agg[(n,b,L,cm,'interval')][1]
                     - agg[(n,b,L,cm,'mask')][0]/agg[(n,b,L,cm,'mask')][1])
                 + 1.96*math.sqrt(0.25*(2/a.seeds)) for (n,b,L,cm) in live)
    print(f"\n  {bad} of {ntest} cells differ after correction")
    print(f"  equivalence bound: any true difference is under {worstb:.3f}")
    print(f"  NOTE (F1): the two modes consume the RNG differently, so these are")
    print(f"  INDEPENDENT samples from a shared seed, not paired runs.")

    # F4: growth measured directly, and L_min at a real seed count
    print(f"\nQ2 re-measured: growth counted, not inferred")
    print(f"  {'mode':>9}{'r':>3}{'n':>4}{'b':>4}{'t/lvl':>7}{'core':>6}"
          f"{'L_min':>7}{'growth(meas)':>14}{'core+growth':>13}{'ms/trial':>10}")
    for mode in ("mask", "interval"):
        for r in (2, 3, 4):
            for n, b in ((20, 18), (24, 22)):
                tpl = int(math.log2(b))*(r-1); core = -(-n//tpl)
                found = None; res2 = None; ms = 0.0
                for L in range(1, 11):
                    if r**L > 20000: break
                    t0 = time.time()
                    rs = [trial((mode, "deferred", r, n, b, L, 3_000_000+s))
                          for s in range(40)]
                    ms = (time.time()-t0)/40*1000
                    if max(x["sum_t"] for x in rs) >= n:
                        found, res2 = L, rs; break
                if found is None:
                    print(f"  {mode:>9}{r:>3}{n:>4}{b:>4}{tpl:>7}{core:>6}{'--':>7}")
                    continue
                gm, gx = growth_levels(res2)
                print(f"  {mode:>9}{r:>3}{n:>4}{b:>4}{tpl:>7}{core:>6}{found:>7}"
                      f"{f'{gm:.2f} (max {gx})':>14}{core+gx:>13}{ms:>10.2f}")

if __name__ == "__main__":
    main()
