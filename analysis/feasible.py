#!/usr/bin/env python3
"""What can actually be run, given RAM and a time budget.

The project has two measured cost relations. Peak live elements is
`max over j of 2^(L-j) * min(2^(2^j), budget)` (FINDINGS 23, exact in 15 of 18
cells). Work per trial is the sum over levels of pool size times vector length
squared, which is the pair count collimation actually performs.

Together they say in advance which cells are reachable. CHANGELOG 37 records a
run queued at 67 GiB against 64 GB of RAM, an OOM the first relation predicts
exactly, so the point of this script is to apply the relations before
spending the
compute rather than after.

  python3 feasible.py --ram 64 --hours 12 --procs 27
  python3 feasible.py --ram 64 --hours 12 --procs 8 --budgets 64,256,1024

BYTES_PER_ELEM is calibrated low. The 40 B figure counts pool elements only,
not the per-collimation bucket dict or Python's per-object overhead, and two
cells that fit on paper still died, so the default carries a safety factor.

That cost has since been measured (CHANGELOG 48, analysis/memcal.py,
results/memcal.csv): 64-112 B per pool element depending on n, plus an
L-independent bucket-dict term that this script does not model at all. The
constants here are deliberately NOT updated -- 40 x 3.0 = 120 B/element covers
the measured range at arity 2, and changing them would move every row of a
frontier table published under the old numbers. The gate that uses the measured
figure, and refuses a run rather than describing it, is in remote/dst_cells.py.
"""
import argparse, math

BYTES_PER_ELEM = 40          # pool elements only -- a lower bound
SAFETY = 3.0                 # observed shortfall: cells that fit on paper died
OPS_PER_SEC_PER_CORE = None  # calibrated below from measured runs

# (n, L, budget, procs, trials_per_sec) from dst
CALIB = [(80, 18, 64, 27, 0.8), (36, 9, 256, 28, 300/17.0),
         (72, 16, 64, 27, 300/96.0), (64, 15, 64, 27, 300/49.0)]


def shape(L, budget, arity=2):
    """(peak live elements, pair operations) for one trial.

    Walks the schedule from the leaves inward, because both costs are a
    maximum and a sum over levels rather than functions of L alone. The
    peak is for the EAGER evaluator, which holds a whole level at once; an
    evaluator that regenerates nodes instead peaks far lower, and this
    script does not model that case.
    """
    peak = 0
    ops = 0
    npool, m = arity ** L, 2
    while npool > 1:
        # Work is the pair count collimation performs: one join per group
        # of `arity` pools, each costing m^arity pair operations.
        ops += (npool // arity) * (m ** arity)
        # Memory is a whole level held at once -- pool count times vector
        # length. Early levels are wide and short, later ones narrow and
        # at the cap, so the peak falls mid-run rather than at either end.
        live = npool * m
        peak = max(peak, live)
        prod = m ** arity
        m = min(prod, budget)
        npool //= arity
    return peak, ops


def calibrate():
    """Pair operations per second per core, from the measured runs.

    Returns (mean, per-run rates). The caller prints the spread next to
    the mean, because it is wide enough that one figure alone would read
    as more precise than the measurement is.
    """
    rates = []
    for n, L, b, procs, tps in CALIB:
        _, ops = shape(L, b)
        rates.append(ops * tps / procs)
    return sum(rates) / len(rates), rates


def main():
    """Command line: the largest n each budget reaches, and what stops it."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--ram", type=float, default=64, help="GB available")
    ap.add_argument("--hours", type=float, default=12)
    ap.add_argument("--procs", type=int, default=27)
    ap.add_argument("--seeds", type=int, default=300)
    ap.add_argument("--budgets", default="64,128,256,1024,4096,65536")
    ap.add_argument("--lam", type=float, default=0.15,
                    help="per-level loss at high budget; 0.15 is the budget-256 "
                         "measurement, which is the largest budget measured")
    a = ap.parse_args()
    ops_rate, rates = calibrate()
    print(f"  calibrated {ops_rate:.3e} pair-ops/s/core from {len(rates)} runs")
    print(f"  spread {min(rates):.2e} to {max(rates):.2e} "
          f"({max(rates)/min(rates):.1f}x)\n")
    ram_b = a.ram * 1e9
    budget_s = a.hours * 3600 * a.procs * ops_rate
    print(f"  RAM {a.ram:.0f} GB, {a.hours:.0f} h, {a.procs} procs, "
          f"{a.seeds} seeds, lambda {a.lam}\n")
    print(f"  {'budget':>8}{'max n':>8}{'L':>5}{'GiB/trial':>11}"
          f"{'procs fit':>11}{'hours':>8}  limited by")
    for b in [int(x) for x in a.budgets.split(",")]:
        lg = math.log2(b)
        best = None
        for n in range(16, 4097, 2):
            # Walk n upward until one of the two resources runs out; the
            # last n to survive both is this budget's reachable frontier.
            # Depth comes from the capacity relation less the per-level
            # loss, plus the constant level offset.
            L = int(math.ceil(n / max(lg - a.lam, 0.1))) + 3
            peak, ops = shape(L, b)
            # The safety factor is doing real work here -- the module
            # docstring records why the byte figure is a lower bound.
            per = peak * BYTES_PER_ELEM * SAFETY
            fit = max(1, int(ram_b / per))
            if per > ram_b:
                lim = "memory"; break
            # Processes are bounded by whichever is smaller: cores, or how
            # many trials fit in RAM at once.
            secs = ops * a.seeds / (min(fit, a.procs) * ops_rate)
            if secs > a.hours * 3600:
                lim = "time"; break
            best = (n, L, per / 2**30, min(fit, a.procs), secs / 3600)
        if best:
            n, L, g, fit, hrs = best
            print(f"  {b:>8}{n:>8}{L:>5}{g:>11.2f}{fit:>11}{hrs:>8.1f}  {lim}")
        else:
            print(f"  {b:>8}{'none':>8}")
    print(f"\n  CSIDH-512 is n = 257. A budget reaches it only if max n >= 257.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
