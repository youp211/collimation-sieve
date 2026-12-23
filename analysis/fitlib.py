"""Crossing estimators. pair_crossing = the old method (bracketing pair only).
window_crossing = weighted logit regression over every informative point, so
the estimate is not hostage to where the grid happened to land."""
import math

def _logit(s, t):
    """(logit of s/t, its variance) for s successes in t trials.

    The rate is clamped half a trial inside 0 and 1: an exact 0 or 1 has
    no logit, and clamping keeps a saturated point usable rather than
    dropping it.
    """
    p = min(1 - 1/(2*t), max(1/(2*t), s/t))
    return math.log(p/(1-p)), 1.0/(t*p*(1-p))

def pair_crossing(points, log_x=False):
    """The 50% crossing from the straddling pair alone, with no refusals.

    `points` are (x, successes, trials); returns (x50, se, 2) or None.
    Kept as the old method, to compare against the estimators that came
    after it: it propagates the binomial variance of two endpoints only,
    and treats the bracket as though it had been fixed in advance.
    """
    pts = sorted(((math.log2(x) if log_x else x, s, t) for x, s, t in points))
    # Last point below 0.5 and the first at or above it -- the pair that
    # straddles the crossing.
    lo = hi = None
    for x, s, t in pts:
        if s/t < 0.5: lo = (x, s, t)
        elif hi is None: hi = (x, s, t)
    if lo is None or hi is None or hi[0] <= lo[0]: return None
    ylo, vlo = _logit(lo[1], lo[2]); yhi, vhi = _logit(hi[1], hi[2])
    D = yhi - ylo
    if abs(D) < 1e-9: return None
    span, frac = hi[0]-lo[0], -ylo/D
    var = (yhi/D**2)**2*vlo + (ylo/D**2)**2*vhi
    x50 = lo[0] + frac*span
    se = span*math.sqrt(max(var,0))
    if log_x:
        return 2**x50, (2**x50)*math.log(2)*se, 2
    return x50, se, 2

def window_crossing(points, log_x=False, min_pts=3):
    """WLS in logit space over all points with 0 < rate < 1.

    Returns (x50, se, n_used) or None. Uses every informative point, so
    the estimate is not hostage to where the sweep grid landed -- at the
    cost of assuming one logistic slope across the whole sweep, which is
    what the band and strict estimators below avoid.
    """
    pts = [((math.log2(x) if log_x else x), s, t) for x, s, t in points if t > 0]
    # Saturated points carry no slope information. With too few left,
    # defer to the two-point method rather than fit a line to nothing.
    inf = [(x, s, t) for x, s, t in pts if 0 < s < t]
    if len({x for x,_,_ in inf}) < min_pts:
        r = pair_crossing(points, log_x)
        return r if r else None
    # Weighted least squares accumulated as sums, so the fit is one pass.
    # The crossing is -intercept/slope, and its standard error comes from
    # the full 2x2 covariance rather than the slope alone.
    s11=s12=s22=r1=r2=0.0
    for x, s, t in inf:
        y, v = _logit(s, t); w = 1.0/v
        s11+=w; s12+=w*x; s22+=w*x*x; r1+=w*y; r2+=w*x*y
    det = s11*s22 - s12*s12
    if abs(det) < 1e-18: return None
    a = ( s22*r1 - s12*r2)/det
    b = (-s12*r1 + s11*r2)/det
    if abs(b) < 1e-9: return None
    va, vb, cab = s22/det, s11/det, -s12/det
    x50 = -a/b
    var = va/b**2 + a*a*vb/b**4 + 2*(-1.0/b)*(a/b**2)*cab
    se = math.sqrt(max(var,0))
    if log_x:
        return 2**x50, (2**x50)*math.log(2)*se, len(inf)
    return x50, se, len(inf)

def strict_crossing(points, log_x=True, max_gap=0.45, lo_p=0.02, hi_p=0.98):
    """Local interpolation between the straddling pair, refusing when the grid
    cannot support it. The bound is on the RATE GAP between the pair, not on
    their distance in budget: a fixed span in log2 units is scale-dependent
    (adjacent integers span 0.138 at b=10 but 0.078 at b=18), so it silently
    refuses small-budget cells that are already at maximum resolution while
    accepting coarser grids at large budget. The rate gap is what bounds how
    far the interpolation reaches across a curve that is not logistic.
    Returns ((x50, se, n_used), None) or (None, reason).
    """
    pts = sorted(((math.log2(x) if log_x else x), s, t) for x, s, t in points if t > 0)
    lo = hi = None
    for x, s, t in pts:
        if s/t < 0.5: lo = (x, s, t)
        elif hi is None: hi = (x, s, t)
    if lo is None or hi is None or hi[0] <= lo[0]:
        return None, "0.5 not bracketed"
    # Three further refusals follow: the bracket must be adjacent in the
    # grid actually swept, the rate gap across it must be small enough to
    # interpolate, and neither endpoint may sit in the saturated tails.
    # Each returns a reason instead of a number, so a caller cannot quote
    # a crossing the grid does not support.
    if any(lo[0] < x < hi[0] for x, _, _ in pts):
        return None, "straddling pair not adjacent in the swept grid"
    plo, phi = lo[1]/lo[2], hi[1]/hi[2]
    if phi - plo > max_gap:
        return None, (f"grid too coarse: rates {plo:.3f} -> {phi:.3f} "
                      f"gap {phi-plo:.3f} > {max_gap}")
    if not (lo_p <= plo and phi <= hi_p):
        return None, f"bracketing rates {plo:.3f}/{phi:.3f} too extreme"
    ylo, vlo = _logit(lo[1], lo[2]); yhi, vhi = _logit(hi[1], hi[2])
    D = yhi - ylo
    if abs(D) < 1e-9:
        return None, "degenerate"
    span = hi[0] - lo[0]
    frac = -ylo / D
    var = (yhi/D**2)**2*vlo + (ylo/D**2)**2*vhi
    se = span*math.sqrt(max(var, 0.0))
    x50 = lo[0] + frac*span
    if log_x:
        return (2**x50, (2**x50)*math.log(2)*se, 2), None
    return (x50, se, 2), None

def band_crossing(points, log_x=True, band=0.30, min_pts=3, max_gap=0.45):
    """Local fit over every sampled point whose rate falls within `band` of
    0.5, instead of the straddling pair alone. Uses the information already
    paid for without reaching across the curvature that makes a wide logit fit
    misspecified: the band bounds how far the fit extends, the straddling pair
    still anchors it. Falls back to strict_crossing when the band is too thin.
    Returns ((x50, se, n_used), None) or (None, reason).
    """
    pts = sorted(((math.log2(x) if log_x else x), s, t) for x, s, t in points if t > 0)
    inb = [(x, s, t) for x, s, t in pts if abs(s/t - 0.5) <= band and 0 < s < t]
    rates = [s/t for _, s, t in inb]
    # The band must hold enough points AND still straddle 0.5; a one-sided
    # band would extrapolate to the crossing rather than interpolate
    # across it, so fall back to the straddling pair instead.
    if len(inb) < min_pts or not rates or min(rates) >= 0.5 or max(rates) <= 0.5:
        return strict_crossing(points, log_x=log_x, max_gap=max_gap)
    s11 = s12 = s22 = r1 = r2 = 0.0
    for x, s, t in inb:
        y, v = _logit(s, t); w = 1.0/v
        s11 += w; s12 += w*x; s22 += w*x*x; r1 += w*y; r2 += w*x*y
    det = s11*s22 - s12*s12
    if abs(det) < 1e-18:
        return None, "degenerate band fit"
    a = ( s22*r1 - s12*r2)/det
    b = (-s12*r1 + s11*r2)/det
    if abs(b) < 1e-9:
        return None, "zero slope in band"
    va, vb, cab = s22/det, s11/det, -s12/det
    x50 = -a/b
    var = va/b**2 + a*a*vb/b**4 + 2*(-1.0/b)*(a/b**2)*cab
    se = math.sqrt(max(var, 0.0))
    if log_x:
        return (2**x50, (2**x50)*math.log(2)*se, len(inb)), None
    return (x50, se, len(inb)), None
