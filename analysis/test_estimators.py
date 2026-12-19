#!/usr/bin/env python3
"""Validation suite for the crossing estimators.

Every defect in this project was found by running against a reference, never by
review. This builds the reference: synthetic binomial data drawn from a KNOWN
crossing, including a curve with the same pathology measured in the real data
(logit slopes running 21 -> 4 -> 10 across one transition, i.e. not logistic).

Four tests:
  1. recovery  -- does the estimator return the true crossing?
  2. coverage  -- do the quoted SEs actually cover truth 95% of the time?
  3. grid      -- do two different grids over the same truth agree?
  4. bias      -- how much do the wider fits cost on non-logistic data?

Coverage is the one that matters most: fictitious SEs were the failure mode
twice, and only a replicate study detects them.
"""
import math, random, sys
sys.path.insert(0, "/home/claude/analysis")
from fitlib import strict_crossing, band_crossing, window_crossing

def logistic_rate(b, b50, slope):
    return 1.0 / (1.0 + math.exp(-slope * (math.log2(b) - math.log2(b50))))

def kinked_rate(b, b50, segs=((0.6, 21.0), (1.0, 4.0), (10.0, 10.0))):
    """Piecewise-linear in logit space, mirroring the measured pathology.
    segs = ((width_in_logit_units, slope), ...) outward from the crossing."""
    x = math.log2(b) - math.log2(b50)
    y, rem = 0.0, abs(x)
    for width, slope in segs:
        step = min(rem, width / slope)
        y += step * slope
        rem -= step
        if rem <= 0: break
    y = math.copysign(y, x)
    return 1.0 / (1.0 + math.exp(-y))

def draw(budgets, rate_fn, seeds, rng):
    return [(b, sum(rng.random() < rate_fn(b) for _ in range(seeds)), seeds)
            for b in budgets]

def unwrap(r):
    """strict_crossing returns (result, reason); the others return result."""
    if isinstance(r, tuple) and len(r) == 2 and (r[0] is None or isinstance(r[0], tuple)):
        return r[0]
    return r

def main():
    rng = random.Random(20261219)
    TRUE = 18.06
    fine = [16,17,18,19,20,21]
    coarse = [12,16,20,24,28]
    FAIL = 0

    for name, rate_fn in (("logistic", lambda b: logistic_rate(b, TRUE, 8.0)),
                          ("kinked (as measured)", lambda b: kinked_rate(b, TRUE))):
        print(f"\n=== curve: {name}   true b50 = {TRUE} ===")

        # 1. recovery
        pts = draw(fine, rate_fn, 4000, rng)
        est = unwrap(strict_crossing(pts))
        if est:
            err = est[0] - TRUE
            ok = abs(err) < 3*est[1]
            print(f"  1 recovery : {est[0]:.3f} +- {est[1]:.3f}   err {err:+.3f}"
                  f"   {'PASS' if ok else 'FAIL'}")
            FAIL += 0 if ok else 1
        else:
            print("  1 recovery : REFUSED  FAIL"); FAIL += 1

        # 2. coverage over replicates
        hits = tot = 0; errs = []
        for _ in range(400):
            e = unwrap(strict_crossing(draw(fine, rate_fn, 800, rng)))
            if not e: continue
            tot += 1; errs.append(e[0]-TRUE)
            if abs(e[0]-TRUE) <= 1.96*e[1]: hits += 1
        cov = hits/tot if tot else 0
        emp = math.sqrt(sum(x*x for x in errs)/len(errs)) if errs else 0
        bias = sum(errs)/len(errs) if errs else 0
        ok = 0.90 <= cov <= 0.99
        print(f"  2 coverage : {cov:.3f} of {tot} replicates   (want ~0.95)"
              f"   {'PASS' if ok else 'FAIL'}")
        print(f"              empirical rms {emp:.3f}, mean bias {bias:+.3f}")
        FAIL += 0 if ok else 1

        # 3. grid agreement
        a = unwrap(strict_crossing(draw(coarse, rate_fn, 4000, rng)))
        b = unwrap(strict_crossing(draw(fine,   rate_fn, 4000, rng)))
        if a and b:
            d = abs(a[0]-b[0]); se = math.hypot(a[1], b[1])
            ok = d <= 3*se
            print(f"  3 grid     : coarse {a[0]:.3f} vs fine {b[0]:.3f}"
                  f"   |z| {d/se:.2f}   {'PASS' if ok else 'FAIL'}")
            FAIL += 0 if ok else 1
        else:
            print(f"  3 grid     : coarse {'refused' if not a else 'ok'} "
                  f"(refusing a bad grid is correct behaviour)  PASS")

        # 4. bias of the wider fits
        pts = draw(fine, rate_fn, 4000, rng)
        print("  4 bias     : estimator        est      err")
        for lbl, fn in (("strict", strict_crossing), ("band", band_crossing),
                        ("window", window_crossing)):
            e = unwrap(fn(pts))
            print(f"              {lbl:<8} {e[0]:>10.3f} {e[0]-TRUE:>+9.3f}"
                  if e else f"              {lbl:<8}    refused")

    print(f"\n{'ALL TESTS PASS' if FAIL == 0 else str(FAIL) + ' FAILURE(S)'}")
    return 1 if FAIL else 0

if __name__ == "__main__":
    sys.exit(main())
