#!/usr/bin/env python3
"""Does the bootstrap interval actually cover? Compares it against the delta
method on the same synthetic draws, on a logistic curve and on the kinked
shape measured in the real data.

  python3 bootcheck.py [--reps 400] [--B 200] [--seeds 800]
"""
import argparse, math, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from fitlib import strict_crossing
from bootlib import boot

TRUE, GRID = 18.06, (16, 17, 18, 19, 20, 21)

def logistic(b, slope=8.0):
    return 1/(1+math.exp(-slope*(math.log2(b)-math.log2(TRUE))))

def kinked(b, segs=((0.6, 21.0), (1.0, 4.0), (10.0, 10.0))):
    x = math.log2(b) - math.log2(TRUE); y, rem = 0.0, abs(x)
    for w, sl in segs:
        step = min(rem, w/sl); y += step*sl; rem -= step
        if rem <= 0: break
    return 1/(1+math.exp(-math.copysign(y, x)))

def draw(rate, seeds, rng):
    return [(b, sum(rng.random() < rate(b) for _ in range(seeds)), seeds) for b in GRID]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--B", type=int, default=200)
    ap.add_argument("--seeds", type=int, default=800)
    a = ap.parse_args()
    print(f"true={TRUE} grid={GRID} reps={a.reps} B={a.B} seeds/budget={a.seeds}\n")
    for name, rate in (("logistic", logistic), ("kinked (as measured)", kinked)):
        rng = random.Random(4242)
        dh = dt = bh = bt = ph = 0
        dse = bse = 0.0
        t0 = time.time()
        for _ in range(a.reps):
            pts = draw(rate, a.seeds, rng)
            r, _ = strict_crossing(pts)
            if r:
                dt += 1; dh += abs(r[0]-TRUE) <= 1.96*r[1]; dse += r[1]
            br = boot(pts, strict_crossing, B=a.B, seed=rng.randrange(1 << 30))
            if br.se:
                bt += 1; bh += abs(br.point-TRUE) <= 1.96*br.se; bse += br.se
                ph += br.lo <= TRUE <= br.hi
        print(f"=== {name} ===")
        print(f"  delta method     coverage {dh/dt:.3f} of {dt}   mean SE {dse/dt:.3f}")
        print(f"  bootstrap (SE)   coverage {bh/bt:.3f} of {bt}   mean SE {bse/bt:.3f}")
        print(f"  bootstrap (pct)  coverage {ph/bt:.3f} of {bt}")
        print(f"  SE ratio boot/delta {(bse/bt)/(dse/dt):.3f}   ({time.time()-t0:.0f}s)\n")

if __name__ == "__main__":
    main()
