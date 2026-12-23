"""Why is logit(solve rate) not linear in log2(budget)?
Hypothesis: total bits cleared is a STEP function of budget, because
  bits ~= L_saturated * log2(budget), and the carry only converts the
  fractional part into a whole extra bit at discrete budgets.
Record the bit schedule per trial, not just whether it solved."""
import math, random
from multiprocessing import Pool, cpu_count

def level_t(pool, M, budget, carry):
    """Bits this level clears, from the level-wide minimum vector length.

    Returns (t, carry). Greedy carry only -- this probe predates the policy
    flag, so the carried fraction is spent as soon as it exceeds 1.
    """
    m = min(len(v) for v in pool); product = m*m
    if product <= budget: return 0, carry
    total = math.log2(product/budget) + carry
    t = max(0, min(int(math.floor(total)), M.bit_length()-1))
    return t, total - t

def collimate(v1, v2, M, budget, rng, t):
    """Mask collimation of two vectors, clearing t bits.

    Returns (survivors, new_M): the sums agreeing on their low t bits,
    relabelled into M >> t and cut back to the budget.
    """
    product = len(v1)*len(v2)
    # Growth phase: the tensor still fits, so keep every sum.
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

def trial(args):
    """One run, returning the whole bit schedule, not only the outcome.

    Returns (budget, solved, sum of the schedule, warm-up levels, schedule).
    Recording `ts` is the point of this probe: the hypothesis is that total
    bits cleared is a step function of budget, which only the schedule can
    show. `warm` counts the leading levels that clear nothing while the
    vectors are still shorter than the budget.
    """
    n, budget, levels, seed = args
    rng = random.Random(seed)
    M, carry, ts = 1 << n, 0.0, []
    pool = [[0, rng.randrange(M)] for _ in range(1 << levels)]
    warm = 0
    while len(pool) > 1 and M > 1:
        t, carry = level_t(pool, M, budget, carry)
        if t == 0: warm += 1
        ts.append(t)
        out, nM = [], M
        for i in range(0, len(pool)-1, 2):
            v, nM = collimate(pool[i], pool[i+1], M, budget, rng, t)
            out.append(v)
        pool, M = out, nM
    return budget, int(M == 1), sum(ts), warm, tuple(ts)

if __name__ == "__main__":
    n, levels, seeds = 20, 8, 150
    budgets = list(range(8, 25))
    jobs = [(n, b, levels, s) for b in budgets for s in range(seeds)]
    with Pool(cpu_count()) as p:
        res = p.map(trial, jobs, chunksize=16)
    agg = {}
    for b, solved, bits, warm, ts in res:
        d = agg.setdefault(b, {"s":0,"n":0,"bits":0,"warm":0,"sched":{}})
        d["s"] += solved; d["n"] += 1; d["bits"] += bits; d["warm"] += warm
        d["sched"][ts] = d["sched"].get(ts, 0) + 1
    print(f"n={n} levels={levels} seeds={seeds}   target = {n} bits\n")
    print(f"{'budget':>7}{'log2(b)':>9}{'rate':>7}{'mean bits':>11}{'warmup':>8}"
          f"{'modal schedule':>34}")
    prev = None
    for b in budgets:
        d = agg[b]
        modal = max(d["sched"], key=d["sched"].get)
        mark = ""
        if prev is not None and modal != prev: mark = "  <-- schedule changes"
        prev = modal
        print(f"{b:>7}{math.log2(b):>9.3f}{d['s']/d['n']:>7.3f}{d['bits']/d['n']:>11.2f}"
              f"{d['warm']/d['n']:>8.2f}{str(modal):>34}{mark}")
