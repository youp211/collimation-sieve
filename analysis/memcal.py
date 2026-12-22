#!/usr/bin/env python3
"""Measure what a pool element really costs, against the predicted peak.

CHANGELOG 37 recorded that `analysis/feasible.py`'s 40 B/element is calibrated
low -- it counts one pointer and one small int and nothing else -- and that two
cells which fit on paper under it were killed by the OOM killer anyway. The
refusal gate in `remote/dst_cells.py` needs a figure that is measured, so this
is the instrument that measures it.

One child process per cell runs exactly one trial and reports its own peak RSS
(ru_maxrss). A child that does nothing gives the baseline, which is subtracted
to get the net cost of the pool; sieve_modes' own import is deliberately inside
the net, so the gate's per-process term covers it. The predicted peak is FINDINGS 23's
`max over j of 2^(L-j) * min(2^(2^j), budget)`, the same quantity
`analysis/feasible.py`'s shape() returns.

  python3 memcal.py --cells 40:17,98:21 --budget 64 --out ../results/memcal.csv
  python3 memcal.py --cells 80:6 --budget 1024 --mode mask_fast

One trial per cell is enough because peak RSS is set by the pool's shape, not
by the seed: the pool holds the same element count at every level whatever the
values are. What it does NOT measure is a multi-worker run, where each worker
pays the whole per-process cost again -- that multiplication is the gate's job.

Deliberately not a regression gate: it is slow (n=98 L=21 is two minutes for one
seed). `regress.py`'s `memory-model` gate checks the model against the table
this writes, which is the part that must not silently drift.
"""
import argparse, csv, os, resource, sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, os.pardir, "src"))


def peak_elements(L, budget, arity=2):
    """FINDINGS 23: max over levels of pool size times vector length."""
    peak, npool, m = 0, arity ** L, 2
    while npool > 1:
        peak = max(peak, npool * m)
        m = min(m ** arity, budget)
        npool //= arity
    return peak


def _rss():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024


def _child(a):
    kind, n, budget, L, arity, mode, carry, seed = a
    if kind == "baseline":
        return _rss()        # deliberately BEFORE the import: the baseline is
    import sieve_modes as sm  # the bare interpreter, so sieve_modes' own cost
    sm.trial((mode, carry, arity, n, budget, L, seed))   # lands in the net and
    return _rss()                                        # hence in PROC_FIXED


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", required=True, help="n:levels,n:levels")
    ap.add_argument("--budget", type=int, default=64)
    ap.add_argument("--arity", type=int, default=2)
    ap.add_argument("--mode", default="mask")
    ap.add_argument("--carry", default="deferred")
    ap.add_argument("--seed", type=int, default=11_000_000)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    cells = [tuple(int(x) for x in c.split(":")) for c in a.cells.split(",")]
    with Pool(1) as p:                            # fresh child, nothing loaded
        base = p.map(_child, [("baseline", 0, 0, 0, 2, "", "", 0)])[0]
    print(f"baseline child RSS {base/2**20:.1f} MiB  mode={a.mode} "
          f"budget={a.budget} arity={a.arity}")
    print(f"  {'cell':<14}{'peak elems':>13}{'RSS MiB':>10}{'net MiB':>10}"
          f"{'B/elem':>9}")
    rows = []
    for (n, L) in cells:
        pe = peak_elements(L, a.budget, a.arity)
        with Pool(1) as p:                        # one child per cell
            rss = p.map(_child, [("run", n, a.budget, L, a.arity, a.mode,
                                  a.carry, a.seed)])[0]
        net = rss - base
        print(f"  n={n} L={L:<9}{pe:>13,}{rss/2**20:>10.1f}{net/2**20:>10.1f}"
              f"{net/pe:>9.1f}", flush=True)
        rows.append([n, a.budget, L, a.arity, a.mode, a.carry, pe, rss, net,
                     f"{net/pe:.2f}"])
    if a.out:
        new = not os.path.exists(a.out)
        with open(a.out, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["n", "budget", "levels", "arity", "mode", "carry",
                            "peak_elems", "rss_bytes", "net_bytes",
                            "bytes_per_elem"])
            w.writerows(rows)
        print(f"\n  appended {len(rows)} rows to {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
