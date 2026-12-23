#!/usr/bin/env python3
"""
Collimation sieve simulator, v2 -- fixed bit accounting.

v1 computed t = floor(log2(product/budget)) independently each level, which
discarded the fractional bit every time. Powers of two were the only budgets
where that fraction was identically zero, so every other budget bled 2-3 bits
across a run and failed to clear n at all. That made both knobs quantized and
made the apparent time-memory invariant an artifact.

v2 carries the remainder: a fractional accumulator spends a whole extra bit
once it exceeds 1. The real sieve does not throw away fractional bits, so this
is a correctness fix, not a policy choice.

NOTE ON SCOPE: this model still scales as roughly 2^(n/4) where the real
collimation sieve is 2^O(sqrt n). Fixing the accounting makes the model
internally consistent; it does NOT make it faithful to Kuperberg. Results here
are evidence about this simulator only.
"""
import math, random

def collimate(v1, v2, M, budget, rng, carry, grow=True):
    """Returns (survivors, new_M, new_carry). `carry` is the unspent fraction
    of a bit accumulated from earlier levels."""
    product = len(v1) * len(v2)
    if grow and product <= budget:
        return [(a + b) % M for a in v1 for b in v2], M, carry

    want = math.log2(product / budget)          # bits we could afford to clear
    total = want + carry                        # plus what earlier levels left over
    t = int(math.floor(total))
    carry = total - t                           # keep the remainder for next time
    t = max(0, min(t, M.bit_length() - 1))      # cap at the bits M has left

    # Bucket the sums by their low t bits; one bucket becomes the survivors.
    mask = (1 << t) - 1
    buckets = {}
    for a in v1:
        for b in v2:
            s = (a + b) % M
            buckets.setdefault(s & mask, []).append(s)

    # Size-weighted draw, then relabel into the smaller modulus and cut the
    # survivors back to the budget, which is the memory bound.
    keys = list(buckets)
    r = rng.choices(keys, weights=[len(buckets[k]) for k in keys])[0]
    surv = [(s - r) >> t for s in buckets[r]]
    if len(surv) > budget:
        surv = rng.sample(surv, budget)
    return surv, M >> t, carry

def run(n, budget, levels, seed, grow=True):
    """One trial: 2^levels leaves collimated down to a single vector.

    Returns solved / queries / bits_cleared. `queries` is the leaf count,
    which is the number of oracle calls the real algorithm would make for
    this schedule. `solved` means the modulus reached 1, i.e. the schedule
    cleared all n bits.
    """
    rng = random.Random(seed)
    M, carry = 1 << n, 0.0
    pool = [[0, rng.randrange(M)] for _ in range(1 << levels)]
    queries = len(pool)
    while len(pool) > 1 and M > 1:
        # v2 takes the level's modulus and carry from the LAST pair, although
        # pairs can end with different survivor counts and so different t.
        # src/sweep3.py records why that is wrong and makes a level atomic.
        out, nM, nc = [], M, carry
        for i in range(0, len(pool) - 1, 2):
            v, nM, nc = collimate(pool[i], pool[i+1], M, budget, rng, carry, grow)
            out.append(v)
        pool, M, carry = out, nM, nc
    return dict(solved=int(M == 1), queries=queries,
                bits_cleared=n - (M.bit_length() - 1))

if __name__ == "__main__":
    print("v1 vs v2, n=28 levels=8, solve rate over 300 seeds")
    print(f"{'budget':>7}{'v2 rate':>10}   (v1 was 0.000 for every non-power-of-two)")
    for b in (10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 36, 40, 48, 64):
        r = sum(run(28, b, 8, s)["solved"] for s in range(300)) / 300
        print(f"{b:>7}{r:>10.3f}")
