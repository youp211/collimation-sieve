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

def collimate(vs, M, budget, rng, t, mode, stats=None):
    if mode == "mask_fast":
        if len(vs) != 2:
            raise ValueError("mask_fast is arity 2 only; got arity "
                             f"{len(vs)}. Use mode='mask'.")
        return collimate_fast(vs[0], vs[1], M, budget, rng, t, stats)

    """Combine len(vs) vectors, clearing t bits. Returns (survivors, new_M).

    Three exact optimisations, none of which touch RNG consumption:
      * M is always a power of two (verified across both modes), so `% M`
        becomes `& (M-1)`.
      * the bucket key was a lambda, costing a Python call per element; it is
        now inlined, and `// S` is `>> log2(S)` since S is a power of two too.
      * for arity 2 the tensor and the bucketing are fused, so the m^2
        intermediate list is never built.
    Element order within each bucket and key insertion order are unchanged, so
    rng.choices and rng.sample draw exactly as before. The golden benchmark
    verifies that.
    """
    # Growth phase first: while the tensor still fits the budget every sum
    # is kept and the modulus is untouched. These are the levels that clear
    # no bits while the vector length squares.
    product = 1
    for v in vs: product *= len(v)
    Mm = M - 1

    if t == 0 and product <= budget:
        acc = [0]
        for v in vs:
            acc = [(a + b) & Mm for a in acc for b in v]
        if stats is not None:
            stats["buckets"] = 0; stats["chosen"] = 0
        return acc, M

    # The two collimation rules differ only in the bucket key: the low t bits
    # for mask, the quotient by S = M >> t (the high bits) for interval. Both
    # consume the same t and leave about product/2^t survivors, so a
    # comparison between them isolates the rule and nothing else.
    if mode == "mask":
        sel, newM = (1 << t) - 1, M >> t
        shift = 0
    elif mode == "interval":
        S = max(1, M >> t); newM = S
        shift = S.bit_length() - 1
        sel = 0
    else:
        raise ValueError(f"unknown mode {mode!r}")

    # Bucket every sum by that key. One bucket becomes the next level's
    # vector, so this is where the level's memory peak is reached.
    buckets = {}
    if len(vs) == 2:                      # fused: no intermediate tensor
        v1, v2 = vs
        if mode == "mask":
            for a in v1:
                for b in v2:
                    s = (a + b) & Mm
                    k = s & sel
                    lst = buckets.get(k)
                    if lst is None: buckets[k] = [s]
                    else: lst.append(s)
        else:
            for a in v1:
                for b in v2:
                    s = (a + b) & Mm
                    k = s >> shift
                    lst = buckets.get(k)
                    if lst is None: buckets[k] = [s]
                    else: lst.append(s)
    else:
        acc = [0]
        for v in vs:
            acc = [(a + b) & Mm for a in acc for b in v]
        if mode == "mask":
            for s in acc:
                k = s & sel
                lst = buckets.get(k)
                if lst is None: buckets[k] = [s]
                else: lst.append(s)
        else:
            for s in acc:
                k = s >> shift
                lst = buckets.get(k)
                if lst is None: buckets[k] = [s]
                else: lst.append(s)

    # Size-weighted draw: a bucket is chosen with the probability equal to
    # the share of the product it holds, which is what an algorithm meeting
    # one collision at random would do.
    keys = list(buckets)
    chosen = rng.choices(keys, weights=[len(buckets[k]) for k in keys])[0]
    if mode == "mask":
        # (s - chosen) >> t == s >> t, since s & sel == chosen for every
        # survivor and the shift discards exactly those bits. 0/200k mismatches.
        surv = [s >> t for s in buckets[chosen]]
    else:
        # s - chosen*S == s & (S-1), since s // S == chosen for every survivor
        # and S is a power of two. 0/200k mismatches.
        Sm = newM - 1
        surv = [s & Sm for s in buckets[chosen]]

    if stats is not None:
        stats["buckets"] = len(keys); stats["chosen"] = len(buckets[chosen])
    # The budget is the memory bound, so no level ever carries more than it.
    if len(surv) > budget:
        surv = rng.sample(surv, budget)
    return surv, newM

def collimate_fast(v1, v2, M, budget, rng, t, stats=None):
    """Mask collimation, bitwise-decomposed. Arity 2 only.

    Three changes against collimate(..., mode="mask"), none of which is an
    identity on the RNG stream -- this mode is DISTRIBUTIONALLY equivalent, not
    byte-identical, and the golden benchmark cannot certify it. See
    analysis/disttest.py.

      1. The bucket is chosen FIRST, by drawing a uniform element of the m^2
         product and taking its bucket. P(bucket k) = |k| / m^2, which is
         exactly the size-weighted choice collimate() makes with rng.choices.
         Measured max |dP| 0.0004 against a sampling SE of 0.0008.
         Consequence: no dict of all 2^t buckets is ever built. Peak memory per
         collimation drops from 185.5 KiB to 5.7 KiB at n=72, m=64, t=6.

      2. Membership is tested on the low t bits alone. The low t bits of a sum
         depend only on the low t bits of the addends, since carries propagate
         upward only: ((a+b) & (M-1)) & mask == ((a&mask)+(b&mask)) & mask,
         0/200k mismatches. So the n-bit sum is computed only for survivors.
         This is why the mode is mask-only: the interval key is the HIGH bits,
         which do depend on carries out of the low bits (24,470/50,000
         mismatches when computed from high bits alone).

      3. Relabel is s >> t, no subtraction (same identity collimate() now uses).

    Measured 2.9x faster than collimate() at n>=72 (2.2x from the choice order,
    a further 1.3x from the low-bit test, the latter growing with n and
    saturating by n~96).

    stats: `buckets` is reported as 0 -- this path never enumerates them, so
    analysis/trace.py cannot show bucket counts for this mode.
    """
    Mm = M - 1
    m1, m2 = len(v1), len(v2)
    product = m1 * m2
    if t == 0 and product <= budget:
        acc = [(a + b) & Mm for a in v1 for b in v2]
        if stats is not None:
            stats["buckets"] = 0; stats["chosen"] = 0
        return acc, M

    mask = (1 << t) - 1
    # Step 1: choose the bucket before building anything, by drawing one
    # uniform element of the m^2 product and taking its key. Same
    # size-weighted distribution as collimate()'s rng.choices, but no dict of
    # all 2^t buckets is ever allocated.
    i = rng.randrange(product)
    k = ((v1[i // m2] + v2[i % m2]) & Mm) & mask

    # Step 2: test membership on the low t bits alone, so the full n-bit sum
    # is computed only for the elements that actually survive.
    bl = [b & mask for b in v2]
    surv = []
    ap = surv.append
    for i1 in range(m1):
        a = v1[i1]
        alo = a & mask
        for i2 in range(m2):
            if ((alo + bl[i2]) & mask) == k:
                ap(((a + v2[i2]) & Mm) >> t)

    if stats is not None:
        stats["buckets"] = 0; stats["chosen"] = len(surv)
    if len(surv) > budget:
        surv = rng.sample(surv, budget)
    return surv, M >> t


OBSERVED_C = 0.6400    # scale on the extreme-value offset, carry_mode="observed"
OBSERVED_P = 0.7950    # power on ln(pool size); fitted jointly over 21 measured
                       # per-level losses, RMS 0.140 bits. The pair is what the
                       # policy needs to turn an observable (pool size) into an
                       # expected loss; neither is derived.
ADAPTIVE_LAMBDA = 0.0  # per-level expected loss used by carry_mode="gradient".
                       # The effective bias is levels_left * ADAPTIVE_LAMBDA,
                       # so the correction scales with levels remaining instead
                       # of being one constant for the whole run.
ADAPTIVE_THETA = 0   # strength dial for carry_mode="adaptive". Higher = more
                     # levels treated as "no slack" = more aggressive. Tuned
                     # against P(deficit = 0), the tail, not the mean deficit.


def level_t(pool, M, budget, carry, carry_mode, arity):
    """Bits to clear this level, decided once for the whole pool.

    Returns (t, carry). The count is taken from the level-wide realised
    minimum vector length rather than from each node, which is a divergence
    from the published algorithm: the record keeps it on the
    faithfulness-gap list rather than defending it as mechanism.

    `carry` is the unspent fraction of a bit handed to the next level. The
    branches below are the carry policies, in the order they were added, and
    they differ only in WHEN that fraction is spent:

      greedy    spend as soon as the accumulated fraction exceeds 1.
      deferred  spend only if the survivors would still fill the budget,
                otherwise bank it.
      adaptive  spend unless an optimistic count of the bits the remaining
                levels could deliver already covers the bits left.
      gradient  as adaptive, but charge each remaining level the measured
                per-level loss instead of assuming none.
      observed  as gradient, with that charge computed from the pool size
                the scheduler already reads.
      absorb    couple spending to the loss just taken rather than to a
                slack threshold.

    Only greedy and deferred are exercised by the regression gates; the rest
    are the policy experiments the findings report on.
    """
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
    if carry_mode == "adaptive":
        # Feedback on observables the algorithm already holds: how many levels
        # remain (pool size) and how many bits remain (modulus). If the
        # optimistic remainder still covers the bits left, there is slack and
        # banking the carry is affordable. If it does not, the current
        # trajectory cannot reach n and only variance can, so spend.
        levels_left = 0
        np_ = len(pool)
        while np_ > 1:
            np_ //= arity
            levels_left += 1
        per = int(math.floor(math.log2(budget)))
        slack = levels_left * per - (M.bit_length() - 1) - ADAPTIVE_THETA
        greedy_t = int(math.floor(total))
        if slack > 0:
            t = greedy_t
            if t > int(math.floor(want)) and product / (1 << t) < budget:
                t = int(math.floor(want))
        else:
            t = greedy_t
    if carry_mode == "gradient":
        # Same feedback as "adaptive", with the optimistic term corrected. A
        # remaining level does not deliver `per` bits, it delivers about
        # (per - lambda): the loss is measured, not assumed away. The bias is
        # therefore levels_left * lambda, which shrinks as levels run out,
        # rather than one constant applied at every depth.
        levels_left = 0
        np_ = len(pool)
        while np_ > 1:
            np_ //= arity
            levels_left += 1
        per = int(math.floor(math.log2(budget)))
        cap = levels_left * (per - ADAPTIVE_LAMBDA)
        slack = cap - (M.bit_length() - 1)
        greedy_t = int(math.floor(total))
        if slack > 0:
            t = greedy_t
            if t > int(math.floor(want)) and product / (1 << t) < budget:
                t = int(math.floor(want))
        else:
            t = greedy_t
    if carry_mode == "observed":
        # Same feedback as "gradient", with the per-level charge computed from
        # an observable instead of assumed constant. The scheduler already reads
        # min(len(v)) every level, and future pool sizes are exact because the
        # pool divides by arity each level -- so the remaining loss is a sum of
        # known terms, not levels_left times one number.
        #
        # At steady state m = budget, so a level's bucket mean is budget and its
        # spread is sqrt(budget - 1); the survivor count is the minimum over
        # npool draws, which sits about c*(ln npool)**p standard deviations
        # below the mean. That gives the expected loss of a level from its pool
        # size alone (FINDINGS 40's envelope, in closed form).
        levels_left = 0
        np_ = len(pool)
        while np_ > 1:
            np_ //= arity
            levels_left += 1
        per = int(math.floor(math.log2(budget)))
        spread = math.sqrt(max(0.0, budget - 1))
        rem_loss, np_ = 0.0, len(pool)
        for _ in range(levels_left):
            np_ = max(1, np_ // arity)
            if np_ < 2:
                continue
            mn = budget - spread * OBSERVED_C * (math.log(np_) ** OBSERVED_P)
            if mn >= budget or mn <= 1.0:
                continue
            rem_loss += 2.0 * math.log2(budget / mn)
        slack = levels_left * per - (M.bit_length() - 1) - rem_loss
        greedy_t = int(math.floor(total))
        if slack > 0:
            t = greedy_t
            if t > int(math.floor(want)) and product / (1 << t) < budget:
                t = int(math.floor(want))
        else:
            t = greedy_t
    if carry_mode == "absorb":
        # Couple spending to loss instead of to a slack threshold. The carry
        # absorbs loss -- r(loss, carry) runs -0.16 to -0.91 and is inverse to
        # the deficit's Fano (FINDINGS 42) -- so the objective is coupling, not
        # aggression. The scheduler can see the loss it just took: m is
        # min(len(v)) and the steady-state ideal is budget, so m < budget means
        # a level just lost. Spend then; bank when nothing was lost.
        greedy_t = int(math.floor(total))
        t = greedy_t
        if m >= budget and t > int(math.floor(want)):
            if product / (1 << t) < budget:
                t = int(math.floor(want))
    t = max(0, min(t, M.bit_length() - 1))
    return t, total - t

def trial(args):
    """(mode, carry_mode, arity, n, budget, levels, seed) -> result dict.

    One run: build arity**levels leaf vectors, then collimate level by level
    until a single vector is left or the modulus reaches 1.

    `solved` is M == 1, i.e. the schedule cleared all n bits. Leaves are
    [0, random] and nothing is checked against a planted value, so a result
    from this function is a statement about schedule reach and not about
    recovering anything. `sum_t` is the bits actually cleared and `ts` the
    per-level schedule, which is what the capacity closed form is checked
    against.
    """
    mode, carry_mode, arity, n, budget, levels, seed = args
    rng = random.Random(seed)
    M, carry, ts = 1 << n, 0.0, []
    pool = [[0, rng.randrange(M)] for _ in range(arity ** levels)]
    # One pass per level: fix t for the whole level, combine every group of
    # `arity` vectors, and the pool shrinks by that factor.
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
