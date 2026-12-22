#!/usr/bin/env python3
"""Measure the project's own local logit slopes, which calibrate the synthetic
curve in test_estimators.py.

The solve curve is piecewise in logit space (FINDINGS 4): local slopes of
logit(rate) against log2(budget) run steep, then nearly flat, then steep again,
because the carry schedule changes at integer budgets. The breakpoints are
therefore AT the integers, and the natural unit of the curve is one slope per
adjacent-integer interval -- which is exactly what a swept cell measures.

Input: a per-seed sweep CSV with columns variant,n,budget,levels,seed,solved
(data/v3b.csv is the only sweep on a consecutive-integer grid). For every cell
and every pair of adjacent integer budgets where both rates are informative
(0 < solves < seeds), this prints the local slope and its sampling SE.

Two numbers come out, both used in test_estimators.py:
  MEASURED_SLOPES  the local slopes as measured
  CAL_SLOPES       the same set shrunk toward its mean so that its variance
                   equals the NOISE-CORRECTED variance of the measurement,
                   var(measured) - mean(sampling var). Drawing curve segments
                   from the raw set would simulate a curve rougher than the one
                   measured, because about 38% of the observed spread is the
                   sampling error of 400-seed rate estimates, not the curve.

Usage: python3 analysis/slopecal.py ../data/v3b.csv
(the sweep files sit beside the checkout, not in it; with no argument this looks
for ../../data/v3b.csv relative to this file, which is the same place)
"""
import csv, math, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fitlib import _logit


def cells(path):
    """{(variant, n, levels): {budget: (solves, seeds)}} from a per-seed sweep."""
    out = {}
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            key = (row["variant"], int(row["n"]), int(row["levels"]))
            b = int(row["budget"])
            s, t = out.setdefault(key, {}).get(b, (0, 0))
            out[key][b] = (s + int(row["solved"]), t + 1)
    return out


def slopes(path, verbose=True):
    rows = []
    for key, curve in sorted(cells(path).items()):
        bs = sorted(curve)
        for b1, b2 in zip(bs, bs[1:]):
            if b2 - b1 != 1:
                continue
            s1, t1 = curve[b1]
            s2, t2 = curve[b2]
            if s1 in (0, t1) or s2 in (0, t2):
                continue          # saturated: the logit is a clamp, not a rate
            dx = math.log2(b2) - math.log2(b1)
            y1, v1 = _logit(s1, t1)
            y2, v2 = _logit(s2, t2)
            rows.append((key, b1, (y2 - y1) / dx, math.sqrt(v1 + v2) / dx))
    if verbose:
        print(f"{'cell':>10}  {'b':>4}  {'slope':>7}  {'se':>6}  {'rate pair':>13}")
        for key, b1, sl, se in sorted(rows, key=lambda r: r[2]):
            curve = cells(path)[key]
            p1 = curve[b1][0] / curve[b1][1]
            p2 = curve[b1 + 1][0] / curve[b1 + 1][1]
            print(f"{key[1]:>5}/{key[2]:<4} {b1:>4}  {sl:7.2f}  {se:6.2f}"
                  f"  {p1:5.3f}->{p2:5.3f}")
    return rows


def shrink(sl, se):
    """Three slope sets, the three the test file carries.

    measured  -- as measured.
    cal       -- each slope shrunk toward the mean by its own sampling variance,
                 weight var_curve / (var_curve + se^2), then the whole set
                 rescaled about the mean so its variance equals var_curve. Per
                 point first, because one shared factor pulls the flat steps --
                 measured to +-1.3, and the pathology itself -- in as hard as
                 the slopes whose SEs are 9.8 and 10.3.
    uniform   -- one factor for all, kept as the sensitivity case: it is
                 measurably over-smoothed (CHANGELOG 49).
    """
    n = len(sl)
    mean = statistics.fmean(sl)
    var_obs = statistics.variance(sl)
    var_samp = statistics.fmean([s * s for s in se])
    var_real = max(var_obs - var_samp, 0.0)
    k = math.sqrt(var_real / var_obs) if var_obs else 0.0
    uniform = sorted(round(mean + (s - mean) * k, 2) for s in sl)
    per = [mean + (s - mean) * (var_real / (var_real + e * e))
           for s, e in zip(sl, se)]
    scale = math.sqrt(var_real / statistics.variance(per))
    pm = statistics.fmean(per)
    cal = sorted(round(pm + (x - pm) * scale, 2) for x in per)
    return dict(n=n, mean=mean, var_obs=var_obs, var_samp=var_samp,
                var_real=var_real, k=k, measured=sorted(round(s, 2) for s in sl),
                cal=cal, uniform=uniform)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        HERE, "..", "..", "data", "v3b.csv")
    rows = slopes(path)
    sl = [r[2] for r in rows]
    se = [r[3] for r in rows]
    c = shrink(sl, se)
    print(f"\n{c['n']} informative adjacent-integer pairs"
          f" from {os.path.basename(path)}")
    print(f"  median {statistics.median(sl):.2f}   mean {c['mean']:.2f}"
          f"   sd {math.sqrt(c['var_obs']):.2f}   min {min(sl):.2f}  max {max(sl):.2f}")
    print(f"  fraction below slope 5 (near-flat steps):"
          f" {sum(s < 5 for s in sl)/c['n']:.3f}")
    print(f"  observed var {c['var_obs']:.2f} = sampling var {c['var_samp']:.2f}"
          f" + curve var {c['var_real']:.2f}"
          f"   -> sampling is {100*c['var_samp']/c['var_obs']:.0f}% of the spread")
    print(f"  uniform shrinkage factor sqrt(curve/observed) = {c['k']:.3f}")
    for name, key in (("MEASURED_SLOPES", "measured"), ("CAL_SLOPES", "cal"),
                      ("CAL_SLOPES_UNIFORM", "uniform")):
        v = c[key]
        print(f"\n{name} = {tuple(v)!r}")
        print(f"  mean {statistics.fmean(v):.2f}, sd {statistics.stdev(v):.2f},"
              f" min {min(v):.2f}, fraction below 5"
              f" {sum(x < 5 for x in v)/len(v):.3f}")
    print(f"\n(the curve's own slope sd is {math.sqrt(c['var_real']):.2f};"
          f" test_estimators.py carries these three sets verbatim)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
