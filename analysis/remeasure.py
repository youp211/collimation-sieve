#!/usr/bin/env python3
"""Two-pass crossing measurement with strict_crossing, parameters recorded.

  python3 remeasure.py --n 28 --levels 9,10 --variants blind,grow

Locates budget50 on a coarse per-level window, deepens the integer budgets
that bracket it, then applies strict_crossing -- which REFUSES a grid too
coarse to support a crossing, rather than returning a number anyway.

The locate bracket is only a --locate-seeds estimate. When the crossing sits
within that estimate's noise of a window budget, the deep pass can find every
deepened budget on ONE side of 0.5, and strict_crossing refuses with "0.5 not
bracketed" (CHANGELOG 14; the two `grow` L10 cells of 2026-12-19, where 500
locate seeds put budget 18 at 0.514 and 0.508 and 2,000 deep seeds put it at
0.484 and 0.483). The deep grid is then extended one integer at a time toward
the crossing -- the side every deep rate falls on says which way -- on the same
deep seeds, until it straddles 0.5 or --max-extend budgets have been added
(CHANGELOG 50). A cell that needed this says so in the note column, with the
rates it saw; one still unbracketed at the cap is recorded as refused, with its
rates. A cell whose deep rates are mixed about 0.5 (a rate at or above 0.5 at a
smaller budget than one below it) is noise, not a missing point, and stays
refused. Cells that bracket at depth never enter the extension and are
computed exactly as before; --max-extend 0 restores the pre-50 behaviour.

Reports c = levels + log2(budget50) - n/4 with a bootstrap percentile interval
(FINDINGS 15; the delta-method SE and its inflation factor are retired).

Appends every run's parameters and results to analysis/REMEASURE.tsv. The
file's header still names the interval columns `se` and `se_infl` from the
delta-method era: in rows from 2026-12-19T18:47Z onward they hold the 2.5% and
97.5% bootstrap bounds of budget50, and `se_c` holds (c_hi - c_lo)/3.92.
"""
import argparse, math, os, sys, time
from multiprocessing import Pool, cpu_count
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "src"))
from sweep3 import trial
from fitlib import strict_crossing
from bootlib import boot

BOOT_B = 250   # percentile intervals; the inflation factor is retired (FINDINGS 15)
WINDOWS = {9: (20, 24, 28, 32, 36), 10: (14, 16, 18, 20, 22, 24)}
NOT_BRACKETED = "0.5 not bracketed"   # strict_crossing's reason, matched verbatim
DEEP_OFFSET = 500_000                 # deep seeds are base + DEEP_OFFSET + s, every deepened budget alike

def run(jobs, procs):
    """Fan a list of (variant, n, budget, levels, seed) jobs across workers.

    chunksize=32 is the value CHANGELOG 53 identifies as the defect, not a
    guard against it: Pool.map hands a whole chunk to one worker, so a batch
    of 32 or fewer runs on one core while the rest idle. That entry fixed the
    three call sites in remote/ and did not reach this one. Nothing measured
    moves -- every task is seeded from its own arguments and Pool.map returns
    in input order -- so this is wall time only, and it is left as it is
    because changing it is outside a pass that is meant to be behaviourally
    inert.
    """
    with Pool(procs) as p:
        return p.map(trial, jobs, chunksize=32)

def tally(rows):
    """Collapse per-trial rows into (solves, trials) per cell.

    Every rate downstream is recomputed from these two counts, so a cell
    measured in two passes can be added to without the earlier trials being
    re-weighted or lost.
    """
    agg = {}
    for r in rows:
        k = (r["variant"], r["levels"], r["budget"])
        d = agg.setdefault(k, [0, 0]); d[0] += r["solved"]; d[1] += 1
    return agg

def deep_pts(deep, v, L):
    """One cell's deep points as strict_crossing takes them: (budget, solves,
    trials), ordered by budget.

    Rebuilt from `deep` on each call rather than cached, so a budget added by
    the extension pass is picked up with no further bookkeeping.
    """
    return [(b, deep[(v, L, b)][0], deep[(v, L, b)][1])
            for b in sorted(bl for (vv, LL, bl) in deep if (vv, LL) == (v, L))]

def fmt_rates(pts):
    return " ".join(f"{b}:{s/t:.3f}" for b, s, t in pts)

def extend_side(pts):
    """Which way a deep grid that does not straddle 0.5 should grow: +1 when
    every rate is below 0.5 (the crossing is above the grid), -1 when every
    rate is at or above it, 0 when the rates are mixed about 0.5."""
    rates = [s / t for _, s, t in pts]
    if all(r < 0.5 for r in rates): return +1
    if all(r >= 0.5 for r in rates): return -1
    return 0

def extend(deep, brackets, a):
    """Extension pass (CHANGELOG 50). For each cell whose deep grid
    strict_crossing refuses as NOT_BRACKETED with every rate on one side,
    deepen the next integer on the far side -- the same seeds as the deep
    pass -- and look again, at most a.max_extend times. Any other refusal,
    and a mixed set of rates, is left as it is. Returns {(v, L): [added]}."""
    extended = {}
    for (v, L) in sorted(brackets):
        added = []
        while len(added) < a.max_extend:
            pts = deep_pts(deep, v, L)
            res, why = strict_crossing(pts)
            if why != NOT_BRACKETED:
                break
            side = extend_side(pts)
            if side == 0:
                print(f"\nextend: {v} L{L} deep rates {fmt_rates(pts)} are mixed about "
                      f"0.5 -- not a missing point, left refused", flush=True)
                break
            bs = [b for b, _, _ in pts]
            nb = max(bs) + 1 if side > 0 else min(bs) - 1
            if nb < 1:
                break
            print(f"\nextend: {v} L{L} deep rates {fmt_rates(pts)} all "
                  f"{'below' if side > 0 else 'at or above'} 0.5 -- adding budget {nb}, "
                  f"{a.deep_seeds} trials on the deep seeds", flush=True)
            deep.update(tally(run([(v, a.n, nb, L, a.base + DEEP_OFFSET + s)
                                   for s in range(a.deep_seeds)], a.procs)))
            added.append(nb)
        if added:
            extended[(v, L)] = added
    return extended

def main():
    """Locate, deepen, extend if needed, estimate, record.

    The passes are separated because they answer different questions on
    different seeds. The locate pass is cheap and only has to put the crossing
    between two integer budgets. The deep pass re-measures just those budgets
    on seeds disjoint from the locate pass, so the locating never contributes
    to the estimate. The extension pass is the exception handler for the one
    way that can fail -- a bracket good enough at locate depth that is not a
    bracket at deep depth -- and it refuses rather than guesses when the deep
    rates are merely noisy. Only then is the crossing estimated, with a
    bootstrap interval, and appended to the record with the parameters that
    produced it.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=28)
    ap.add_argument("--levels", default="9,10")
    ap.add_argument("--variants", default="blind,grow")
    ap.add_argument("--locate-seeds", type=int, default=600)
    ap.add_argument("--deep-seeds", type=int, default=2500)
    ap.add_argument("--base", type=int, default=20_000_000)
    ap.add_argument("--procs", type=int, default=cpu_count())
    ap.add_argument("--max-extend", type=int, default=3,
                    help="integer budgets added one at a time when the deep grid does "
                         "not straddle 0.5 (CHANGELOG 50); 0 restores the pre-50 behaviour")
    a = ap.parse_args()
    LV = [int(x) for x in a.levels.split(",")]
    VR = a.variants.split(",")
    params = (f"n={a.n} levels={a.levels} variants={a.variants} "
              f"locate={a.locate_seeds} deep={a.deep_seeds} base={a.base} "
              f"extend={a.max_extend}")
    print(params, flush=True)

    # Pass 1, locate: the coarse per-level window, cheap seeds.
    t0 = time.time()
    jobs = [(v, a.n, b, L, a.base + s) for v in VR for L in LV
            for b in WINDOWS[L] for s in range(a.locate_seeds)]
    print(f"locate: {len(jobs)} trials", flush=True)
    loc = tally(run(jobs, a.procs))

    print(f"\n{'variant':>8}{'L':>4}  locate rates")
    brackets = {}
    for v in VR:
        for L in LV:
            bs = sorted(b for (vv, LL, b) in loc if (vv, LL) == (v, L))
            rates = [(b, loc[(v, L, b)][0]/loc[(v, L, b)][1]) for b in bs]
            print(f"{v:>8}{L:>4}  " + " ".join(f"{b}:{p:.3f}" for b, p in rates))
            lo = max((b for b, p in rates if p < 0.5), default=None)
            hi = min((b for b, p in rates if p >= 0.5), default=None)
            if lo is None or hi is None:
                print(f"{'':>12}  0.5 not bracketed in window -- widen it"); continue
            # deepen the integer budgets spanning the bracket
            brackets[(v, L)] = list(range(lo, hi + 1))
    if not brackets:
        print("\nnothing bracketed; nothing to deepen"); return

    # Pass 2, deepen: only the integer budgets spanning each bracket, and on
    # seeds offset away from the locate pass so the two never share a trial.
    jobs = [(v, a.n, b, L, a.base + DEEP_OFFSET + s) for (v, L), bl in brackets.items()
            for b in bl for s in range(a.deep_seeds)]
    print(f"\ndeep: {len(jobs)} trials over "
          f"{ {k: v for k, v in brackets.items()} }", flush=True)
    deep = tally(run(jobs, a.procs))

    # Pass 3, extend: only for cells the deep rates failed to bracket.
    extended = extend(deep, brackets, a)

    print(f"\n{'variant':>8}{'L':>4}  deep rates")
    for (v, L) in sorted(brackets):
        tag = f"   extended by {extended[(v, L)]}" if (v, L) in extended else ""
        print(f"{v:>8}{L:>4}  {fmt_rates(deep_pts(deep, v, L))}{tag}")

    print(f"\n{'variant':>8}{'L':>4}{'b50':>9}{'2.5%':>9}{'97.5%':>9}"
          f"{'c':>9}{'c lo':>9}{'c hi':>9}{'':>3}{'status'}")
    out = []
    for (v, L) in sorted(brackets):
        pts = deep_pts(deep, v, L)
        ext = extended.get((v, L))
        res, why = strict_crossing(pts)
        if res is None:
            why = (f"{why}; deep rates {fmt_rates(pts)}"
                   + (f"; grid extended by {ext}, cap {a.max_extend}" if ext else ""))
            print(f"{v:>8}{L:>4}{'--':>9}{'--':>8}{'--':>9}{'--':>9}{'--':>8}"
                  f"   REFUSED: {why}")
            out.append((v, L, None, None, None, None, None, why)); continue
        note = (f"deep grid extended by {ext} after {NOT_BRACKETED}; "
                f"deep rates {fmt_rates(pts)}") if ext else ""
        b50, se, _ = res
        br = boot(pts, strict_crossing, B=BOOT_B, seed=hash((v, L)) & 0xffff)
        if br.lo is None:
            print(f"{v:>8}{L:>4}{b50:>9.3f}{'--':>9}{'--':>9}"
                  f"{'--':>9}{'--':>9}{'--':>9}   bootstrap degenerate")
            out.append((v, L, None, None, None, None, None,
                        "bootstrap degenerate" + (f"; {note}" if note else ""))); continue
        c = L + math.log2(b50) - a.n/4
        c_lo = L + math.log2(br.lo) - a.n/4
        c_hi = L + math.log2(br.hi) - a.n/4
        print(f"{v:>8}{L:>4}{b50:>9.3f}{br.lo:>9.3f}{br.hi:>9.3f}"
              f"{c:>9.3f}{c_lo:>9.3f}{c_hi:>9.3f}   ok"
              + (f"  (extended by {ext})" if ext else ""))
        out.append((v, L, b50, br.lo, br.hi, c, (c_hi - c_lo) / 3.92, note))

    print(f"\n{'variant':>8}  c spread across levels")
    for v in VR:
        cs = sorted((L, c, sc) for (vv, L, _, _, _, c, sc, _) in out
                    if vv == v and c is not None)
        if len(cs) < 2:
            print(f"{v:>8}  fewer than two usable levels -- no spread"); continue
        (L1, c1, s1), (L2, c2, s2) = cs[0], cs[-1]
        d = c2 - c1; sd = math.hypot(s1, s2)
        print(f"{v:>8}  L{L1} {c1:.3f} -> L{L2} {c2:.3f}   delta {d:+.3f}"
              f" +- {sd:.3f}   |z| {abs(d)/sd if sd else 0:.2f}")

    rec = os.path.join(HERE, "REMEASURE.tsv")
    new = not os.path.exists(rec)
    with open(rec, "a") as f:
        if new: f.write("utc\tparams\tvariant\tlevels\tb50\tse\tse_infl\tc\tse_c\tnote\n")
        for v, L, b50, lo, hi, c, sc, note in out:
            f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\t{params}\t"
                    f"{v}\t{L}\t{b50 or ''}\t{lo or ''}\t{hi or ''}\t{c or ''}\t"
                    f"{sc or ''}\t{note}\n")
    print(f"\nrecorded to {rec}   ({time.time()-t0:.0f}s)")

if __name__ == "__main__":
    main()
