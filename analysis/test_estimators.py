#!/usr/bin/env python3
"""Validation suite for the crossing estimators.

Every defect in this project was found by running against a reference, never by
review. This builds the reference: synthetic binomial data drawn from a KNOWN
crossing, including a curve with the same pathology measured in the real data
(logit slopes running 21 -> 4 -> 10 across one transition, i.e. not logistic).

Five tests, numbered from 0 because the gate's own instruments are checked
before anything is concluded from them:
  0. instruments -- is the fast draw really binomial, and does this file's
                  resampler agree with `bootlib.boot`?
  1. recovery  -- does the estimator return the true crossing?
  2. coverage  -- does the interval THIS PROJECT QUOTES cover truth 95% of the
                  time? Since FINDINGS 15 that is the bootstrap PERCENTILE
                  interval, not point +- 1.96 SE. The delta and bootstrap SE
                  figures are still printed, because they are in the record,
                  but they are diagnostics now and not the pass criterion.
  3. grid      -- do two different grids over the same truth agree?
  4. bias      -- how much do the wider fits cost on non-logistic data?

Coverage is the one that matters most: fictitious SEs were the failure mode
twice, and only a replicate study detects them.

WHAT CHANGED, AND WHY (CHANGELOG 47)
------------------------------------
This file asserted nominal coverage of `point +- 1.96 * se` and reported 0.887
and 0.845 against it. That failure was honest -- the quantity really does not
cover -- but the gate went on failing for two sessions after the project had
already diagnosed it (FINDINGS 15) and moved its own reporting to percentile
intervals (`analysis/remeasure.py`, and the `percentile-coverage` gate in
`regress.py`). The gate was testing a quantity nothing quotes any more.

Four further defects in the old file, each measured rather than reviewed:

  a. `sys.path.insert(0, "/home/claude/analysis")` hardcoded one container's
     path. It is dead rather than fatal -- Python puts the script's own
     directory on `sys.path` anyway, which is why the file still ran -- but it
     is ahead of that directory, so wherever that path does exist it shadows
     the real `fitlib`. `bootcheck.py` beside it already used its own directory.
  b. Test 4 ran at the single truth b50 = 18.06. The kinked curve's steep core
     is +-0.0286 in log2(b), which is 0.73 of one grid step, so the bias of a
     local interpolator is a function of WHERE the crossing sits between grid
     points -- not a property of the estimator. Measured over that interval,
     `strict` runs +0.001 (crossing on a grid point), +0.111 (a quarter of the
     way along) and -0.107 (0.8 of the way), and which estimator has the least
     bias changes with the offset. One offset ranks the grid, not the fits.
  c. Test 4 called `window_crossing(pts)`, whose `log_x` DEFAULTS TO FALSE,
     against `strict` and `band`, which default to True. So it compared a fit in
     budget units against two fits in log2(budget) units, which adds about
     +0.068 to window's apparent bias at every offset. Now passed explicitly.
  d. Test 3 never compared two grids. Its COARSE grid, (12, 16, 20, 24, 28),
     spans a rate gap of about 0.6 and so is refused by `strict_crossing` on
     every draw of both curves -- measured, 0 of 200 accepted each -- and the
     test then printed "refusing a bad grid is correct behaviour  PASS". The
     refusal IS correct behaviour and is worth a test, but it was standing in
     for the agreement test and the agreement was never run. Split: 3a asserts
     the refusal, 3b compares the fine grid against (14, 16, 18, 20, 22), which
     is accepted on 200 of 200 draws of both curves.

WHAT CHANGED IN TEST 4, AND WHY (CHANGELOG 49)
----------------------------------------------
FINDINGS 8 recorded test 4 as "not yet trustworthy": on the synthetic kinked
curve `band` scored best (-0.003) and `strict` carried +0.041, the opposite of
the real data, where `band` showed +0.28 and `window` +0.55 against the
validated reference. Two separate defects were behind that, and CHANGELOG 47
fixed only the first:

  i.  the verdict was read off ONE crossing offset, which ranks the grid rather
      than the fits (CHANGELOG 47 swept the offset -- now test 4a);
  ii. `kinked_rate`'s segment widths were never calibrated. Its slopes (21, 4,
      10) are FINDINGS 4's measured sequence, but the widths -- 0.6 and 1.0
      logit units -- are invented, and the curve is SYMMETRIC about the
      crossing while the measured curve is not. A symmetric curve has no
      asymmetric pull on a wide fit, which is why wide fits looked cheap on it.

Test 4b calibrates the curve instead of asserting it. `analysis/slopecal.py`
measures the project's own local logit slopes from `data/v3b.csv`, the only
sweep on a consecutive-integer grid: 29 informative adjacent-integer pairs over
7 cells (n = 24, 28; L = 10..13), median slope 14.48, range 1.95 to 35.70, and
10.3% of intervals below slope 5 -- the near-flat steps FINDINGS 4 describes.
38% of the observed spread is the sampling error of 400-seed rate estimates,
so the curve's own slope sd is 5.49 rather than the raw 6.96.

The curve the test draws from is therefore the shape the data shows: piecewise
linear in logit with BREAKPOINTS AT THE INTEGER BUDGETS, where the carry
schedule changes, and one slope per interval drawn from the measured set. Each
replicate draws a fresh profile AND a fresh crossing offset, uniform across one
grid step, so the verdict is a property of the estimators under the measured
pathology rather than of one shape at one offset.

Offset-averaged MEAN bias is ~0 for all three fits -- which is the point: over
a symmetric offset distribution the single-offset biases cancel, so mean bias
at one offset was never a measure of anything. The cost of a wider fit shows up
in rms error, and the ranking there is the real-data ranking, under all three
calibrations (test 4b prints them).

Test 3b was found to pass for the wrong reason while this was being measured,
and is fixed here with its own verification. It compared ONE coarse draw
against ONE fine draw at a 3-SE threshold. On the kinked curve the two grids
carry a real systematic offset of +0.053 -- they bracket on different pairs,
and each pair has its own bias on a curve that is not logistic -- while the
per-draw spread of the difference is 0.055. The threshold was therefore wider
than the effect it was meant to catch, and the test instead fired at random on
3.0% of draws (1.2% on the logistic), measured over 500 draws of each. It now
averages 40 draws and tests the mean against a band measured over seven seeds;
the kinked band excludes zero, because the disagreement is real.

`kinked_rate` is kept, unchanged, and still carries test 2: CHANGELOG 47's
coverage bands were measured against it over seven seeds, and recalibrating the
curve under test 2 would void them. It is a documented uncalibrated curve, not
a correct one; test 4b no longer uses it for the ranking.

The draws use `random.binomialvariate` (Python 3.12+) instead of summing `t`
Bernoulli trials. Same distribution, 65x faster, which is what lets the
coverage study run at 1200 replicates instead of the 400 that FINDINGS 14
showed was underpowered. Test 0 checks the substitution before anything is
drawn from it, and checks this file's fast resampler against `bootlib.boot`
itself. `bootlib` is deliberately NOT changed: it is on the reporting path for
remeasure.py, and changing its RNG consumption would silently re-baseline every
interval the project has published (CHANGELOG 21).
"""
import argparse, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fitlib import strict_crossing, band_crossing, window_crossing
import bootlib

TRUE = 18.06
FINE = (16, 17, 18, 19, 20, 21)
SEEDS_4B = (20261219, 7, 11, 23, 31, 41, 53)    # test 4b dispersion seeds
# Each band is that calibration's seven-seed mean +- 4 x the BETWEEN-SEED sd of
# the ratio, measured at 1200 replicates per seed (CHANGELOG 49). Placeholder
# values are replaced by the measured ones below.
BANDS_4B = {
    # label: ((lo, hi) for rms(band)/rms(strict), (lo, hi) for rms(window)/rms(band))
    "per-point shrunk (CAL_SLOPES)":     ((1.14, 2.63), (1.25, 1.64)),
    "as measured (MEASURED_SLOPES)":     ((2.43, 3.38), (1.30, 1.85)),
    "uniform shrinkage (over-smoothed)": ((2.48, 3.22), (1.44, 1.96)),
}
COARSE = (14, 16, 18, 20, 22)       # accepted 200/200 on both curves
TOO_COARSE = (12, 16, 20, 24, 28)   # rate gap ~0.6: refused on every draw


# ---------------------------------------------------------------- curves
def logistic_rate(b, b50=TRUE, slope=8.0):
    return 1.0 / (1.0 + math.exp(-slope * (math.log2(b) - math.log2(b50))))


def kinked_rate(b, b50=TRUE, segs=((0.6, 21.0), (1.0, 4.0), (10.0, 10.0))):
    """Piecewise-linear in logit space, mirroring the measured pathology.
    segs = ((width_in_logit_units, slope), ...) outward from the crossing."""
    x = math.log2(b) - math.log2(b50)
    y, rem = 0.0, abs(x)
    for width, slope in segs:
        step = min(rem, width / slope)
        y += step * slope
        rem -= step
        if rem <= 0:
            break
    y = math.copysign(y, x)
    return 1.0 / (1.0 + math.exp(-y))


# Local logit slopes measured from data/v3b.csv by analysis/slopecal.py: every
# pair of adjacent integer budgets, over every swept cell, whose two rates are
# both informative (0 < solves < seeds). Re-derive with
#   python3 analysis/slopecal.py data/v3b.csv
MEASURED_SLOPES = (1.95, 3.13, 4.38, 7.16, 7.79, 8.61, 10.86, 11.08, 11.40,
                   11.45, 11.66, 11.99, 12.70, 12.78, 14.48, 14.75, 15.15,
                   15.20, 16.28, 16.59, 16.60, 17.30, 17.84, 18.59, 19.08,
                   23.09, 23.15, 24.59, 35.70)

# The same slopes with each shrunk toward the mean by its own sampling variance
# (weight var_curve / (var_curve + se^2)), then the whole set rescaled about the
# mean so its variance equals the noise-corrected variance of the measurement
# (the rescaling is about the shrunk set's own mean, 13.96, not the raw 14.32).
# Per-point first, because uniform shrinkage pulls in the two flat steps -- which
# are measured to 1.3 and are the pathology -- as hard as it pulls in the two
# noisiest slopes, whose SEs are 9.8 and 10.3.
CAL_SLOPES = (0.66, 1.97, 6.35, 8.65, 10.78, 11.16, 11.51, 11.56, 11.62, 11.77,
              11.82, 11.94, 12.58, 12.76, 14.47, 14.60, 14.85, 15.26, 15.54,
              16.15, 16.72, 17.43, 18.09, 18.16, 18.95, 19.49, 22.71, 23.40,
              23.96)

# Uniform shrinkage, kept as the sensitivity case rather than used: it is
# measurably over-smoothed. Under it the real-data figures (band +0.28, window
# +0.55) are tail events at p = 0.016 and 0.0013, against 0.062..0.074 and
# 0.017..0.019 under the other two sets. Its slope floor is 4.56 -- no flat step
# survives it, and the flat steps are the pathology.
CAL_SLOPES_UNIFORM = (4.56, 5.49, 6.48, 8.67, 9.17, 9.82, 11.59, 11.76, 12.01,
                      12.06, 12.22, 12.48, 13.05, 13.11, 14.44, 14.66, 14.97,
                      15.01, 15.87, 16.11, 16.12, 16.67, 17.10, 17.69, 18.08,
                      21.24, 21.29, 22.42, 31.20)

CURVE_LO, CURVE_HI = 4, 64      # integer budgets the drawn curve spans


def piecewise_curve(b50, slopes, lo=CURVE_LO, hi=CURVE_HI):
    """rate(b) for a curve that is piecewise linear in logit with breakpoints at
    the INTEGER budgets -- where the carry schedule changes, which is what makes
    the real curve piecewise (FINDINGS 4) -- and logit = 0 exactly at b50.
    slopes[i] is d logit / d log2(b) on the interval [lo+i, lo+i+1]."""
    xs = [math.log2(b) for b in range(lo, hi + 1)]
    x0 = math.log2(b50)

    def rate(b):
        x = math.log2(b)
        a, z = (x0, x) if x >= x0 else (x, x0)
        tot = 0.0
        for i in range(len(xs) - 1):
            seg = min(z, xs[i + 1]) - max(a, xs[i])
            if seg > 0:
                tot += seg * slopes[i % len(slopes)]
        y = tot if x >= x0 else -tot
        return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, y))))

    return rate


def draw_profile(rng, slopes=CAL_SLOPES, n=CURVE_HI - CURVE_LO):
    """One curve's worth of per-interval slopes, drawn from the measured set."""
    return [rng.choice(slopes) for _ in range(n)]


def draw(budgets, rate_fn, seeds, rng):
    return [(b, rng.binomialvariate(seeds, rate_fn(b)), seeds) for b in budgets]


def unwrap(r):
    """strict_crossing returns (result, reason); the others return result."""
    if isinstance(r, tuple) and len(r) == 2 and (r[0] is None or isinstance(r[0], tuple)):
        return r[0]
    return r


def fast_boot(points, fn, B, rng, ci=0.95):
    """bootlib.boot with binomialvariate draws. Verified against bootlib.boot
    in test 0; see the module docstring for why bootlib itself is untouched."""
    vals = []
    for _ in range(B):
        rs = [(b, rng.binomialvariate(t, s / t if t else 0.0), t) for b, s, t in points]
        v = unwrap(fn(rs))
        if v:
            vals.append(v[0])
    if len(vals) < 20:
        return None
    vals.sort()
    m = sum(vals) / len(vals)
    se = math.sqrt(sum((v - m) ** 2 for v in vals) / (len(vals) - 1))
    a = (1 - ci) / 2
    lo = vals[max(0, int(a * len(vals)) - 1)]
    hi = vals[min(len(vals) - 1, int((1 - a) * len(vals)))]
    return se, lo, hi


# ---------------------------------------------------------------- test 0
def test_instruments(rng, verbose=True):
    """Verify the two substitutions this file makes before drawing conclusions
    from them. A gate that passes for the wrong reason is worse than one that
    fails honestly, and that applies to the gate's own instruments first."""
    fails = []
    print("\n=== test 0: instruments ===")

    # 0a. binomialvariate against the exact binomial, and against Bernoulli sums
    n, p, N = 800, 0.47, 20000
    a = [rng.binomialvariate(n, p) for _ in range(N)]
    ma = sum(a) / N
    sa = math.sqrt(sum((v - ma) ** 2 for v in a) / (N - 1))
    ex_m, ex_s = n * p, math.sqrt(n * p * (1 - p))
    z = (ma - ex_m) / (ex_s / math.sqrt(N))
    ok = abs(z) < 4 and abs(sa / ex_s - 1) < 0.03
    print(f"  0a binomialvariate : mean {ma:.2f} vs exact {ex_m:.2f} (z {z:+.2f}), "
          f"sd {sa:.3f} vs exact {ex_s:.3f}   {'PASS' if ok else 'FAIL'}")
    if not ok:
        fails.append("binomialvariate does not match Binomial(800, 0.47)")

    b = [sum(rng.random() < p for _ in range(n)) for _ in range(2000)]
    mb = sum(b) / len(b)
    sb = math.sqrt(sum((v - mb) ** 2 for v in b) / (len(b) - 1))
    zb = (ma - mb) / math.sqrt(sa * sa / N + sb * sb / len(b))
    ok = abs(zb) < 4 and abs(sa / sb - 1) < 0.05
    print(f"  0b vs Bernoulli sum: mean {ma:.2f} vs {mb:.2f} (z {zb:+.2f}), "
          f"sd ratio {sa/sb:.3f}   {'PASS' if ok else 'FAIL'}")
    if not ok:
        fails.append("binomialvariate differs from summing Bernoulli trials")

    # 0d. the drawn curve must be the curve it was asked for: logit 0 at b50,
    # and each integer interval's local logit slope equal to the slope given.
    # The bias ranking in test 4b is read off this generator, so it is checked
    # before anything is drawn from it.
    sl = draw_profile(rng)
    b50 = 18.37
    f = piecewise_curve(b50, sl)
    d0 = abs(f(b50) - 0.5)
    worst = 0.0
    for i, b in enumerate(range(16, 22)):
        y1 = math.log(f(b) / (1 - f(b)))
        y2 = math.log(f(b + 1) / (1 - f(b + 1)))
        got = (y2 - y1) / (math.log2(b + 1) - math.log2(b))
        want = sl[b - CURVE_LO]
        if b < b50 < b + 1:
            continue        # the crossing splits this interval; slope still holds
        worst = max(worst, abs(got - want))
    mono = all(f(b) < f(b + 1) for b in range(10, 40))
    ok = d0 < 1e-12 and worst < 1e-9 and mono
    print(f"  0d curve factory   : |rate(b50) - 0.5| {d0:.2e}, worst recovered"
          f" slope error {worst:.2e}, monotone {mono}   {'PASS' if ok else 'FAIL'}")
    if not ok:
        fails.append(f"piecewise_curve does not reproduce its own slopes"
                     f" ({d0:.2e}, {worst:.2e}, monotone={mono})")

    # 0c. fast_boot against bootlib.boot on the same counts
    dl = dh = 0.0
    reps = 12
    for i in range(reps):
        pts = draw(FINE, kinked_rate, 800, rng)
        br = bootlib.boot(pts, strict_crossing, B=200, seed=1000 + i)
        fb = fast_boot(pts, strict_crossing, 200, random.Random(2000 + i))
        if br.lo is None or fb is None:
            continue
        dl += abs(fb[1] - br.lo)
        dh += abs(fb[2] - br.hi)
    dl /= reps
    dh /= reps
    # 0.030, from dispersion rather than taste: seven seeds give mean |lo diff|
    # 0.0162 +- 0.0027 and |hi diff| 0.0126 +- 0.0031 at 12 replicates, so
    # mean + 4 sd is 0.027 and 0.025. The old 0.02 was below the mean + 2 sd and
    # fired on 2 of 9 seeds -- CHANGELOG 23 again (CHANGELOG 49). What this must
    # exclude is a SYSTEMATIC difference between the two resamplers, which would
    # be of the order of the interval's own width (~0.19), not of 0.03; two
    # bootstraps of 200 resamples each differ by this much from Monte Carlo
    # error alone.
    ok = dl < 0.030 and dh < 0.030
    print(f"  0c fast_boot       : mean |lo diff| {dl:.4f}, mean |hi diff| {dh:.4f} "
          f"over {reps} replicates (B=200)   {'PASS' if ok else 'FAIL'}")
    if not ok:
        fails.append(f"fast_boot disagrees with bootlib.boot: {dl:.4f}/{dh:.4f}")
    return fails


# ---------------------------------------------------------------- test 2
def coverage(name, rate_fn, rng, reps, B, seeds, expect):
    """Coverage of the quoted interval, with the retired ones as diagnostics.
    `expect` = (lo, hi) band for percentile coverage, measured not chosen."""
    dh = dt = bh = ph = bt = 0
    dse = bse = 0.0
    errs = []
    brackets = {}
    se_err = []
    for _ in range(reps):
        pts = draw(FINE, rate_fn, seeds, rng)
        r = unwrap(strict_crossing(pts))
        if not r:
            continue
        dt += 1
        err = r[0] - TRUE
        errs.append(err)
        dse += r[1]
        se_err.append((abs(err), r[1]))
        dh += abs(err) <= 1.96 * r[1]
        lo = max((b for b, s, t in pts if s / t < 0.5), default=None)
        hi = min((b for b, s, t in pts if s / t >= 0.5), default=None)
        if lo is not None and hi is not None:
            brackets.setdefault((lo, hi), []).append(err)
        fb = fast_boot(pts, strict_crossing, B, rng)
        if fb:
            bt += 1
            bse += fb[0]
            bh += abs(err) <= 1.96 * fb[0]
            ph += fb[1] <= TRUE <= fb[2]
    if not dt or not bt:
        print(f"  2 coverage : no usable replicates   FAIL")
        return ["coverage study produced no usable replicates"]

    rms = math.sqrt(sum(e * e for e in errs) / len(errs))
    bias = sum(errs) / len(errs)
    cov_d, cov_b, cov_p = dh / dt, bh / bt, ph / bt
    half = 1.96 * math.sqrt(cov_p * (1 - cov_p) / bt)

    # mechanism: how much of the error variance is BETWEEN bracketing pairs,
    # and does the quoted SE shrink exactly where the error grows?
    gm = bias
    within = between = 0.0
    for k, v in brackets.items():
        w = len(v) / len(errs)
        mv = sum(v) / len(v)
        within += w * (sum((x - mv) ** 2 for x in v) / len(v))
        between += w * (mv - gm) ** 2
    tot = within + between
    n = len(se_err)
    mx = sum(x for x, _ in se_err) / n
    my = sum(y for _, y in se_err) / n
    cov_xy = sum((x - mx) * (y - my) for x, y in se_err) / n
    sx = math.sqrt(sum((x - mx) ** 2 for x, _ in se_err) / n)
    sy = math.sqrt(sum((y - my) ** 2 for _, y in se_err) / n)
    corr = cov_xy / (sx * sy) if sx and sy else float("nan")

    lo_e, hi_e = expect
    ok = lo_e <= cov_p <= hi_e
    # A band whose top is below nominal is a LOCKED KNOWN RESIDUAL, not a clean
    # bill of health: say so on the line, so nobody reads PASS as "covers 0.95".
    verdict = ("PASS" if ok else "FAIL") if hi_e >= 0.95 else \
              ("PASS (KNOWN RESIDUAL, not nominal)" if ok else "FAIL")
    print(f"  2 coverage : percentile {cov_p:.3f} +- {half:.3f} of {bt} replicates"
          f"   (want {lo_e:.2f}..{hi_e:.2f})   {verdict}")
    print(f"              retired diagnostics: delta SE {cov_d:.3f}, bootstrap SE"
          f" {cov_b:.3f}  (neither is quoted; FINDINGS 15)")
    print(f"              mean SE delta {dse/dt:.4f} / boot {bse/bt:.4f}"
          f" / empirical rms {rms:.4f}   -> the SE magnitude was never the defect")
    print(f"              mean bias {bias:+.4f} = {bias/rms:+.2f} rms;"
          f" between-bracket share of variance {100*between/tot:.0f}%;"
          f" corr(|err|, SE) {corr:+.2f}")
    if not ok:
        return [f"{name}: percentile coverage {cov_p:.3f} outside {lo_e:.2f}..{hi_e:.2f}"]
    return []


# ---------------------------------------------------------------- test 1
def recovery(name, rate_fn, rng, reps, seeds, band):
    """Does the estimator return the true crossing, over `reps` draws?

    This was one draw against `|err| < 3 * se`, which cannot work on a curve
    whose estimator is biased: on the kinked curve the bias is +0.047 and the
    SE is 0.032, so three SEs is 1.5 biases and the test failed at random on
    10 of 100 draws -- measured. The mean over `reps` draws is compared
    against a band measured over seven seeds instead, and the kinked band is
    centred on the KNOWN BIAS, not on zero. A band centred on zero there would
    be a gate the project knows to be false.
    """
    errs = []
    refused = 0
    for _ in range(reps):
        r = unwrap(strict_crossing(draw(FINE, rate_fn, seeds, rng)))
        if r:
            errs.append(r[0] - TRUE)
        else:
            refused += 1
    if len(errs) < max(5, reps // 2):
        print(f"  1 recovery : {refused} of {reps} draws refused a usable grid"
              f"   FAIL")
        return [f"{name}: recovery refused {refused} of {reps} usable grids"]
    m = sum(errs) / len(errs)
    se = math.sqrt(sum((e - m) ** 2 for e in errs) / (len(errs) - 1) / len(errs))
    lo, hi = band
    ok = lo <= m <= hi
    print(f"  1 recovery : mean err {m:+.4f} +- {se:.4f} over {len(errs)} draws"
          f"   (want {lo:+.3f}..{hi:+.3f})   {'PASS' if ok else 'FAIL'}")
    if not ok:
        return [f"{name}: mean recovery error {m:+.4f} outside"
                f" {lo:+.3f}..{hi:+.3f}"]
    return []


# ---------------------------------------------------------------- test 3b
def grid_agreement(name, rate_fn, rng, reps, seeds, band):
    """Mean difference between the two accepted grids over `reps` draws.

    This was one draw per curve against a 3-SE threshold, which measured
    nothing: on the kinked curve the per-draw spread is 0.055 and the real
    offset is +0.053, so the threshold is wider than the effect, and the test
    fired at random on 3.0% of draws (1.2% on the logistic) -- measured over
    500 draws of each. A gate with a 4% false-failure rate across two curves is
    not a gate; a single draw of a quantity whose noise exceeds its signal
    cannot be one either. The mean over `reps` draws has an SE of about
    0.055/sqrt(reps), which at the default 40 resolves the offset.
    """
    diffs = []
    refused = 0
    for _ in range(reps):
        x = unwrap(strict_crossing(draw(COARSE, rate_fn, seeds, rng)))
        y = unwrap(strict_crossing(draw(FINE, rate_fn, seeds, rng)))
        if x and y:
            diffs.append(x[0] - y[0])
        else:
            refused += 1
    if len(diffs) < max(10, reps // 2):
        print(f"  3b grid    : {refused} of {reps} draws refused a grid meant to"
              f" be usable   FAIL")
        return [f"{name}: {refused} of {reps} draws refused a usable grid"]
    m = sum(diffs) / len(diffs)
    sd = math.sqrt(sum((d - m) ** 2 for d in diffs) / (len(diffs) - 1))
    se = sd / math.sqrt(len(diffs))
    lo, hi = band
    ok = lo <= m <= hi
    print(f"  3b grid    : mean coarse - fine {m:+.4f} +- {se:.4f} over"
          f" {len(diffs)} draws (per-draw sd {sd:.4f})"
          f"   (want {lo:+.3f}..{hi:+.3f})   {'PASS' if ok else 'FAIL'}")
    if refused:
        print(f"              {refused} of {reps} draws refused a grid")
    if not ok:
        return [f"{name}: mean grid difference {m:+.4f} outside"
                f" {lo:+.3f}..{hi:+.3f}"]
    return []


# ---------------------------------------------------------------- test 4
def bias_sweep(rng, reps, seeds, offsets):
    """Bias of each estimator as the crossing moves between grid points 18 and
    19. One offset cannot rank the estimators -- see the module docstring (b)."""
    print("\n=== test 4a: bias across the grid interval (diagnostic: one offset"
          " cannot rank the fits) ===")
    core = 0.6 / 21.0
    step = math.log2(19) - math.log2(18)
    print(f"  the kinked curve's steep core is +-{core:.4f} in log2(b);"
          f" one grid step at b=18 is {step:.4f},")
    print(f"  so the core spans {2*core/step:.2f} grid steps and the bias below is a"
          f" function of the offset, not of the estimator.")
    print(f"  all three fits in log2(budget) units (window_crossing defaults to"
          f" log_x=False; passed explicitly)")
    print(f"\n  b50     frac    strict      band    window   least bias")
    table = {}
    for b50 in offsets:
        acc = {"strict": [], "band": [], "window": []}
        for _ in range(reps):
            pts = draw(FINE, lambda b: kinked_rate(b, b50=b50), seeds, rng)
            for k, fn in (("strict", lambda p: strict_crossing(p)),
                          ("band", lambda p: band_crossing(p)),
                          ("window", lambda p: window_crossing(p, log_x=True))):
                e = unwrap(fn(pts))
                if e:
                    acc[k].append(e[0] - b50)
        means = {k: (sum(v) / len(v) if v else float("nan")) for k, v in acc.items()}
        table[b50] = means
        frac = (math.log2(b50) - math.log2(18)) / step
        best = min(means, key=lambda k: abs(means[k]))
        print(f"  {b50:6.2f}  {frac:5.2f}  " +
              "  ".join(f"{means[k]:+8.4f}" for k in ("strict", "band", "window")) +
              f"   {best}")

    fails = []
    winners = {min(m, key=lambda k: abs(m[k])) for m in table.values()}
    on_grid = abs(table[offsets[0]]["strict"])
    worst = max(abs(m["strict"]) for m in table.values())
    print(f"\n  strict: |bias| {on_grid:.4f} with the crossing on a grid point,"
          f" {worst:.4f} at worst across the interval")
    print(f"  least-biased estimator over the sweep: {sorted(winners)}"
          f"  -> {'no estimator dominates' if len(winners) > 1 else 'ONE DOMINATES'}")
    if on_grid > 0.02:
        fails.append(f"strict bias {on_grid:.4f} on a grid point, expected < 0.02")
    if worst < 0.08:
        fails.append(f"strict worst-case bias {worst:.4f} across the interval,"
                     f" expected > 0.08 -- the grid dependence has gone, which"
                     f" means the curve or the grid changed")
    if len(winners) < 2:
        fails.append("one estimator is least-biased at every offset; the old"
                     " single-offset test would then have been sound, so"
                     " something about the curve or grid has changed")
    return fails



# ---------------------------------------------------------------- test 4b
def bias_family(rng_seed, reps, seeds, sets, bands, real=(("band", 0.28), ("window", 0.55))):
    """Rank the estimators over the MEASURED pathology instead of one curve at
    one offset. Each replicate draws a fresh per-interval slope profile and a
    fresh crossing, uniform across one grid step, so neither the shape nor the
    offset is a free choice of this file's.

    `sets` = ((label, slopes, is_primary), ...); `bands` = {label: ((lo, hi) for
    rms(band)/rms(strict), (lo, hi) for rms(window)/rms(band))}, each measured
    over seven seeds as mean +- 4 x the BETWEEN-SEED sd (CHANGELOG 49)."""
    print("\n=== test 4b: rms error over the measured-slope curve family ===")
    step = math.log2(19) - math.log2(18)
    print(f"  per replicate: b50 uniform over one grid step (18 -> 19,"
          f" {step:.4f} in log2 b), slopes drawn per integer interval")
    print(f"  {reps} replicates x {len(SEEDS_4B)} seeds x {seeds} trials per budget,"
          f" window_crossing with log_x=True")
    fails = []
    for label, slopes, primary in sets:
        per_seed = []
        tails = {k: [] for k, _ in real}
        for s in SEEDS_4B:
            rng = random.Random(rng_seed ^ s)
            acc = {"strict": [], "band": [], "window": []}
            ref = {"strict": 0, "band": 0, "window": 0}
            for _ in range(reps):
                b50 = 2 ** (math.log2(18) + rng.random() * step)
                f = piecewise_curve(b50, draw_profile(rng, slopes))
                pts = [(b, rng.binomialvariate(seeds, f(b)), seeds) for b in FINE]
                for k, fn in (("strict", lambda q: strict_crossing(q)),
                              ("band", lambda q: band_crossing(q)),
                              ("window", lambda q: window_crossing(q, log_x=True))):
                    e = unwrap(fn(pts))
                    if e:
                        acc[k].append(e[0] - b50)
                    else:
                        ref[k] += 1
            row = {}
            for k, v in acc.items():
                n = len(v)
                row[k] = (sum(v) / n, math.sqrt(sum(e * e for e in v) / n), ref[k] / reps)
                if k in tails:
                    thr = dict(real)[k]
                    tails[k].append(sum(abs(e) >= thr for e in v) / n)
            per_seed.append(row)

        def ms(vals):
            m = sum(vals) / len(vals)
            sd = math.sqrt(sum((v - m) ** 2 for v in vals) / (len(vals) - 1))
            return m, sd

        print(f"\n  calibration: {label}{'   (primary)' if primary else ''}")
        for k in ("strict", "band", "window"):
            rm, rsd = ms([r[k][1] for r in per_seed])
            bm, bsd = ms([r[k][0] for r in per_seed])
            print(f"    {k:<7} rms {rm:.4f} +- {rsd:.4f}   mean bias {bm:+.4f}"
                  f" +- {bsd:.4f}   refused {sum(r[k][2] for r in per_seed)/len(per_seed):.3f}")
            if primary and abs(bm) > 0.03:
                fails.append(f"{k}: offset-averaged mean bias {bm:+.4f} exceeds"
                             f" 0.03 on the primary calibration")
        rbs, sbs = ms([r["band"][1] / r["strict"][1] for r in per_seed])
        rwb, swb = ms([r["window"][1] / r["band"][1] for r in per_seed])
        (lo1, hi1), (lo2, hi2) = bands[label]
        for name, got, sd, lo, hi in (("band/strict", rbs, sbs, lo1, hi1),
                                      ("window/band", rwb, swb, lo2, hi2)):
            ok = lo <= got <= hi
            print(f"    rms {name:<12} {got:.3f} +- {sd:.3f}"
                  f"   (want {lo:.2f}..{hi:.2f})   {'PASS' if ok else 'FAIL'}")
            if not ok:
                fails.append(f"{label}: rms {name} {got:.3f} outside {lo:.2f}..{hi:.2f}")
        for k, thr in real:
            pm, _ = ms(tails[k])
            print(f"    P(|err| >= {thr:.2f}, the real-data {k} figure) = {pm:.4f}")
            if primary and pm < 0.005:
                fails.append(f"{label}: the curve family makes the real-data {k}"
                             f" figure of {thr:.2f} a p={pm:.4f} event; it no"
                             f" longer reproduces the measured pathology")
    print("\n  the ordering rms(strict) < rms(band) < rms(window) is the real-data"
          "\n  ordering (FINDINGS 7/8: band +0.28, window +0.55 against the"
          "\n  reference). It holds under every calibration above; the MAGNITUDES"
          "\n  do not, which is why each calibration carries its own band.")
    return fails


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=1200,
                    help="coverage replicates (FINDINGS 14: 400 is underpowered)")
    ap.add_argument("--B", type=int, default=200, help="bootstrap resamples")
    ap.add_argument("--seeds", type=int, default=800, help="trials per budget")
    ap.add_argument("--bias-reps", type=int, default=400)
    ap.add_argument("--bias-seeds", type=int, default=4000)
    ap.add_argument("--recovery-reps", type=int, default=20,
                    help="draws per curve in test 1; its bands were measured "
                         "at 20 and are reps-dependent")
    ap.add_argument("--grid-reps", type=int, default=40,
                    help="draws per curve in test 3b; its bands were measured "
                         "at 40 and are reps-dependent")
    ap.add_argument("--family-reps", type=int, default=1200,
                    help="replicates per seed in test 4b; the bands in BANDS_4B "
                         "were measured at 1200 and are reps-dependent")
    ap.add_argument("--skip-instruments", action="store_true")
    ap.add_argument("--seed", type=int, default=20261219,
                    help="FINDINGS 14: one 400-rep run was reported as a "
                         "measurement when it was noise. Vary this.")
    a = ap.parse_args()

    rng = random.Random(a.seed)
    FAIL = []

    if not a.skip_instruments:
        FAIL += test_instruments(rng)

    # Bands measured, not chosen. Seven seeds x 1200 replicates each, 8400 in all
    # (20261219, 7, 11, 23, 31, 41, 53):
    #   logistic  0.950 0.944 0.952 0.959 0.960 0.943 0.951   mean 0.951
    #   kinked    0.900 0.892 0.912 0.896 0.904 0.876 0.894   mean 0.896
    # Each band is that mean +- 4 x the BETWEEN-SEED sd, not +- 4 x the binomial
    # SE of one run: measured, the between-seed sd is 0.0115 against a binomial
    # SE of 0.0086, so the run-to-run spread is wider than one run's own error
    # bar implies and a band drawn from the latter is too tight.
    #
    # Two earlier attempts, both recorded because both were the same mistake:
    # 0.84..0.91, taken from FINDINGS 15's single 600-rep figure of 0.873, failed
    # on seed 11 at 0.912; 0.866..0.936, from five seeds and the binomial SE, left
    # seed 41 at 0.876 only 1.2 SE clear of the floor. Thresholds drawn from one
    # run, or from a dispersion estimate narrower than the thing it bounds, are
    # hair-trigger -- CHANGELOG 23 (CHANGELOG 47).
    #
    # The kinked band is two-sided on purpose. 0.901 is a KNOWN RESIDUAL, not a
    # pass mark: the +0.049 bias (about 0.57 rms) drags coverage below nominal
    # whatever the interval is built from, and no interval construction fixes a
    # biased estimator (FINDINGS 15). A move in EITHER direction means something
    # changed and should be looked at.
    # The third entry is test 2's percentile-coverage band, the fourth is test
    # 3b's band on the MEAN coarse-minus-fine difference (CHANGELOG 49): seven
    # seeds x 40 draws, mean +- 4 x the between-seed sd, rounded outward.
    #   logistic  -0.022 +0.007 -0.007 -0.001 +0.006 -0.012 -0.012  sd 0.0105
    #   kinked    +0.042 +0.057 +0.042 +0.043 +0.062 +0.051 +0.037  sd 0.0092
    # The kinked band EXCLUDES ZERO on purpose: the two grids really do
    # disagree there, by about one quoted SE, because they bracket on different
    # pairs and each pair carries its own bias on a curve that is not logistic.
    # Fifth entry: test 1's band on the MEAN recovery error over 20 draws,
    # seven seeds, mean +- 4 x the between-seed sd (CHANGELOG 49).
    #   logistic  -0.013 -0.009 -0.008 +0.011 +0.002 +0.007 -0.011  sd 0.0096
    #   kinked    +0.043 +0.046 +0.044 +0.054 +0.053 +0.058 +0.044  sd 0.0059
    curves = (("logistic", logistic_rate, (0.92, 0.99), (-0.048, 0.036),
               (-0.041, 0.035)),
              ("kinked (as measured)", kinked_rate, (0.85, 0.94), (0.011, 0.084),
               (0.025, 0.073)))

    for name, rate_fn, expect, grid_band, rec_band in curves:
        print(f"\n=== curve: {name}   true b50 = {TRUE} ===")

        # 1. recovery, averaged over draws rather than read off one
        FAIL += recovery(name, rate_fn, rng, a.recovery_reps, 4000, rec_band)

        # 2. coverage of the interval this project quotes
        FAIL += coverage(name, rate_fn, rng, a.reps, a.B, a.seeds, expect)

        # 3a. the too-coarse grid must be refused
        r, why = strict_crossing(draw(TOO_COARSE, rate_fn, 4000, rng))
        ok = r is None
        print(f"  3a refusal : {TOO_COARSE} -> "
              f"{'refused: ' + why.split(':')[0] if r is None else 'ACCEPTED'}"
              f"   {'PASS' if ok else 'FAIL'}")
        if not ok:
            FAIL.append(f"{name}: accepted a grid spanning a rate gap of ~0.6")

        # 3b. the two accepted grids, over repeated draws rather than one.
        FAIL += grid_agreement(name, rate_fn, rng, a.grid_reps, 4000, grid_band)

    # 4a. bias across the grid interval, on the uncalibrated kinked curve --
    #     kept as the evidence that one offset ranks the grid, not the fits.
    FAIL += bias_sweep(rng, a.bias_reps, a.bias_seeds,
                       (18.00, 18.06, 18.15, 18.25, 18.35, 18.50, 18.65, 18.80))

    # 4b. the verdict: rms error over the measured-slope curve family.
    FAIL += bias_family(a.seed, a.family_reps, a.bias_seeds,
                        (("per-point shrunk (CAL_SLOPES)", CAL_SLOPES, True),
                         ("as measured (MEASURED_SLOPES)", MEASURED_SLOPES, False),
                         ("uniform shrinkage (over-smoothed)", CAL_SLOPES_UNIFORM, False)),
                        BANDS_4B)

    print()
    if FAIL:
        print(f"{len(FAIL)} FAILURE(S)")
        for f in FAIL:
            print(f"  - {f}")
    else:
        print("ALL TESTS PASS")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
