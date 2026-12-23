"""Two questions.
(1) Are the deferred zeros structural or merely rare? If max(sum t) over every
    seed is < n, no trajectory can ever reach the target -> hard boundary.
(2) Is the budget axis itself confounded? Budget sets BOTH capacity AND the
    warm-up length before lists saturate. If warm-up moves with budget, the
    axis is not measuring one thing and any curve along it inherits that."""
import math, random
from multiprocessing import Pool, cpu_count

def collimate(v1, v2, M, budget, rng, t):
    """Mask collimation of two vectors, clearing t bits.

    Returns (survivors, new_M). Same rule as src/deferred.py; duplicated here
    so this probe runs standalone.
    """
    product = len(v1)*len(v2)
    # Growth phase: the tensor still fits the budget, so keep every sum.
    if t == 0 and product <= budget:
        return [(a+b) % M for a in v1 for b in v2], M
    mask = (1 << t) - 1
    buckets = {}
    for a in v1:
        for b in v2:
            s = (a+b) % M
            buckets.setdefault(s & mask, []).append(s)
    keys = list(buckets)
    r = rng.choices(keys, weights=[len(buckets[k]) for k in keys])[0]
    surv = [(s-r) >> t for s in buckets[r]]
    if len(surv) > budget: surv = rng.sample(surv, budget)
    return surv, M >> t

def level_t(pool, M, budget, carry, mode):
    """Bits this level clears, under the greedy or deferred carry policy.

    Returns (t, carry), read from the level-wide minimum vector length.
    """
    m = min(len(v) for v in pool); product = m*m
    if product <= budget: return 0, carry
    want = math.log2(product/budget); total = want + carry
    t = int(math.floor(total))
    if mode == "deferred" and t > int(math.floor(want)):
        if product / (1 << t) < budget: t = int(math.floor(want))
    t = max(0, min(t, M.bit_length()-1))
    return t, total - t

def trial(a):
    """One run. Returns (mode, budget, solved, bits cleared, warm-up levels).

    `sum(ts)` is returned rather than only `solved` so that the maximum over
    seeds can be compared against n: if even the best trajectory clears fewer
    than n bits, the zeros at that cell are structural and not merely rare,
    which is question (1) above. `warm` answers question (2) -- whether the
    warm-up length moves with the budget, which would confound the axis.
    """
    mode, n, budget, levels, seed = a
    rng = random.Random(seed)
    M, carry, ts, warm = 1 << n, 0.0, [], 0
    pool = [[0, rng.randrange(M)] for _ in range(1 << levels)]
    while len(pool) > 1 and M > 1:
        t, carry = level_t(pool, M, budget, carry, mode)
        if t == 0: warm += 1
        ts.append(t)
        out, nM = [], M
        for i in range(0, len(pool)-1, 2):
            v, nM = collimate(pool[i], pool[i+1], M, budget, rng, t)
            out.append(v)
        pool, M = out, nM
    return mode, budget, int(M == 1), sum(ts), warm

if __name__ == "__main__":
    levels, per_block, blocks = 8, 300, 3
    print("(1) are the zeros structural?  max sum(t) over all seeds vs target n\n")
    for n in (20, 24):
        jobs = [(m, n, b, levels, s)
                for m in ("greedy","deferred") for b in (13,14,15,16)
                for s in range(blocks*per_block)]
        with Pool(cpu_count()) as p:
            res = p.map(trial, jobs, chunksize=16)
        agg = {}
        for mode, b, solved, st, warm in res:
            d = agg.setdefault((mode,b), {"s":0,"n":0,"max":0,"warm":0})
            d["s"]+=solved; d["n"]+=1; d["max"]=max(d["max"],st); d["warm"]+=warm
        print(f"  n={n}, levels={levels}, {blocks*per_block} seeds")
        print(f"  {'mode':>9}{'budget':>8}{'rate':>8}{'solved':>9}"
              f"{'max sum t':>11}{'target':>8}{'verdict':>14}")
        for mode in ("greedy","deferred"):
            for b in (13,14,15,16):
                d = agg[(mode,b)]
                v = "STRUCTURAL" if d["max"] < n else ("reachable" if d["s"] else "rare")
                print(f"  {mode:>9}{b:>8}{d['s']/d['n']:>8.3f}{d['s']:>9}"
                      f"{d['max']:>11}{n:>8}{v:>14}")
        print()

    print("(2) does warm-up length move with budget? (greedy, n=20)\n")
    jobs = [("greedy", 20, b, levels, s) for b in range(8, 33) for s in range(200)]
    with Pool(cpu_count()) as p:
        res = p.map(trial, jobs, chunksize=16)
    w = {}
    for _, b, _, _, warm in res:
        d = w.setdefault(b, [0,0]); d[0]+=warm; d[1]+=1
    print(f"  {'budget':>7}{'mean warm-up levels':>22}")
    for b in sorted(w):
        print(f"  {b:>7}{w[b][0]/w[b][1]:>22.2f}")
