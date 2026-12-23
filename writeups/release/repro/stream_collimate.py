#!/usr/bin/env python3
"""Depth-first streaming collimation: holds O(L) vectors, regenerates nodes on
demand. Peak memory ~ L*budget (one vector per level on the active path) instead
of 2^L*budget eager. The schedule still completes (survivor COUNTS are preserved:
collision count ~ budget^2/2^t for any uniform-mod values), so this reaches the
same capacity frontier in a tiny footprint.

CAVEATS (measured elsewhere this session):
 * Time is unchanged: leaf count is 2^L, so op count ~ 2^L*budget is identical
   to eager. Streaming buys MEMORY, not QUERIES.
 * RECOVERY is dead: regenerating a node gives it values with no consistent
   phase, so the recovery harness (recovery_harness.py) returns 0. Streaming
   completes the SCHEDULE; it does not recover a planted secret. Real recovery
   needs the real fat level stored (the eager peak).
 * At a cell with little spare the fixed loss-free schedule may not complete
   (depth-first threshold behaviour); comfortable-spare cells complete.
Measured peaks (145 B/element): n=198 36.2 GiB->227 MiB; n=257 580 GiB->299 MiB;
n=512 4.5 PiB->13.6 GiB (fits 64 GB). Schedule solved at n=42/60/96 demo cells.
"""
import random, math

def schedule(n, budget, L):
    M = 1 << n; carry = 0.0; ts = []; length = 2
    for _ in range(L):
        product = length * length
        if product <= budget:
            t = 0; length = product
        else:
            total = math.log2(product / budget) + carry
            t = min(int(total), M.bit_length() - 1); carry = total - t; length = budget
        ts.append(t); M >>= t
    return ts, M

def stream(n, budget, L, seed, sched):
    M0 = 1 << n; rng = random.Random(seed)
    Mlev = [M0]
    for t in sched: Mlev.append(Mlev[-1] >> t)
    st = {'live': 0, 'peak': 0}
    def acct(d): st['live'] += d; st['peak'] = max(st['peak'], st['live'])
    def collide(v1, v2, t, M):
        Mm = M - 1; p = len(v1) * len(v2)
        if t == 0 and p <= budget:
            return [(a+b) & Mm for a in v1 for b in v2]
        mask = (1 << t) - 1; i = rng.randrange(p)
        k = ((v1[i//len(v2)] + v2[i%len(v2)]) & Mm) & mask
        bk = {}
        for b in v2: bk.setdefault(b & mask, []).append(b)
        surv = []
        for a in v1:
            for b in bk.get((k - (a & mask)) & mask, ()): surv.append(((a+b) & Mm) >> t)
        if len(surv) > budget: surv = rng.sample(surv, budget)
        return surv
    def build(level):
        if level == 0:
            v = [0, rng.randrange(M0)]; acct(len(v)); return v
        left = build(level-1); right = build(level-1)
        out = collide(left, right, sched[level-1], Mlev[level-1])
        acct(-len(left) - len(right)); acct(len(out))
        return out
    root = build(L)
    return int(Mlev[L] == 1 and len(root) > 0), st['peak']
