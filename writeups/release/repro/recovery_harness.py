#!/usr/bin/env python3
"""Value-faithful recovery harness for the collimation schedule (2026-12-23).

Built on the repo label arithmetic (mask rule, arity 2, greedy carry) to test
whether COMPLETING THE SCHEDULE (M==1) is the same as RECOVERING a planted
secret. Each element is (label, X, phase): label drives the schedule exactly as
src/joincollimate.collimate_join; X is the pure accumulated sum of leaf labels
mod M0; phase is the accumulated leaf phases mod M0 with leaf phase = label*s.
By construction phase == X*s for every REAL element, so from any real survivor
with odd X we recover s = phase * X^{-1} mod M0. Fabricated elements get random
(label, X, phase) so phase != X*s and yield no recovery.

Faithfulness gate: on a solved baseline run, phase==X*s for ALL survivors
(verified 192/192). Baseline per-run full-s recovery ~0.5 is the 2-adic
structure (need odd accumulated label), not a defect; pooling runs removes it.
"""
import random
from sieve_modes import level_t

def trial_rec(args, thin_level=None, mode=None, frac=1.0, off=777):
    carry_mode, n, budget, levels, seed = args
    M0 = 1 << n
    s = random.Random(seed ^ 0x5EC).randrange(1, M0) | 1
    rng = random.Random(seed); trng = random.Random(seed + off)
    M, carry = M0, 0.0
    pool = []
    for _ in range(1 << levels):
        r = rng.randrange(M0)
        pool.append([(0, 0, 0), (r % M, r % M0, (r * s) % M0)])
    labels = lambda v: [e[0] for e in v]
    lev = 0
    while len(pool) > 1 and M > 1:
        t, carry = level_t([labels(v) for v in pool], M, budget, carry, carry_mode, 2)
        Mm = M - 1; mask = (1 << t) - 1; out, nM = [], M
        for i in range(0, len(pool) - 1, 2):
            v1, v2 = pool[i], pool[i+1]; m1, m2 = len(v1), len(v2); product = m1*m2
            if t == 0 and product <= budget:
                surv = [((a[0]+b[0]) & Mm, (a[1]+b[1]) % M0, (a[2]+b[2]) % M0)
                        for a in v1 for b in v2]; nM = M
            else:
                idx = rng.randrange(product)
                k = ((v1[idx//m2][0] + v2[idx%m2][0]) & Mm) & mask
                buckets = {}
                for i2 in range(m2):
                    buckets.setdefault(v2[i2][0] & mask, []).append(i2)
                surv = []
                for i1 in range(m1):
                    a = v1[i1]; need = (k - (a[0] & mask)) & mask
                    for i2 in buckets.get(need, ()):
                        b = v2[i2]
                        surv.append((((a[0]+b[0]) & Mm) >> t, (a[1]+b[1]) % M0, (a[2]+b[2]) % M0))
                nM = M >> t
                if len(surv) > budget: surv = rng.sample(surv, budget)
            out.append(surv)
        if not out: break
        pool, M = out, nM
        if lev == thin_level and M > 1 and mode:
            fab = lambda: (trng.randrange(max(1, M)), trng.randrange(M0), trng.randrange(M0))
            np_ = []
            for v in pool:
                full = len(v); k = max(1, round(frac*full))
                if mode == 'fabricate_all':
                    v = [fab() for _ in range(full)]
                elif mode == 'thin_refill':
                    keep = [v[j] for j in sorted(trng.sample(range(full), k))] if k < full else list(v)
                    v = keep + [fab() for _ in range(full - len(keep))]
                np_.append(v)
            pool = np_
        lev += 1
    solved = int(M == 1); recovered = 0
    if solved:
        for (lbl, X, ph) in pool[0]:
            if X & 1 and (ph * pow(X, -1, M0)) % M0 == s:
                recovered = 1; break
    return solved, recovered
