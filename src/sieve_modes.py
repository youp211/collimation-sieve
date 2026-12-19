#!/usr/bin/env python3
"""Both collimation rules behind one flag, plus arity.

mode="mask"      survivors share their LOW t bits; relabel (s - r) >> t.
                 What we have been simulating all day.
mode="interval"  survivors fall in one range of width S = M >> t; relabel
                 s - q*S. What Peikert analyses (eprint 2019/725): the
                 quotient q = floor(b'/S) selects the block, and the survivors
                 are relabelled into [S] by a bijection.

Both consume the SAME t, so both shrink the label range by 2^t and keep about
product/2^t survivors. They differ only in which elements survive and what
structure is left behind -- `s & mask` against `s // S`. That is the whole
comparison.

arity r: r vectors combine into one per level instead of 2. Peikert's depth is
log_L(N/S0)/(r-1), so every gain from arity is invisible at r=2, which is the
only arity the earlier code could express.

SCOPE: still a simulator. See notes/peikert-2019-725.md for what that bounds.
"""
import math, random
from multiprocessing import Pool, cpu_count

def collimate(vs, M, budget, rng, t, mode):
    """Combine len(vs) vectors, clearing t bits. Returns (survivors, new_M)."""
    product = 1
    for v in vs: product *= len(v)
    if t == 0 and product <= budget:
        out = [0]
        acc = [0]
        for v in vs:
            acc = [(a + b) % M for a in acc for b in v]
        return acc, M

    acc = [0]
    for v in vs:
        acc = [(a + b) % M for a in acc for b in v]

    if mode == "mask":
        key, mask = (lambda s: s & ((1 << t) - 1)), (1 << t) - 1
        newM = M >> t
    elif mode == "interval":
        S = max(1, M >> t)
        key = (lambda s: s // S)
        newM = S
    else:
        raise ValueError(f"unknown mode {mode!r}")

    buckets = {}
    for s in acc:
        buckets.setdefault(key(s), []).append(s)
    keys = list(buckets)
    chosen = rng.choices(keys, weights=[len(buckets[k]) for k in keys])[0]

    if mode == "mask":
        surv = [(s - chosen) >> t for s in buckets[chosen]]
    else:
        S = max(1, M >> t)
        surv = [s - chosen * S for s in buckets[chosen]]

    if len(surv) > budget:
        surv = rng.sample(surv, budget)
    return surv, newM

def level_t(pool, M, budget, carry, carry_mode, arity):
    """Bits to clear this level, decided once for the whole pool."""
    m = min(len(v) for v in pool)
    product = m ** arity
    if product <= budget:
        return 0, carry
    want = math.log2(product / budget)
    total = want + carry
    t = int(math.floor(total))
    if carry_mode == "deferred" and t > int(math.floor(want)):
        if product / (1 << t) < budget:
            t = int(math.floor(want))
    t = max(0, min(t, M.bit_length() - 1))
    return t, total - t

def trial(args):
    """(mode, carry_mode, arity, n, budget, levels, seed) -> result dict."""
    mode, carry_mode, arity, n, budget, levels, seed = args
    rng = random.Random(seed)
    M, carry, ts = 1 << n, 0.0, []
    pool = [[0, rng.randrange(M)] for _ in range(arity ** levels)]
    while len(pool) > 1 and M > 1:
        t, carry = level_t(pool, M, budget, carry, carry_mode, arity)
        ts.append(t)
        out, nM = [], M
        for i in range(0, len(pool) - arity + 1, arity):
            v, nM = collimate(pool[i:i+arity], M, budget, rng, t, mode)
            out.append(v)
        if not out:
            break
        pool, M = out, nM
    return dict(mode=mode, carry_mode=carry_mode, arity=arity, n=n,
                budget=budget, levels=levels, seed=seed,
                solved=int(M == 1), sum_t=sum(ts), n_levels=len(ts),
                ts=tuple(ts))
