#!/usr/bin/env python3
"""Watch one run, level by level, in both modes side by side.

Aggregated solve rates say THAT mask and interval differ. They cannot say
WHERE. This traces a single seed through both rules and prints each level as
it happens: bits cleared, how many buckets, how big the chosen one was, how
many survived, the modulus, and the running bit total.

  python3 trace.py --n 20 --budget 16 --levels 8 --carry deferred --seed 0
"""
import argparse, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from sieve_modes import collimate, level_t

def run(mode, carry_mode, n, budget, levels, seed, arity=2):
    """One traced run: (per-level log, solved flag, sum of t).

    The same schedule a normal trial runs, with every level recorded
    instead of the totals alone. `solved` means the modulus reached 1,
    i.e. the schedule cleared n bits.
    """
    rng = random.Random(seed)
    M, carry, ts, log = 1 << n, 0.0, [], []
    # The leaves: one starting vector per leaf pool.
    pool = [[0, rng.randrange(M)] for _ in range(arity ** levels)]
    lvl = 0
    while len(pool) > 1 and M > 1:
        lvl += 1
        # Bits cleared is decided once for the whole level, from a
        # realised minimum across it -- the level-wide read the record
        # flags as a divergence from the published algorithm.
        t, carry = level_t(pool, M, budget, carry, carry_mode, arity)
        ts.append(t)
        # Collimate each group of `arity` pools into one survivor vector,
        # accumulating bucket and chosen-bucket counts so the level can be
        # compared between the two rules afterwards.
        nb = cz = 0
        out, nM = [], M
        for i in range(0, len(pool) - arity + 1, arity):
            st = {}
            v, nM = collimate(pool[i:i+arity], M, budget, rng, t, mode, st)
            out.append(v)
            nb += st.get("buckets", 0); cz += st.get("chosen", 0)
        npairs = max(1, len(pool) // arity)
        log.append(dict(lvl=lvl, t=t, carry=carry, vecs=len(out),
                        minlen=min(len(v) for v in out),
                        buckets=nb/npairs, chosen=cz/npairs,
                        M_bits=nM.bit_length()-1, sum_t=sum(ts)))
        pool, M = out, nM
    return log, int(M == 1), sum(ts)

def main():
    """Command line: trace one seed under both rules side by side, marking
    the first level at which they diverge."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--budget", type=int, default=16)
    ap.add_argument("--levels", type=int, default=8)
    ap.add_argument("--carry", default="deferred")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--arity", type=int, default=2)
    a = ap.parse_args()
    print(f"n={a.n} budget={a.budget} levels={a.levels} carry={a.carry} "
          f"seed={a.seed} arity={a.arity}   (need sum(t)={a.n})\n")
    L = {}
    for m in ("mask", "interval"):
        L[m], solved, st = run(m, a.carry, a.n, a.budget, a.levels, a.seed, a.arity)
        print(f"  {m:>9}: solved={solved}  sum(t)={st}")
    print()
    print(f"{'':>4}{'  MASK':>34}{'  INTERVAL':>36}")
    print(f"{'lvl':>4}{'t':>4}{'carry':>7}{'minlen':>8}{'bkts':>7}{'chosen':>8}"
          f"{'Mbits':>7}{'| t':>6}{'carry':>7}{'minlen':>8}{'bkts':>7}"
          f"{'chosen':>8}{'Mbits':>7}")
    for i in range(max(len(L['mask']), len(L['interval']))):
        a_ = L['mask'][i] if i < len(L['mask']) else None
        b_ = L['interval'][i] if i < len(L['interval']) else None
        def f(d, k, w, p=0):
            if d is None: return f"{'--':>{w}}"
            v = d[k]
            return f"{v:>{w}.{p}f}" if isinstance(v, float) else f"{v:>{w}}"
        mark = ""
        if a_ and b_ and (a_['t'] != b_['t'] or a_['minlen'] != b_['minlen']):
            mark = "  <-- diverged"
        print(f"{i+1:>4}{f(a_,'t',4)}{f(a_,'carry',7,2)}{f(a_,'minlen',8)}"
              f"{f(a_,'buckets',7,1)}{f(a_,'chosen',8,1)}{f(a_,'M_bits',7)}"
              f"{'|':>2}{f(b_,'t',4)}{f(b_,'carry',7,2)}{f(b_,'minlen',8)}"
              f"{f(b_,'buckets',7,1)}{f(b_,'chosen',8,1)}{f(b_,'M_bits',7)}{mark}")

if __name__ == "__main__":
    main()
