#!/usr/bin/env python3
"""Bootstrap intervals for the crossing estimators.

The delta method froze the bracketing pair and propagated only the binomial
variance of its two endpoints. But strict_crossing CHOOSES its bracket from the
data, so which pair straddles 0.5 is itself random -- and that variance never
entered the formula (CHANGELOG 16, FINDINGS 13).

Resampling the counts and re-running the whole estimator lets the bracket move
between resamples, which is the variance the delta method could not see.

  boot(points, fn)            -> BootResult for a crossing
  boot_contrast(a, b, fn)     -> BootResult for a DIFFERENCE, resampled jointly

Always bootstrap the quantity you intend to quote. A difference of two
separately-quoted intervals re-introduces exactly the error this fixes.
"""
import math, random
from collections import namedtuple

BootResult = namedtuple("BootResult", "point se lo hi n_ok n_tried")

def _resample(points, rng):
    """One resample: redraw each point's successes from its own observed
    rate, keeping the trial count fixed.

    Parametric rather than a resample of trial records, because the input
    is already aggregated to (x, successes, trials) and the binomial is
    the sampling model those counts came from.
    """
    out = []
    for b, s, t in points:
        p = s / t if t else 0.0
        out.append((b, sum(rng.random() < p for _ in range(t)), t))
    return out

def _val(fn, pts):
    """The crossing out of any estimator, or None where it refused.

    The estimators return either a bare tuple or a (result, reason) pair;
    accepting both lets one bootstrap serve all of them, and a refusal on
    a resample drops that resample instead of failing the run.
    """
    r = fn(pts)
    if isinstance(r, tuple) and len(r) == 2:   # (result, reason)
        r = r[0]
    return r[0] if r else None

def boot(points, fn, B=200, seed=0, ci=0.95):
    """Bootstrap one crossing. `fn` is any estimator taking points.

    The point estimate comes from the real data; the interval comes from
    re-running the WHOLE estimator on B resamples, so a bracket that moves
    between resamples shows up in the spread. n_ok is reported against
    n_tried because resamples the estimator refused are dropped, and a
    thin n_ok is itself a warning about the cell.
    """
    rng = random.Random(seed)
    point = _val(fn, points)
    vals = [v for v in (_val(fn, _resample(points, rng)) for _ in range(B))
            if v is not None]
    # Too few usable resamples for a percentile interval to mean anything:
    # return the point estimate with no interval rather than a false one.
    if len(vals) < 20:
        return BootResult(point, None, None, None, len(vals), B)
    vals.sort()
    mean = sum(vals) / len(vals)
    se = math.sqrt(sum((v - mean) ** 2 for v in vals) / (len(vals) - 1))
    a = (1 - ci) / 2
    lo = vals[max(0, int(a * len(vals)) - 1)]
    hi = vals[min(len(vals) - 1, int((1 - a) * len(vals)))]
    return BootResult(point, se, lo, hi, len(vals), B)

def boot_contrast(points_a, points_b, fn, B=200, seed=0, ci=0.95):
    """Bootstrap a DIFFERENCE directly. Both sides resampled in the same
    iteration, and the difference recomputed, so no interval is ever added to
    another in quadrature."""
    rng = random.Random(seed)
    pa, pb = _val(fn, points_a), _val(fn, points_b)
    point = (pb - pa) if (pa is not None and pb is not None) else None
    # Both arms are resampled inside the same iteration and differenced
    # there, so the difference is itself the bootstrapped quantity. A
    # resample counts only when both arms produced a crossing.
    vals = []
    for _ in range(B):
        va = _val(fn, _resample(points_a, rng))
        vb = _val(fn, _resample(points_b, rng))
        if va is not None and vb is not None:
            vals.append(vb - va)
    if len(vals) < 20:
        return BootResult(point, None, None, None, len(vals), B)
    vals.sort()
    mean = sum(vals) / len(vals)
    se = math.sqrt(sum((v - mean) ** 2 for v in vals) / (len(vals) - 1))
    a = (1 - ci) / 2
    lo = vals[max(0, int(a * len(vals)) - 1)]
    hi = vals[min(len(vals) - 1, int((1 - a) * len(vals)))]
    return BootResult(point, se, lo, hi, len(vals), B)
