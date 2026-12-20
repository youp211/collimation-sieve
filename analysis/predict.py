#!/usr/bin/env python3
"""Predict L_min from the measured loss mechanism. FINDINGS 32, 34, 35.

Every constant here is MEASURED, not fitted to L_min, and each records where it
came from. Re-measure any of them with `remote/dst_cells.py --loss` and update
the table; nothing else needs to change.

    L_min = root(f, n) + LEVEL_OFFSET + (1 if margin < FLIP_THRESHOLD else 0)
    f(p)  = p*log2(budget) - lambda(p)*p + PREFIX_BITS - CARRY

  python3 predict.py --budget 64
  python3 predict.py --budget 64 --ns 96,128,257 --verbose
  python3 predict.py --selftest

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
    """Loss-free total of per-level t over L levels. No free parameters."""
    m, total = 2, 0
    for _ in range(L):
        prod = m * m
        t = int(math.log2(prod / budget)) if prod > budget else 0
        total += t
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
    log2b = math.log2(budget)
    p = 2
    while p < 100000 and bits(p, log2b) < n:
        p += 1
    margin = bits(p, log2b) - n
    flip = 1 if margin < FLIP_THRESHOLD else 0
    return p + LEVEL_OFFSET + flip, p, margin, flip


def selftest():
    """Both estimators against the measured cells, and against each other."""
    bad_a, bad_b, disagree = [], [], []
    for n, m in sorted(MEASURED_LMIN.items()):
        got_a = predict(n, 64)[0]
        got_b = predict_capacity(n, 64)[0]
        if got_a != m:
            bad_a.append((n, got_a, m))
        if got_b != m:
            bad_b.append((n, got_b, m))
        if got_a != got_b:
            disagree.append((n, got_a, got_b))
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
    if disagree:
        print(f"SELFTEST FAILED  the two estimators disagree on "
              f"{len(disagree)} cell(s) (n, A, B): {disagree}")
        rc = 1
    else:
        print(f"  agreement          {k}/{k}")
    print("SELFTEST OK" if rc == 0 else "SELFTEST FAILED")
    return rc


def main():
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
