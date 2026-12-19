#!/usr/bin/env python3
"""Can the kinked-curve bias be corrected, or is it structural?

Two predictions, stated before the run.

  P1  BCa will NOT fix it. BCa's bias correction z0 measures the gap between
      the point estimate and the bootstrap distribution's median. Resampling
      preserves the kink, so every replicate carries the same bias and z0
      should come out near zero -- the bootstrap cannot see a bias it also has.

  P2  A finer grid WILL reduce it, because a narrower bracketing pair spans
      less of the kink. Testable synthetically with fractional budgets, even
      though real budgets are integers and cannot be refined.

If both hold, the bias is irreducible on real data and crossings should carry
a declared bias rather than a corrected one.
"""
import argparse, math, os, random, sys
from multiprocessing import Pool, cpu_count
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from statistics import NormalDist
from fitlib import strict_crossing

TRUE = 18.06
ND = NormalDist()

def kinked(b, segs=((0.6, 21.0), (1.0, 4.0), (10.0, 10.0))):
    x = math.log2(b) - math.log2(TRUE); y, rem = 0.0, abs(x)
    for w, sl in segs:
        step = min(rem, w/sl); y += step*sl; rem -= step
        if rem <= 0: break
    return 1/(1+math.exp(-math.copysign(y, x)))

def draw(grid, seeds, rng):
    return [(b, sum(rng.random() < kinked(b) for _ in range(seeds)), seeds) for b in grid]

def est(pts):
    r, _ = strict_crossing(pts)
    return r[0] if r else None

def bca(pts, B, rng):
    """Bias-corrected and accelerated interval. Returns (lo, hi, z0, a)."""
    point = est(pts)
    if point is None: return None
    reps = []
    for _ in range(B):
        rs = [(b, sum(rng.random() < s/t for _ in range(t)), t) for b, s, t in pts]
        v = est(rs)
        if v is not None: reps.append(v)
    if len(reps) < 30: return None
    reps.sort()
    prop = sum(v < point for v in reps) / len(reps)
    prop = min(max(prop, 1e-6), 1-1e-6)
    z0 = ND.inv_cdf(prop)
    # jackknife over budgets
    jk = [est([p for j, p in enumerate(pts) if j != i]) for i in range(len(pts))]
    jk = [v for v in jk if v is not None]
    if len(jk) < 3: return None
    m = sum(jk)/len(jk); d = [m - v for v in jk]
    s2 = sum(x*x for x in d); s3 = sum(x**3 for x in d)
    a = s3 / (6 * s2**1.5) if s2 > 0 else 0.0
    out = []
    for q in (0.025, 0.975):
        z = ND.inv_cdf(q)
        adj = z0 + (z0 + z) / max(1e-9, 1 - a*(z0 + z))
        out.append(min(max(ND.cdf(adj), 0.001), 0.999))
    lo = reps[max(0, int(out[0]*len(reps)) - 1)]
    hi = reps[min(len(reps)-1, int(out[1]*len(reps)))]
    return lo, hi, z0, a

def job_p1(seed):
    rng = random.Random(seed)
    pts = draw((16, 17, 18, 19, 20, 21), 800, rng)
    point = est(pts)
    if point is None: return None
    r = bca(pts, 150, rng)
    if r is None: return None
    lo, hi, z0, a = r
    return point, lo <= TRUE <= hi, z0, a

def job_p2(args):
    step, seed = args
    rng = random.Random(seed)
    grid = tuple(round(TRUE - 2.06 + k*step, 4) for k in range(int(4/step)+1))
    v = est(draw(grid, 800, rng))
    return step, v

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=300)
    a = ap.parse_args()
    procs = cpu_count()
    print(f"true={TRUE} reps={a.reps} procs={procs}\n")

    print("P1: does BCa fix the kinked bias?")
    with Pool(procs) as p:
        res = [r for r in p.map(job_p1, range(50_000, 50_000+a.reps)) if r]
    pts_, cov, z0s, as_ = zip(*res)
    bias = sum(pts_)/len(pts_) - TRUE
    print(f"  point-estimate bias   {bias:+.4f}")
    print(f"  BCa coverage          {sum(cov)/len(cov):.3f} of {len(cov)}")
    print(f"  mean z0               {sum(z0s)/len(z0s):+.4f}   "
          f"(near 0 => bootstrap cannot see the bias)")
    print(f"  mean acceleration a   {sum(as_)/len(as_):+.4f}")
    print(f"  P1 {'HOLDS: BCa does not fix it' if abs(sum(z0s)/len(z0s)) < 0.15 else 'FAILS: z0 is substantial'}")

    print("\nP2: does a finer grid reduce the bias?")
    jobs = [(st, 60_000 + i) for st in (1.0, 0.5, 0.25, 0.125)
            for i in range(a.reps)]
    with Pool(procs) as p:
        out = p.map(job_p2, jobs)
    by = {}
    for st, v in out:
        if v is not None: by.setdefault(st, []).append(v)
    print(f"  {'grid step':>10}{'n':>6}{'bias':>10}{'|bias|/step':>13}")
    prev = None
    for st in (1.0, 0.5, 0.25, 0.125):
        vs = by.get(st, [])
        if not vs: print(f"  {st:>10}{0:>6}{'--':>10}"); continue
        b = sum(vs)/len(vs) - TRUE
        print(f"  {st:>10}{len(vs):>6}{b:>+10.4f}{abs(b)/st:>13.3f}")
        prev = b
    b1, b4 = by.get(1.0), by.get(0.125)
    if b1 and b4:
        r1 = abs(sum(b1)/len(b1) - TRUE); r4 = abs(sum(b4)/len(b4) - TRUE)
        print(f"  P2 {'HOLDS: bias shrinks with the grid' if r4 < r1*0.6 else 'FAILS: bias does not track grid spacing'}"
              f"   ({r1:.4f} -> {r4:.4f})")

if __name__ == "__main__":
    main()
