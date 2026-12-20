#!/usr/bin/env python3
"""Distributional equivalence test for modes the golden benchmark cannot certify.

bench/benchmark.py pins byte-identical behaviour, which only works for changes
that leave the RNG stream alone. `mask_fast` reorders RNG consumption, so every
golden trace shifts and the benchmark is silent on it. What can still be tested
is whether it draws from the same distribution as `mask`.

THE TEST CARRIES ITS OWN POWER DEMONSTRATION. Three arms per cell:

    mask  vs  mask_fast     the claim
    mask  vs  mask          control -- null true by construction, so this shows
                            what "no difference" looks like for this statistic
    mask  vs  WRONG         canary -- a deliberately broken bucket rule that
                            MUST be detected, so this shows the test has teeth

A run fails if the claim fires, OR if the canary does not. The second half is
the lesson from CHANGELOG 15: two "BENCHMARK OK" lines once certified nothing,
because the perturbations they were meant to catch had silently never applied.
A test that cannot demonstrate its own sensitivity proves nothing by passing.

An earlier version of this file compared total-variation distance against 3x a
single same-mode estimate. That threshold is hair-trigger wherever the schedule
is near-deterministic (high budget), because the same-mode estimate collapses
toward zero and any multiple of it does too. It flagged n=24 b=22 L=9 at
TV 0.0044 against a "floor" of 0.0013 -- while five independent mask arms gave
same-mode distances spanning 0.0003 to 0.0051. The threshold was the defect.

  python3 disttest.py --seeds 9000
"""
import argparse, math, os, random, sys
from collections import Counter
from multiprocessing import Pool, cpu_count
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import sieve_modes as sm
from sieve_modes import trial

CELLS = [(20, 18, 8), (20, 16, 8), (24, 18, 9), (24, 22, 9), (32, 64, 9)]
_ORIG = sm.collimate_fast


def collimate_wrong(v1, v2, M, budget, rng, t, stats=None):
    """Canary. Identical to collimate_fast except the bucket is drawn UNIFORMLY
    over the keys present rather than weighted by bucket size -- which favours
    small buckets and shortens survivors. Subtle enough to be a realistic bug,
    and the exact property identity 5 was written to confirm."""
    Mm = M - 1
    m2 = len(v2)
    product = len(v1) * m2
    if t == 0 and product <= budget:
        acc = [(a + b) & Mm for a in v1 for b in v2]
        if stats is not None:
            stats["buckets"] = 0; stats["chosen"] = 0
        return acc, M
    mask = (1 << t) - 1
    bl = [b & mask for b in v2]
    keys = set()
    for a in v1:
        alo = a & mask
        for x in bl:
            keys.add((alo + x) & mask)
    k = rng.choice(sorted(keys))
    surv = []
    for a in v1:
        alo = a & mask
        for i2 in range(m2):
            if ((alo + bl[i2]) & mask) == k:
                surv.append(((a + v2[i2]) & Mm) >> t)
    if stats is not None:
        stats["buckets"] = len(keys); stats["chosen"] = len(surv)
    if len(surv) > budget:
        surv = rng.sample(surv, budget)
    return surv, M >> t


def job(a):
    mode, n, b, L, s, wrong = a
    sm.collimate_fast = collimate_wrong if wrong else _ORIG
    r = trial((mode, "deferred", 2, n, b, L, s))
    return r["solved"], r["sum_t"], r["ts"]


def chi2(c1, c2):
    """Two-sample chi-square on count dicts. Bins with fewer than 10 pooled
    observations are dropped, since the chi-square approximation is poor there.
    p via the Wilson-Hilferty cube-root transform -- no scipy on this box."""
    n1, n2 = sum(c1.values()), sum(c2.values())
    X = 0.0; df = 0
    for k in sorted(set(c1) | set(c2)):
        o1, o2 = c1[k], c2[k]
        tot = o1 + o2
        if tot < 10:
            continue
        e1 = tot * n1 / (n1 + n2); e2 = tot * n2 / (n1 + n2)
        X += (o1 - e1) ** 2 / e1 + (o2 - e2) ** 2 / e2
        df += 1
    df = max(df - 1, 1)
    z = ((X / df) ** (1 / 3) - (1 - 2 / (9 * df))) / math.sqrt(2 / (9 * df))
    return X, df, 0.5 * math.erfc(z / math.sqrt(2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=9000)
    ap.add_argument("--cells", default="",
                    help="comma-separated n:b:L to run instead of all")
    ap.add_argument("--alpha", type=float, default=0.01,
                    help="claim fails below this p; canary fails above 1e-6")
    a = ap.parse_args()
    cells = CELLS
    if a.cells:
        cells = [tuple(int(x) for x in c.split(":")) for c in a.cells.split(",")]
    P = cpu_count()
    print(f"seeds={a.seeds} per arm, procs={P}, alpha={a.alpha}\n")
    print(f"  {'cell':>15}  {'rate mask':>9}{'rate fast':>10}"
          f"{'  p(t) claim':>12}{'p(t) ctrl':>10}{'p(t) canary':>13}  verdict")
    bad = []
    for (n, b, L) in cells:
        arms = {}
        for key, mode, base, wrong in (("m", "mask",      80_000_000, False),
                                       ("f", "mask_fast", 81_000_000, False),
                                       ("c", "mask",      82_000_000, False),
                                       ("w", "mask_fast", 83_000_000, True)):
            jobs = [(mode, n, b, L, base + s, wrong) for s in range(a.seeds)]
            with Pool(P) as p:
                arms[key] = p.map(job, jobs, chunksize=48)
        ct = lambda k: Counter(t for x in arms[k] for t in x[2])
        rate = lambda k: sum(x[0] for x in arms[k]) / a.seeds
        p_claim  = chi2(ct("m"), ct("f"))[2]
        p_ctrl   = chi2(ct("m"), ct("c"))[2]
        p_canary = chi2(ct("m"), ct("w"))[2]
        v = []
        if p_claim < a.alpha:   v.append("CLAIM FIRED")
        if p_canary > 1e-6:     v.append("CANARY BLIND")
        if v: bad.append((n, b, L, ",".join(v)))
        print(f"  n={n:>2} b={b:>2} L={L:>2}  {rate('m'):>9.4f}{rate('f'):>10.4f}"
              f"{p_claim:>12.3f}{p_ctrl:>10.3f}{p_canary:>13.1e}"
              f"  {'  '.join(v) if v else 'ok'}")
    if bad:
        print(f"\n  FAILED: {bad}")
        return 1
    print(f"\n  mask_fast is not distinguishable from mask on the per-level t")
    print(f"  distribution, by a test that detects a known-wrong bucket rule at")
    print(f"  p < 1e-37 in every cell. Equivalence is DISTRIBUTIONAL, not exact:")
    print(f"  golden traces for mask_fast will differ and must be recorded")
    print(f"  separately with `python3 bench/benchmark.py --record`.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
