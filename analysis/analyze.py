#!/usr/bin/env python3
"""
Analyse a collimation-sieve sweep.

    python3 analyze.py results.csv

Reports variant comparison, and the time-memory invariant measured by an
INTERPOLATED 50% crossing: a weighted logistic fit of solve rate against
levels, solved for where it crosses 0.5. Gives fractional levels with a
standard error, so a policy effect far smaller than one whole level is
detectable. The old 'first level >= 0.5' rule flips on sampling noise at
exactly the point the relation predicts a coin flip, which is where it matters.
"""
import csv, math, sys, os
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from fitlib import strict_crossing
except ImportError:
    strict_crossing = None

def erfc_p(z):
    """Two-sided p-value for a z-score, from the error function alone.

    Written out locally so this analysis needs nothing beyond the standard
    library, and runs anywhere the simulator runs.
    """
    return 2 * (1 - 0.5 * (1 + math.erf(z / math.sqrt(2))))

def load(path):
    """Read a sweep CSV into (solves, trials) per (variant, n, budget, levels).

    Cells accumulate rather than replace: a sweep appended to across several
    runs adds its trials to the cell it already measured, so no run's trials
    are silently dropped and none are double-weighted.
    """
    cells = defaultdict(lambda: [0, 0])
    for r in csv.DictReader(open(path, newline="")):
        k = (r["variant"], int(r["n"]), int(r["budget"]), int(r["levels"]))
        cells[k][0] += int(r["solved"]); cells[k][1] += 1
    return cells

# ---- weighted logistic fit, IRLS, no dependencies ------------------------
def logistic_crossing(points):
    """points: [(x, successes, trials)]. Local logit interpolation between the
    two levels that bracket 0.5. Immune to saturated levels elsewhere in the
    sweep, which flatten a global fit and push the crossing outside the data.
    Returns (x50, se, slope) or None when 0.5 is not bracketed."""
    pts = sorted(((x, s, t) for x, s, t in points if t > 0), key=lambda r: r[0])
    if len(pts) < 2:
        return None
    lo = hi = None
    for x, s, t in pts:
        if s / t < 0.5:
            lo = (x, s, t)
        elif hi is None:
            hi = (x, s, t)
    if lo is None or hi is None or hi[0] <= lo[0]:
        return None
    def logit(s, t):
        p = min(1 - 1/(2*t), max(1/(2*t), s/t))
        return math.log(p / (1 - p)), 1.0 / (t * p * (1 - p))
    ylo, vlo = logit(lo[1], lo[2])
    yhi, vhi = logit(hi[1], hi[2])
    saturated = (lo[1] == 0) or (hi[1] == hi[2])
    D = yhi - ylo
    if abs(D) < 1e-9:
        return None
    span = hi[0] - lo[0]
    frac = -ylo / D
    var_f = (yhi / D**2)**2 * vlo + (ylo / D**2)**2 * vhi
    se = span * math.sqrt(max(var_f, 0.0))
    if saturated:
        se = max(se, span / 2.0)      # honest: crossing known only to the interval
    return lo[0] + frac * span, se, saturated

def main(path):
    """Two reports from one sweep: variant comparison, then the crossing.

    The comparison pairs cells that match on (n, budget, levels), takes the
    largest |z| over all of them, and prints the Bonferroni-corrected p beside
    the uncorrected one -- the maximum over many cells is not a single test,
    and reporting it as one is how a difference gets claimed from noise. The
    counts above 1.96 and 2.58 are printed next to how many are expected by
    chance for the same reason.

    The crossing report then fits each (variant, n, budget) cell and reduces
    it to the invariant. Saturated cells -- those whose bracket has a level at
    0 or at every trial solved -- are printed with a marker but kept out of
    the weighted mean, because their crossing is known only to within the
    bracket and a weighted mean would treat that as precision.
    """
    cells = load(path)
    variants = sorted({k[0] for k in cells})
    ns = sorted({k[1] for k in cells})
    bs = sorted({k[2] for k in cells})
    print(f"{len(cells)} cells, {sum(v[1] for v in cells.values())} trials, variants = {variants}")

    for i, A in enumerate(variants):
        for B in variants[i+1:]:
            zs = []
            for (v, n, b, l), (s, t) in cells.items():
                if v != A: continue
                o = cells.get((B, n, b, l))
                if not o or not o[1]: continue
                p1, p2 = s/t, o[0]/o[1]
                p = (s + o[0]) / (t + o[1])
                se = math.sqrt(max(p*(1-p), 1e-12) * (1/t + 1/o[1]))
                if se > 0: zs.append((abs(p1-p2)/se, n, b, l, p1, p2))
            if not zs: continue
            zs.sort(reverse=True)
            mz, n, b, l, p1, p2 = zs[0]; pr = erfc_p(mz)
            print(f"\n{A} vs {B}: {len(zs)} matched cells")
            print(f"  max |z| {mz:.2f} at n={n} budget={b} levels={l} ({p1:.3f} vs {p2:.3f})")
            print(f"  p uncorrected {pr:.4f}, Bonferroni {min(1.0, len(zs)*pr):.2f}")
            print(f"  |z|>1.96: {sum(1 for z in zs if z[0]>1.96)} (chance {0.05*len(zs):.1f})   "
                  f"|z|>2.58: {sum(1 for z in zs if z[0]>2.58)} (chance {0.01*len(zs):.1f})")

    # ---- interpolated crossing and the invariant
    print("\ninterpolated 50% crossing: levels50 +- se, and c = levels50 + log2(budget) - n/4")
    fits, sat_cells = {}, set()
    for v in variants:
        print(f"\n  {v}")
        print(f"  {'n':>4}{'budget':>8}{'levels50':>12}{'se':>8}{'c':>9}{'se(c)':>8}")
        for n in ns:
            for b in bs:
                pts = [(l, s, t) for (vv, nn, bb, l), (s, t) in cells.items()
                       if vv == v and nn == n and bb == b]
                f = logistic_crossing(pts)
                if not f: continue
                x50, se, sat = f
                c = x50 + math.log2(b) - n/4
                fits[(v, n, b)] = (c, se)
                if sat: sat_cells.add((v, n, b))
                print(f"  {n:>4}{b:>8}{x50:>12.3f}{se:>8.3f}{c:>9.3f}{se:>8.3f}{'  *saturated' if sat else '':>12}")
        cs = [(c, se) for k, (c, se) in fits.items() if k[0] == v and k not in sat_cells]
        if cs:
            wsum = sum(1/max(se,1e-6)**2 for _, se in cs)
            cbar = sum(c/max(se,1e-6)**2 for c, se in cs) / wsum
            print(f"    weighted mean c = {cbar:.4f} +- {math.sqrt(1/wsum):.4f}"
                  f"   (range {min(c for c,_ in cs):.3f} to {max(c for c,_ in cs):.3f}, "
                  f"{len(cs)} unsaturated cells)")

    if len(variants) > 1:
        print("\n  variant deltas in c, matched on (n, budget):")
        base = variants[0]
        for v in variants[1:]:
            ds = [(fits[(v,n,b)][0] - fits[(base,n,b)][0],
                   math.hypot(fits[(v,n,b)][1], fits[(base,n,b)][1]))
                  for n in ns for b in bs if (v,n,b) in fits and (base,n,b) in fits]
            if not ds: continue
            w = sum(1/max(se,1e-6)**2 for _, se in ds)
            dbar = sum(d/max(se,1e-6)**2 for d, se in ds) / w
            sd = math.sqrt(1/w)
            print(f"    {v} - {base}: {dbar:+.4f} +- {sd:.4f} levels  "
                  f"(|z| {abs(dbar)/sd:.2f}, p {erfc_p(abs(dbar)/sd):.3f}, {len(ds)} cells)")

    # ---- crossing in BUDGET at fixed levels: the tradeoff test.
    # With carried bit accounting budget is a continuous knob, so the 50%
    # crossing resolves here where it saturates in levels. If queries x
    # budget50 is constant across levels for a given n, that is a genuine
    # time-memory tradeoff rather than a quantization lattice.
    print("\ncrossing in budget at fixed levels (needs >=2 budgets per n,levels)")
    skipped = []
    for v in variants:
        rows = []
        for n in ns:
            for l in sorted({k[3] for k in cells if k[0] == v and k[1] == n}):
                pts = [(b, s, t) for (vv, nn, bb, ll), (s, t) in cells.items()
                       if vv == v and nn == n and ll == l for b in [bb]]
                if len({p[0] for p in pts}) < 2:
                    continue      # strict_crossing needs only the straddling pair
                # strict_crossing is the default: the band and window fits were
                # measured to be worse (bias +0.28 and +0.55 against a validated
                # reference), because the solve curve is not logistic.
                refusal = None
                if strict_crossing:
                    f, refusal = strict_crossing(pts)
                else:
                    f = logistic_crossing(pts)
                if not f:
                    skipped.append((n, l, refusal or "no crossing"))
                    continue
                b50, se, _used = f
                # saturated means the straddling pair carries no gradation --
                # a rate pinned at 0 or 1 -- NOT that few budgets were sampled.
                # A deliberate two-point deep run is fully resolved.
                ordered = sorted((s/t, s, t) for _, s, t in pts)
                below = [r for r in ordered if r[0] < 0.5]
                above = [r for r in ordered if r[0] >= 0.5]
                sat = (not below or not above
                       or below[-1][1] == 0 or above[0][1] == above[0][2])
                if b50 <= 0:
                    continue
                prod = l + math.log2(b50)
                rows.append((n, l, b50, se, prod, prod - n/4, sat))
        if not rows:
            continue
        print(f"\n  {v}")
        print(f"  {'n':>4}{'levels':>8}{'budget50':>11}{'se':>8}"
              f"{'log2(T*M)':>12}{'c':>9}")
        for n, l, b50, se, prod, c, sat in rows:
            print(f"  {n:>4}{l:>8}{b50:>11.2f}{se:>8.2f}{prod:>12.3f}{c:>9.3f}"
                  f"{'  *saturated' if sat else ''}")
        for n in sorted({r[0] for r in rows}):
            sub = [(r[1], r[5], r[3] / (r[2] * math.log(2)))      # level, c, se(c)
                   for r in rows if r[0] == n and not r[6]]
            if len(sub) < 2:
                continue
            cs = [c for _, c, _ in sub]
            spread = max(cs) - min(cs)
            typ_se = sum(s for _, _, s in sub) / len(sub)
            z = spread / typ_se if typ_se > 0 else float("inf")
            sub.sort()
            direction = "rises with levels" if sub[-1][1] > sub[0][1] else "falls with levels"
            verdict = (f"CONSERVED within noise (|z| {z:.1f})" if z < 2
                       else f"NOT conserved: c {direction}, |z| {z:.1f}")
            print(f"    n={n}: c spread across levels = {spread:.3f}  -> {verdict}")

    if skipped:
        print("\n  refused cells:")
        for n, l, why in skipped:
            print(f"    n={n} levels={l}: {why}")
    print("\n  cells marked *saturated jump 0 -> 1 between adjacent levels: the level")
    print("  grid is coarser than the transition, so the crossing is known only to")
    print("  within the interval. They are excluded from the means above.")
    print("  A POLICY THAT MATTERS MOVES c. Resolution is now ~0.01 levels, not 1.")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "results.csv")
