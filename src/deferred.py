"""Greedy carry spends its accumulated bit as soon as it exceeds 1, which can
overshoot: survivors fall far below budget and the next level is starved.
Deferred carry spends it only when the survivors would still fill the budget,
and banks it otherwise. Same total bits, smoother distribution."""
import math, random
from multiprocessing import Pool, cpu_count

def collimate(v1, v2, M, budget, rng, t):
    product = len(v1)*len(v2)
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
    m = min(len(v) for v in pool); product = m*m
    if product <= budget: return 0, carry
    want = math.log2(product/budget)
    total = want + carry
    t = int(math.floor(total))
    if mode == "deferred" and t > int(math.floor(want)):
        # spending the carried bit halves the survivors again -- only do it
        # if what is left still fills the budget, else bank it for later
        if product / (1 << t) < budget:
            t = int(math.floor(want))
    t = max(0, min(t, M.bit_length()-1))
    return t, total - t

def trial(args):
    mode, n, budget, levels, seed = args
    rng = random.Random(seed)
    M, carry, ts = 1 << n, 0.0, []
    pool = [[0, rng.randrange(M)] for _ in range(1 << levels)]
    while len(pool) > 1 and M > 1:
        t, carry = level_t(pool, M, budget, carry, mode)
        ts.append(t)
        out, nM = [], M
        for i in range(0, len(pool)-1, 2):
            v, nM = collimate(pool[i], pool[i+1], M, budget, rng, t)
            out.append(v)
        pool, M = out, nM
    var = (sum((x-sum(ts)/len(ts))**2 for x in ts)/len(ts)) if ts else 0
    return mode, budget, int(M == 1), var

if __name__ == "__main__":
    n, levels, seeds = 20, 8, 300
    budgets = list(range(13, 25))
    jobs = [(m, n, b, levels, s) for m in ("greedy","deferred")
            for b in budgets for s in range(seeds)]
    with Pool(cpu_count()) as p:
        res = p.map(trial, jobs, chunksize=16)
    agg = {}
    for mode, b, solved, var in res:
        d = agg.setdefault((mode,b), [0,0,0.0])
        d[0] += solved; d[1] += 1; d[2] += var
    print(f"n={n} levels={levels} seeds={seeds}\n")
    print(f"{'budget':>7}{'greedy':>9}{'deferred':>10}{'delta':>9}"
          f"{'|z|':>7}   {'sched var: greedy / deferred':>30}")
    for b in budgets:
        g, d_ = agg[("greedy",b)], agg[("deferred",b)]
        pg, pd = g[0]/g[1], d_[0]/d_[1]
        pp = (g[0]+d_[0])/(g[1]+d_[1])
        se = math.sqrt(max(pp*(1-pp),1e-12)*(1/g[1]+1/d_[1]))
        z = abs(pd-pg)/se if se else 0
        print(f"{b:>7}{pg:>9.3f}{pd:>10.3f}{pd-pg:>+9.3f}{z:>7.2f}   "
              f"{g[2]/g[1]:>14.2f} / {d_[2]/d_[1]:<13.2f}")
