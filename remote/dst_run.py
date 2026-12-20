#!/usr/bin/env python3
"""Standalone long-run feasibility search. No repo dependencies -- one file.

Answers, for each (n, L): does the sieve ever solve, and at what rate. Counts
solves and bounds a zero with the rule of three. It does NOT extrapolate a
deficit tail; that method failed calibration (over-predicted by >53x on a cell
whose true rate was zero), so this trades cleverness for compute.

  python3 dst_run.py --n 72 --levels 15,16,17 --budget 64 --seeds 20000

Resumable: appends to the CSV after every batch and skips (n, L) pairs already
finished, so it survives Ctrl-C, a disconnect, or a reboot.

  nohup python3 dst_run.py --n 72 --levels 15,16,17 --seeds 20000 \
        > dst_72.log 2>&1 &
  tail -f dst_72.log
"""
import argparse, csv, math, os, random, signal, sys, time
from multiprocessing import Pool, cpu_count

# ---------------------------------------------------------------- simulator
def level_t(pool, M, budget, carry, carry_mode, arity):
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

def collimate(vs, M, budget, rng, t, mode):
    product = 1
    for v in vs: product *= len(v)
    acc = [0]
    for v in vs:
        acc = [(a + b) % M for a in acc for b in v]
    if t == 0 and product <= budget:
        return acc, M
    if mode == "mask":
        key = lambda s: s & ((1 << t) - 1); newM = M >> t
    else:
        S = max(1, M >> t); key = lambda s: s // S; newM = S
    buckets = {}
    for s in acc:
        buckets.setdefault(key(s), []).append(s)
    keys = list(buckets)
    chosen = rng.choices(keys, weights=[len(buckets[k]) for k in keys])[0]
    if mode == "mask":
        surv = [(s - chosen) >> t for s in buckets[chosen]]
    else:
        S = max(1, M >> t); surv = [s - chosen * S for s in buckets[chosen]]
    if len(surv) > budget:
        surv = rng.sample(surv, budget)
    return surv, newM

def trial(args):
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
        if not out: break
        pool, M = out, nM
    return int(M == 1), sum(ts)

# ------------------------------------------------------------------ driver
STOP = False
def _sigint(sig, frm):
    global STOP; STOP = True
    print("\n  interrupt: finishing this batch, then exiting cleanly", flush=True)
signal.signal(signal.SIGINT, _sigint)

def start_levels(n, budget, arity):
    """Where to begin the L search. Heuristic, not a prediction: the measured
    effective yield was 16/3 bits per level at budget 64 against a nominal
    floor(log2 64) = 6, i.e. ~0.89 of nominal. Searches from two below."""
    nominal = max(1, int(math.log2(budget))) * max(1, arity - 1)
    eff = max(1.0, 0.89 * nominal)
    centre = int(math.ceil(n / eff)) + 3
    return [L for L in range(max(1, centre - 2), centre + 4)]

FIELDS = ["utc", "n", "budget", "levels", "arity", "mode", "carry",
          "seeds_done", "solves", "best_sum_t", "secs", "status"]

def done_pairs(path):
    out = {}
    if not os.path.exists(path): return out
    for r in csv.DictReader(open(path)):
        if r.get("status") in ("solved", "exhausted"):
            out[(int(r["n"]), int(r["levels"]))] = r
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", required=True, help="comma separated, e.g. 72,78,86")
    ap.add_argument("--levels", default="", help="comma separated; omit to search "
                    "around a heuristic start (see start_levels)")
    ap.add_argument("--budget", type=int, default=64)
    ap.add_argument("--arity", type=int, default=2)
    ap.add_argument("--mode", default="mask", choices=["mask", "interval"])
    ap.add_argument("--carry", default="deferred", choices=["greedy", "deferred"])
    ap.add_argument("--seeds", type=int, default=20000, help="cap per (n, L)")
    ap.add_argument("--batch", type=int, default=200)
    ap.add_argument("--procs", type=int, default=0)
    ap.add_argument("--base", type=int, default=20_000_000)
    ap.add_argument("--out", default="dst_results.csv")
    a = ap.parse_args()
    global STOP
    procs = a.procs or cpu_count()
    NSs = [int(x) for x in a.n.split(",")]

    if not os.path.exists(a.out):
        with open(a.out, "w", newline="") as f:
            csv.writer(f).writerow(FIELDS)
    skip = done_pairs(a.out)

    print(f"host={os.uname().nodename} procs={procs} python={sys.version.split()[0]}")
    print(f"n={NSs} budget={a.budget} arity={a.arity} mode={a.mode} "
          f"carry={a.carry} levels={a.levels or 'auto'} "
          f"seeds<={a.seeds} batch={a.batch}")
    print(f"out={a.out}\n", flush=True)

    for N in NSs:
        Ls = ([int(x) for x in a.levels.split(",")] if a.levels
              else start_levels(N, a.budget, a.arity))
        fin = sorted(k[1] for k in skip if k[0] == N)
        print(f"=== n={N}   levels to try {Ls}   finished already: {fin}",
              flush=True)
        for L in Ls:
            if STOP: break
            if (N, L) in skip:
                r = skip[(N, L)]
                print(f"  L={L}: cached {r['status']} "
                      f"({r['solves']} solves / {r['seeds_done']} seeds)", flush=True)
                if r["status"] == "solved": break
                continue
            est = a.arity ** L
            print(f"  L={L}  ({est:,} leaves)", flush=True)
            t0 = time.time(); seen = solves = 0; best = 0
            # workers ignore SIGINT: the parent handles it, so a batch finishes
            # and its result is kept instead of 28 workers dying on a closed pipe
            def _worker_init():
                signal.signal(signal.SIGINT, signal.SIG_IGN)
            with Pool(procs, initializer=_worker_init) as p:
                while seen < a.seeds and not STOP:
                    nb = min(a.batch, a.seeds - seen)
                    jobs = [(a.mode, a.carry, a.arity, N, a.budget, L,
                             a.base + seen + i) for i in range(nb)]
                    try:
                        out = p.map(trial, jobs, chunksize=1)
                    except KeyboardInterrupt:
                        STOP = True
                        print("     interrupt during batch; recording what is "
                              "complete", flush=True)
                        break
                    for sv, st in out:
                        solves += sv; best = max(best, st)
                    seen += nb
                    el = time.time() - t0
                    print(f"     {seen:>8,} seeds  {solves:>4} solves  "
                          f"best sum_t {best:>4}/{N}  {el:>7.0f}s  "
                          f"{seen/max(el,1e-9):>6.1f}/s", flush=True)
                    if solves: break
            status = "solved" if solves else ("interrupted" if STOP else "exhausted")
            with open(a.out, "a", newline="") as f:
                csv.writer(f).writerow([
                    time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), N,
                    a.budget, L, a.arity, a.mode, a.carry, seen, solves, best,
                    f"{time.time()-t0:.1f}", status])
            if solves:
                print(f"  => n={N} L={L} SOLVES, rate ~{solves/seen:.2e}\n", flush=True)
                break
            print(f"  => n={N} L={L} no solve in {seen:,}. Rule of three: rate < "
                  f"{3.0/seen:.2e} at 95%. best sum_t {best}/{N}\n", flush=True)

    print("done." if not STOP else "stopped early; rerun the same command to resume.")

if __name__ == "__main__":
    main()
