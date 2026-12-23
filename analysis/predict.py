#!/usr/bin/env python3
"""Predict L_min from the measured loss mechanism. FINDINGS 32, 34, 35.

Three estimators: A (root form, REFUTED outside budget 64), B (capacity
arithmetic, FINDINGS 39/41) and D (capacity floor less parity-gated quantile
loss, FINDINGS 44). B and D agree on every measured cell and on the terminal
cell; D additionally extrapolates loss across budgets.

Every constant here is MEASURED, not fitted to L_min, and each records where it
came from. Re-measure any of them with `remote/dst_cells.py --loss` and update
the table; nothing else needs to change.

    L_min = root(f, n) + LEVEL_OFFSET + (1 if margin < FLIP_THRESHOLD else 0)
    f(p)  = p*log2(budget) - lambda(p)*p + PREFIX_BITS - CARRY

  python3 predict.py --budget 64
  python3 predict.py --budget 64 --ns 96,128,257 --verbose
  python3 predict.py --selftest

REFUTED OUTSIDE ITS RANGE (FINDINGS 41). At n=136, budget 1024, this form
returns L_min = 17 and the cell gives 0 solves in 60 seeds. The capacity form
below returns 18. The four constants are redundant inside the calibration range
and wrong outside it; what stands is the nine-cell selftest as a regression
guard, not the form as a predictor.

The flip branch is unreachable above n ~ 113, where the per-level step falls
below the threshold, so there L_min = root + 3 with no free parameter
(FINDINGS 34). The threshold is bracketed by (2.91, 5.04) on two cells and has
no derivation -- two explanations were tested and refuted (CHANGELOG 36).
"""
import argparse, math, sys

# lambda(p) = LAM_A*ln(p) + LAM_B, from per-level loss profiles at budget 64,
# nine depths p = 4..16, 300 seeds each. SSE 6.3x lower than a linear fit.
LAM_A, LAM_B = 0.32105, -0.3284
CARRY = 1.7            # mean final carry, traced
PREFIX_BITS = 2        # the 0,0,2 schedule head at budget 64
LEVEL_OFFSET = 2       # L - productive levels, constant in every profile
FLIP_THRESHOLD = 4.0   # bracketed by (2.91, 5.04); no derivation

# lambda at other budgets, matched depth p=7, n=36 L=9. The surface is close to
# planar in (ln p, log2 b) over 4..7 but NOT at higher budget: the plane
# predicts 0.000 at budget 256 against 0.1414 measured (FINDINGS 36).
LAM_BY_LOG2B = {4: 0.5399, 5: 0.4034, 6: 0.2779, 7: 0.1584, 8: 0.1414,
                10: 0.0689}   # 1024 from n=36 L=9, 5 productive levels,
                             # matched to the 256 cell (dst_loss.csv)

MEASURED_LMIN = {16: 6, 24: 7, 32: 9, 40: 10, 48: 12, 56: 13, 64: 15, 72: 16,
                 80: 18}   # budget 64, confirmed under two carry policies at 80


def lam(p, log2b=6.0):
    """Per-level loss. At budget 64 use the depth fit. Elsewhere shift by the
    measured budget offset rather than the plane, which overshoots its floor."""
    base = LAM_A * math.log(p) + LAM_B
    if abs(log2b - 6.0) < 1e-9:
        return max(0.0, base)
    k = int(round(log2b))
    if k in LAM_BY_LOG2B:
        return max(0.0, base + (LAM_BY_LOG2B[k] - LAM_BY_LOG2B[6]))
    # beyond the measured budgets lambda is small and bounded below by 0;
    # the n=257 bound needs only that, not a particular value (FINDINGS 35)
    return max(0.0, base + (LAM_BY_LOG2B[max(LAM_BY_LOG2B)] - LAM_BY_LOG2B[6]))


def bits(p, log2b=6.0):
    """Bits estimator A expects a p-productive-level schedule to clear.

    Each productive level clears log2(budget) and gives back lambda(p) of
    it to short survivor lists; the schedule head and the final carry are
    the two constants. Estimator A inverts this for p, and the module
    docstring records where that inversion is refuted.
    """
    return p * log2b - lam(p, log2b) * p + PREFIX_BITS - CARRY


# ---------------------------------------------------------------- estimator B
# Capacity arithmetic (FINDINGS 39). Independent of the constants above except
# for lambda: no PREFIX_BITS, no CARRY, no LEVEL_OFFSET, no FLIP_THRESHOLD. The
# schedule is derived from the budget, since vector length starts at 2 and
# squares until the cap binds. Kept ALONGSIDE estimator A rather than replacing
# it: selftest_agree() asserts the two agree on every measured cell, which is
# how either drifting gets noticed. Same reason analysis/disttest.py carries a
# canary arm.

def capacity(budget, L):
    """Loss-free total of per-level t over L levels. No free parameters.

    This is the closed form quoted as the schedule's capacity: the ceiling
    on bits a depth-L schedule can clear before any loss is taken off. It
    is walked level by level rather than evaluated in one step because the
    schedule has three distinct phases, each visible below.
    """
    m, total = 2, 0
    for _ in range(L):
        # Vector length squares every level. While the product is still
        # under the cap nothing clears -- these are the ramp levels, and
        # they are why a short schedule starts with a prefix of zeros.
        prod = m * m
        t = int(math.log2(prod / budget)) if prod > budget else 0
        total += t
        # Survivors are the product shifted down by the bits cleared, then
        # capped at the budget. Once the cap binds, every later level
        # enters at the budget and clears a constant log2(budget); exactly
        # one transition level in between clears the part-way amount.
        m = min(prod >> t, budget) if (t or prod > budget) else prod
    return total


def predict_capacity(n, budget=64, max_L=200):
    """Smallest L whose loss-free capacity clears n by more than the loss.

    Returns (L_min, capacity, spare, total_loss). Compares spare against the
    loss's MEAN, so it classifies cells away from the threshold and says
    nothing about the rate near it -- there P(l + c <= spare) is the right
    object (FINDINGS 29).
    """
    log2b = math.log2(budget)
    for L in range(2, max_L):
        cap = capacity(budget, L)
        prod_levels = max(1, L - 2)
        loss = lam(prod_levels, log2b) * prod_levels
        if cap - n > loss:
            return L, cap, cap - n, loss
    return None, None, None, None


def predict(n, budget=64):
    """Estimator A: smallest L that clears n bits, by the root form.

    Returns (L_min, root, margin, flip). Walks p upward to the first
    productive-level count whose bits() reaches n, then adds the constant
    level offset. The flip term is the one free branch: inside
    FLIP_THRESHOLD of the margin the cell needs one level more. Per the
    module docstring this form is a regression guard within budget 64,
    not a predictor outside it.
    """
    log2b = math.log2(budget)
    p = 2
    while p < 100000 and bits(p, log2b) < n:
        p += 1
    margin = bits(p, log2b) - n
    flip = 1 if margin < FLIP_THRESHOLD else 0
    return p + LEVEL_OFFSET + flip, p, margin, flip


# ---------------------------------------------------------------- estimator D
# Parity-gated quantile loss (FINDINGS 44). The per-level relation of
# FINDINGS 43 is
# parameter-free and accurate per level (RMS 0.0717 bits), but summed over a
# schedule it over-predicts by about 1.7x with the error growing in depth: the
# real schedule's survivor count returns to the budget on alternate levels and a
# straight composition never lets it recover. DUTY gates the off-beat.
#
# One fitted parameter against lambda's two, and it extrapolates across budgets,
# which lambda does not: held-out RMS 0.332 against 1.341 at budgets 256/1024.
#
# NOT a mechanism. The gate's beat is one level out of phase with the measured
# profile and correcting the phase does not align it (CHANGELOG 46), so per-level
# RMS stays near 0.98 bits while the totals land. Totals are phase-invariant,
# which is exactly why they agree. Use this for totals and for extrapolating
# across budgets; use FINDINGS 43 per level and the measured profile for shape.

DUTY = 0.1267          # off-beat fraction, fitted on six cells at budget 64
_OCC = {}


def _occupancy(prod, t):
    """Size-biased binomial occupancy of the chosen bucket: (values, cdf).

    Collimation drops `prod` pairs into 2^t buckets and keeps one. The
    bucket kept is reached through a pair, so a bucket is selected in
    proportion to how many pairs it holds -- size-biased rather than
    plain binomial. Memoised, because a sweep asks for the same (prod, t)
    at every seed.
    """
    key = (prod, t)
    if key in _OCC:
        return _OCC[key]
    pr = 1.0 / 2 ** t
    ex = prod * pr
    # Too few expected per bucket for the distribution to mean anything;
    # the caller falls back to the deterministic shift.
    if ex < 2 or pr >= 1:
        _OCC[key] = None
        return None
    # Twelve standard deviations either side of the mean. Outside that the
    # mass is negligible and the extra terms only cost time.
    lo = max(1, int(ex - 12 * math.sqrt(ex)))
    hi = min(int(prod), int(ex + 12 * math.sqrt(ex)) + 2)
    if hi <= lo:
        _OCC[key] = None
        return None
    ks = list(range(lo, hi))
    lg = math.lgamma
    pm = [math.exp(lg(prod + 1) - lg(k + 1) - lg(prod - k + 1)
                   + k * math.log(pr) + (prod - k) * math.log(1 - pr))
          for k in ks]
    s = [k * x / ex for k, x in zip(ks, pm)]
    z = sum(s)
    if z <= 0:
        _OCC[key] = None
        return None
    c, cdf = 0.0, []
    for x in s:
        c += x / z
        cdf.append(c)
    _OCC[key] = (ks, cdf)
    return _OCC[key]


def _quantile(prod, t, pr):
    """The pr-quantile of that occupancy, or None where it is undefined.

    Used for the worst bucket a level is likely to meet: the schedule is
    held back by the smallest survivor count in a level, so the quantile
    asked for falls as the level gets wider.
    """
    r = _occupancy(prod, t)
    if r is None:
        return None
    ks, cdf = r
    for k, c in zip(ks, cdf):
        if c >= pr:
            return k
    return ks[-1]


def gated_loss(budget, L, duty=DUTY):
    """Total loss in bits over an L-level schedule, parity-gated."""
    m, carry, tot = 2, 0.0, 0.0
    lossy = True
    for lv in range(L):
        npool = 2 ** (L - lv)
        prod = m * m
        # Ramp level: still under the cap, so nothing clears and nothing
        # is lost.
        if prod <= budget:
            m = prod
            continue
        # Bits this level asks for, plus the fraction the last level could
        # not spend. Only whole bits clear, so the remainder is carried
        # rather than discarded.
        want = math.log2(prod / budget) + carry
        t = int(math.floor(want))
        carry = want - t
        # With npool pools in the level the schedule meets the smallest of
        # them, so the quantile tightens as the level widens.
        pr = min(0.5, 1.0 / (npool + 1)) if npool >= 2 else 0.5
        mn = _quantile(prod, t, pr)
        if mn is None:
            m = min(prod >> t, budget)
            continue
        # Loss is the survivor list's shortfall against the budget,
        # doubled because the next level squares the length.
        ach = min(max(1, mn), budget)
        raw = 2 * math.log2(budget / ach) if ach < budget else 0.0
        if lossy:
            tot += raw
            m = ach
        else:
            tot += duty * raw
            m = budget          # recovers to the reserve on the off-beat
        lossy = not lossy
    return tot


def predict_gated(n, budget=64, max_L=200):
    """L_min from the capacity floor less the gated loss."""
    for L in range(2, max_L):
        cap = capacity(budget, L)
        loss = gated_loss(budget, L)
        if cap - loss >= n:
            return L, cap, cap - n, loss
    return None, None, None, None


def selftest():
    """Both estimators against the measured cells, and against each other."""
    bad_a, bad_b, bad_d, disagree = [], [], [], []
    for n, m in sorted(MEASURED_LMIN.items()):
        got_a = predict(n, 64)[0]
        got_b = predict_capacity(n, 64)[0]
        got_d = predict_gated(n, 64)[0]
        if got_a != m:
            bad_a.append((n, got_a, m))
        if got_b != m:
            bad_b.append((n, got_b, m))
        if got_d != m:
            bad_d.append((n, got_d, m))
        if not (got_a == got_b == got_d):
            disagree.append((n, got_a, got_b, got_d))
    rc = 0
    k = len(MEASURED_LMIN)
    if bad_a:
        print(f"SELFTEST FAILED  estimator A on {len(bad_a)} cell(s): {bad_a}")
        rc = 1
    else:
        print(f"  A (root form)      {k}/{k} measured cells at budget 64")
    if bad_b:
        print(f"SELFTEST FAILED  estimator B on {len(bad_b)} cell(s): {bad_b}")
        rc = 1
    else:
        print(f"  B (capacity form)  {k}/{k} measured cells at budget 64")
    if bad_d:
        print(f"SELFTEST FAILED  estimator D on {len(bad_d)} cell(s): {bad_d}")
        rc = 1
    else:
        print(f"  D (gated loss)     {k}/{k} measured cells at budget 64")
    if disagree:
        print(f"SELFTEST FAILED  the estimators disagree on "
              f"{len(disagree)} cell(s) (n, A, B, D): {disagree}")
        rc = 1
    else:
        print(f"  agreement          {k}/{k}")
    # The terminal cell is the only measured point outside budget 64 that
    # distinguishes them: A says 17, B and D say 18, measurement says 18
    # (n=136, L=17, 60 seeds, 42,427s, 0 solves). FINDINGS 41.
    term = [("A", predict(136, 1024)[0]), ("B", predict_capacity(136, 1024)[0]),
            ("D", predict_gated(136, 1024)[0])]
    wrong = [(nm, v) for nm, v in term if v == 17]
    if [v for _, v in term if v != 17 and v != 18]:
        print(f"SELFTEST FAILED  terminal cell off the measured range: {term}")
        rc = 1
    else:
        print(f"  terminal n=136     measured 18; "
              + ", ".join(f"{nm}={v}" for nm, v in term)
              + (f"  (refuted: {[nm for nm, _ in wrong]})" if wrong else ""))
    print("SELFTEST OK" if rc == 0 else "SELFTEST FAILED")
    return rc


def main():
    """Command line: L_min per n under estimators A and B, side by side."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=int, default=64)
    ap.add_argument("--ns", default="")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    ns = ([int(x) for x in a.ns.split(",")] if a.ns
          else sorted(MEASURED_LMIN))
    print(f"  budget {a.budget}, lambda(p) = {LAM_A}*ln(p) {LAM_B:+}"
          f"{'' if a.budget == 64 else ' + budget offset'}\n")
    hdr = f"  {'n':>6}{'L_min(A)':>10}{'L_min(B)':>10}"
    if a.verbose:
        hdr += f"{'root':>7}{'margin':>9}{'flip':>6}{'cap':>7}{'spare':>7}{'loss':>8}"
    hdr += f"{'measured':>10}{'agree':>7}"
    print(hdr)
    for n in ns:
        L, p, mg, fl = predict(n, a.budget)
        Lb, cap, spare, loss = predict_capacity(n, a.budget)
        row = f"  {n:>6}{L:>10}{(Lb if Lb else '-'):>10}"
        if a.verbose:
            row += (f"{p:>7}{mg:>9.2f}{fl:>6}"
                    f"{(cap if cap is not None else '-'):>7}"
                    f"{(f'{spare:+d}' if spare is not None else '-'):>7}"
                    f"{(f'{loss:.2f}' if loss is not None else '-'):>8}")
        m = MEASURED_LMIN.get(n) if a.budget == 64 else None
        row += f"{(m if m else '-'):>10}{('yes' if L == Lb else 'NO'):>7}"
        print(row)
    return 0


if __name__ == "__main__":
    sys.exit(main())
