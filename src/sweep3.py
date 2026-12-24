#!/usr/bin/env python3
"""
Collimation sieve policy sweep, v3 -- atomic levels.

v2 defects this fixes:
  1. The paired scheduler computed its bucketing mask from a carry-unaware t,
     so it bucketed on a different bit count than collimate() actually cleared.
  2. nM and carry were taken from the LAST pair in a level, while pairs can
     have different survivor counts -> different products -> different t. The
     pool could go moduli-inconsistent while the code treated it as uniform.
     Latent in v1 too; hidden whenever every list sat exactly at budget.

v3: t is computed ONCE per level from the pool state plus carry, passed to
every pair, and the uniform modulus is asserted. A level is atomic.

SCOPE: still ~2^(n/4) where the real collimation sieve is 2^O(sqrt n).
Evidence about this simulator only.
"""
import argparse, csv, math, os, random, time
from multiprocessing import Pool, cpu_count

def level_t(pool, M, budget, carry):
    """Bits to clear this level, decided once for the whole pool.

    Returns (t, carry). Computing t once per level from the pool state plus
    the carry, instead of per pair, is what makes a level atomic -- the v2
    defect this version fixes.
    """
    product = min(len(v) for v in pool) * min(len(v) for v in pool)
    if product <= budget:
        return 0, carry
    total = math.log2(product / budget) + carry
    t = int(math.floor(total))
    return max(0, min(t, M.bit_length() - 1)), total - max(0, min(t, M.bit_length() - 1))

def collimate(v1, v2, M, budget, rng, t, grow):
    """Combine two vectors and clear t bits. Returns (survivors, new_M).

    `t` is handed in by the level rather than recomputed here, so every pair
    in a level clears the same count and buckets on the same mask. `grow`
    enables the growth phase, in which a tensor still under the budget is
    kept whole; the "blind" variant turns it off.
    """
    product = len(v1) * len(v2)
    if grow and t == 0 and product <= budget:
        return [(a + b) % M for a in v1 for b in v2], M
    # Bucket by the low t bits, draw one bucket in proportion to its size,
    # relabel into M >> t, and cut back to the budget.
    mask = (1 << t) - 1
    buckets = {}
    for a in v1:
        for b in v2:
            s = (a + b) % M
            buckets.setdefault(s & mask, []).append(s)
    keys = list(buckets)
    r = rng.choices(keys, weights=[len(buckets[k]) for k in keys])[0]
    surv = [(s - r) >> t for s in buckets[r]]
    if len(surv) > budget:
        surv = rng.sample(surv, budget)
    return surv, M >> t

def _dom(v, mask):
    """Most common value of `x & mask` in v -- the vector's dominant residue.

    The residue scheduler pairs on this, so it needs one representative
    residue per vector rather than the whole distribution.
    """
    h = {}
    for x in v:
        k = x & mask
        h[k] = h.get(k, 0) + 1
    return max(h, key=h.get)

def sched_consecutive(pool, t, rng):
    """Pair neighbours: (0,1), (2,3), ... -- the baseline schedule."""
    return [(i, i + 1) for i in range(0, len(pool) - 1, 2)]

def sched_residue(pool, t, rng):
    """Pair by complementary dominant residue, using the SAME t the level clears."""
    if t == 0:
        return sched_consecutive(pool, t, rng)
    mask = (1 << t) - 1
    # Index the pool by dominant residue, then look for a mate whose residue
    # is the complement: those two vectors have the most sums landing in one
    # bucket, so the pairing aims to lose fewer survivors.
    groups = {}
    for i, v in enumerate(pool):
        groups.setdefault(_dom(v, mask), []).append(i)
    pairs, seen = [], set()
    for i in range(len(pool)):
        if i in seen:
            continue
        comp = (-_dom(pool[i], mask)) & mask
        mate = next((j for j in groups.get(comp, []) if j not in seen and j != i), None)
        if mate is None:
            # No complement free: fall back to the next unused vector, so the
            # level still pairs everything rather than dropping a vector.
            mate = next((j for j in range(i + 1, len(pool)) if j not in seen), None)
        if mate is None:
            break
        seen.update((i, mate))
        pairs.append((i, mate))
    return pairs

def sched_unbalanced(pool, t, rng):
    """Placeholder: trial() catches the NotImplementedError and drops the row,
    so the variant can be listed in a sweep without producing results."""
    raise NotImplementedError("sched_unbalanced")

VARIANTS = {
    "blind":      dict(sched=sched_consecutive, grow=False),
    "grow":       dict(sched=sched_consecutive, grow=True),
    "paired":     dict(sched=sched_residue,     grow=True),
    "unbalanced": dict(sched=sched_unbalanced,  grow=True),
}

def trial(args):
    """One run of one variant. Returns a result dict, or None if the variant
    is not implemented.

    `solved` means the modulus reached 1, i.e. the schedule cleared all n
    bits. `peak_list` is the longest vector seen, which is the memory figure
    the closed form is checked against.
    """
    variant, n, budget, levels, seed = args
    cfg = VARIANTS[variant]
    rng = random.Random(seed)
    t0 = time.time()
    M, carry = 1 << n, 0.0
    pool = [[0, rng.randrange(M)] for _ in range(1 << levels)]
    queries, peak = len(pool), 2
    try:
        while len(pool) > 1 and M > 1:
            t, carry = level_t(pool, M, budget, carry)      # once, for the level
            pairs = cfg["sched"](pool, t, rng)              # same t the level clears
            if not pairs:
                break
            out, moduli = [], set()
            for i, j in pairs:
                v, nM = collimate(pool[i], pool[j], M, budget, rng, t, cfg["grow"])
                peak = max(peak, len(v))
                out.append(v); moduli.add(nM)
            assert len(moduli) == 1, f"level not atomic: moduli {moduli}"
            pool, M = out, moduli.pop()
    except NotImplementedError:
        return None
    return dict(variant=variant, n=n, budget=budget, levels=levels, seed=seed,
                solved=int(M == 1), queries=queries,
                bits_cleared=n - (M.bit_length() - 1), peak_list=peak,
                secs=round(time.time() - t0, 3))

FIELDS = ["variant","n","budget","levels","seed","solved","queries",
          "bits_cleared","peak_list","secs"]

def main():
    """Run a grid of trials to CSV, skipping cells already present.

    The run is resumable because the output is read back first: a sweep this
    size is interrupted often, and re-running completed cells would waste the
    seeds as well as the time.
    """
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="results.csv")
    p.add_argument("--seeds", type=int, default=200)
    p.add_argument("--procs", type=int, default=0)
    p.add_argument("--variants", default="blind,grow,paired")
    p.add_argument("--ns", default="24,28,32")
    p.add_argument("--budgets", default="12,16,20,24,28,32,40,48,64,80")
    p.add_argument("--levels", default="8,9,10,11")
    p.add_argument("--max-ops", type=float, default=2e8)
    a = p.parse_args()

    done = set()
    if os.path.exists(a.out):
        for row in csv.DictReader(open(a.out)):
            done.add((row["variant"], int(row["n"]), int(row["budget"]),
                      int(row["levels"]), int(row["seed"])))
        print(f"resuming: {len(done)} rows already done")

    jobs, skipped = [], 0
    for variant in a.variants.split(","):
        for n in map(int, a.ns.split(",")):
            for budget in map(int, a.budgets.split(",")):
                for levels in map(int, a.levels.split(",")):
                    # Cost of a cell is about 2^levels * budget^2 element
                    # operations; past --max-ops the cell is skipped rather
                    # than left to run for days.
                    if (1 << levels) * budget ** 2 > a.max_ops:
                        skipped += 1; continue
                    for seed in range(a.seeds):
                        k = (variant, n, budget, levels, seed)
                        if k not in done:
                            jobs.append(k)
    print(f"{len(jobs)} trials to run, {skipped} configs skipped as too large")
    if not jobs:
        return
    new = not os.path.exists(a.out)
    with open(a.out, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new: w.writeheader()
        with Pool(a.procs or cpu_count()) as pool:
            for i, res in enumerate(pool.imap_unordered(trial, jobs, chunksize=1), 1):
                if res: w.writerow(res)
                if i % 500 == 0:
                    f.flush(); print(f"{i}/{len(jobs)}", flush=True)
    print("done")

if __name__ == "__main__":
    main()
