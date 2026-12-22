#!/usr/bin/env python3
"""Classify named (n, levels) cells at a stated budget and seed count, on dst.

Deliberately does NOT embed its own copy of the sieve. `remote/dst_run.py`
carries a duplicate that had to be verified behaviourally identical to
production, and CHANGELOG 19 records a benchmark that went blind to three real
perturbations because `analysis/trace.py` had reimplemented collimation. This
script imports `sieve_modes` from its own directory instead, so there is nothing
to drift.

Copy BOTH files to dst:

    scp src/sieve_modes.py remote/dst_cells.py pc:~/
    ssh pc 'python3 dst_cells.py --cells 80:17,80:18 --seeds 600'

Resumable: a cell already in the CSV at >= the requested seed count is skipped.
SIGINT-safe: workers ignore it, the parent records the completed batches and
stops (the defect in CHANGELOG 22).

Seed counts. An earlier version of this docstring argued that a few hundred
seeds classify a cell decisively, because measured rates were either 0.47-1.00
or below 1e-3 with nothing between. That band is populated -- see CHANGELOG 39:
n=28 budget=16 L=10 gives 0.0120, 0.0650 and 0.0687 under three policies -- and
the argument was circular, since the gap was what the low seed counts had been
used to establish. A cell at a true rate of 0.012 shows zero solves 9% of the
time at 200 seeds and 30% at 100.

Use 600+ seeds before calling a cell unsolvable. 200 seeds distinguishes a rate
near 0.5 from one near zero and nothing finer; a 0/200 result bounds the rate
only under 0.015, which does not separate "unsolvable" from "solves one time in
eighty". Large seed counts are for tight rule-of-three bounds and for any cell
whose rate could lie between 1e-3 and 0.05.
"""
import argparse, csv, math, os, random, signal, sys, time
from multiprocessing import Pool, cpu_count

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sieve_modes as sm                            # noqa: E402
from sieve_modes import trial, collimate, level_t   # noqa: E402

FIELDS = ["utc", "n", "budget", "levels", "arity", "mode", "carry", "seeds",
          "base", "solves", "rate", "bound95", "best_sum_t", "secs", "status"]
LOSS_FIELDS = ["utc", "n", "budget", "levels", "arity", "carry", "seeds",
               "level_index", "mean_loss", "n_obs"]
STOP = False


def _on_sigint(signum, frame):
    global STOP
    STOP = True
    print("\n  interrupt: finishing the current batch, then recording.",
          flush=True)


def _worker_init(theta=0, lam=0.0):
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    sm.ADAPTIVE_THETA = theta
    sm.ADAPTIVE_LAMBDA = lam


def ideal_m_seq(n, b, L, arity, carry_mode):
    """The ideal schedule's own survivor count at each level. This is the
    baseline loss is measured against. Measuring against the budget instead
    charges the ideal schedule for its own 0,0,2 prefix -- a constant 4 bits
    per run at budget 64, which is CHANGELOG 31."""
    M, carry = 1 << n, 0.0
    npool, m, ms = arity ** L, 2, []
    while npool > 1 and M > 1:
        ms.append(m)
        t, carry = level_t([[0] * m] * arity, 1 << 60, b, carry, carry_mode,
                           arity)
        p = m ** arity
        m = min(p >> t, b) if (t or p > b) else p
        M >>= t
        npool //= arity
    return ms


def loss_profile(n, b, L, arity, mode, carry_mode, seeds, base, procs,
                 theta=0, lam=0.0):
    """Per-level-index loss, averaged over seeds.

    lambda (mean loss per productive level) was measured to GROW with depth:
    0.121, 0.183, 0.271, 0.349, 0.435, 0.452 at 4, 5, 7, 8, 10, 11 productive
    levels, budget 64. That makes total loss ~0.049*L^2 and predicts a ceiling
    on n at fixed budget. But lambda/L reads 0.030, 0.037, 0.039, 0.044, 0.044,
    0.041 -- flat then falling, so lambda may be saturating instead, in which
    case total loss is linear and there is no ceiling.

    This resolves it by the mechanism rather than by more cells: if loss per
    level rises with the LEVEL INDEX and keeps rising, lambda grows; if the
    profile flattens at some depth, lambda saturates there.
    """
    ms = ideal_m_seq(n, b, L, arity, carry_mode)
    with Pool(procs, initializer=_worker_init, initargs=(theta, lam)) as p:
        rows = p.map(_loss_one,
                     [(n, b, L, arity, mode, carry_mode, base + s, ms)
                      for s in range(seeds)], chunksize=16)
    acc = {}
    for prof in rows:
        for idx, v in prof:
            tot, cnt = acc.get(idx, (0.0, 0))
            acc[idx] = (tot + v, cnt + 1)
    return {k: (t / c, c) for k, (t, c) in sorted(acc.items())}


def _loss_one(a):
    n, b, L, arity, mode, carry_mode, seed, ms = a
    rng = random.Random(seed)
    M, carry = 1 << n, 0.0
    pool = [[0, rng.randrange(M)] for _ in range(arity ** L)]
    lv, prof = 0, []
    while len(pool) > 1 and M > 1:
        m = min(len(v) for v in pool)
        mi = ms[lv] if lv < len(ms) else b
        if mi > 1 and m > 1 and mi ** arity > b:
            # r*delta, not 2*delta: level_t takes want = log2(m**r / b)
            # = r*log2(m) - log2(b), so a shortfall of delta in log2(m)
            # costs arity*delta bits. Identical at arity 2, so every
            # prior profile stands.
            prof.append((lv, arity * (math.log2(mi) - math.log2(m))))
        t, carry = level_t(pool, M, b, carry, carry_mode, arity)
        out, nM = [], M
        for i in range(0, len(pool) - arity + 1, arity):
            v, nM = collimate(pool[i:i + arity], M, b, rng, t, mode)
            out.append(v)
        if not out:
            break
        pool, M = out, nM
        lv += 1
    return prof


def job(a):
    n, b, L, arity, mode, carry, s = a
    r = trial((mode, carry, arity, n, b, L, s))
    return r["solved"], r["sum_t"]


def _deficit_one(a):
    n, b, L, arity, mode, carry, seed = a
    r = trial((mode, carry, arity, n, b, L, seed))
    return n - r["sum_t"]


def deficit_stats(n, b, L, arity, mode, carry, seeds, base, procs, theta=0,
                  lam=0.0):
    """Mean, variance and Fano of the deficit, plus the rate.

    FINDINGS 29's gate is a statement about the deficit DISTRIBUTION, so the
    rate alone cannot test it: inferring the mean from the rate via -ln(rate)
    assumes the Poisson relation the gate is being checked for. This records
    the distribution itself.
    """
    with Pool(procs, initializer=_worker_init, initargs=(theta, lam)) as p:
        ds = p.map(_deficit_one,
                   [(n, b, L, arity, mode, carry, base + s)
                    for s in range(seeds)], chunksize=32)
    k = len(ds)
    mean = sum(ds) / k
    var = sum((d - mean) ** 2 for d in ds) / k
    zero = sum(1 for d in ds if d == 0)
    return mean, var, (var / mean if mean > 0 else float("nan")), zero / k, ds


def _clabel(a):
    """carry policy as recorded. The dial rides in this field so the CSV keeps
    its 15 columns and rows written before --theta existed stay readable."""
    if a.carry == "adaptive":
        return f"adaptive:{a.theta:+d}"
    if a.carry == "gradient":
        return f"gradient:{a.lam:g}"
    return a.carry


def done_cells(path, seeds, clabel):
    """Resume key includes the carry label. Without it, sweeping policies on one
    cell silently skips every run after the first: the second call finds the
    cell present at full seed count and treats it as cached. That cost a whole
    smoke test's worth of empty output before it was noticed, and it is the same
    failure mode as CHANGELOG 18 -- a no-op that reports success."""
    if not os.path.exists(path):
        return set()
    out = set()
    for r in csv.DictReader(open(path)):
        try:
            if int(r["seeds"]) >= seeds and r["status"] != "interrupted":
                out.add((int(r["n"]), int(r["budget"]), int(r["levels"]),
                         r.get("carry", "")))
        except (ValueError, KeyError):
            continue
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", required=True, help="n:levels,n:levels")
    ap.add_argument("--budget", type=int, default=64)
    ap.add_argument("--seeds", type=int, default=600)
    ap.add_argument("--batch", type=int, default=200)
    ap.add_argument("--arity", type=int, default=2)
    ap.add_argument("--mode", default="mask")
    ap.add_argument("--carry", default="deferred",
                    help="deferred | greedy | adaptive | gradient")
    ap.add_argument("--theta", type=int, default=0,
                    help="strength dial for --carry adaptive. Higher treats "
                         "more levels as having no slack, so it spends the "
                         "carry sooner. Tuned against P(deficit=0), the tail, "
                         "not the mean deficit. Measured at n=40 b=64 L=10: "
                         "theta 0 matches deferred's mean (0.465) at a higher "
                         "rate (0.705 vs 0.613) by raising Fano to 1.32; "
                         "theta +4 and above saturate at greedy.")
    ap.add_argument("--lam", type=float, default=0.0,
                    help="per-level expected loss for --carry gradient. The "
                         "bias becomes levels_left * lam, so the correction "
                         "scales with levels remaining instead of being one "
                         "constant. Measured by log2(budget): 4->0.5399, "
                         "5->0.4034, 6->0.2779, 7->0.1584, 8->0.1414, "
                         "10->0.0689.")
    ap.add_argument("--base", type=int, default=11_000_000)
    ap.add_argument("--procs", type=int, default=0)
    ap.add_argument("--out", default="dst_cells.csv")
    ap.add_argument("--sweep", default="",
                    help="comma-separated carry policies to run in turn on the "
                         "same cells, e.g. "
                         "deferred,greedy,adaptive:0,adaptive:2,adaptive:4 . "
                         "Each gets the full --procs rather than competing, "
                         "and each is recorded under its own carry label. Use "
                         "this instead of a shell loop: quoting a loop over "
                         "two fields per policy is how the first attempt lost "
                         "every --theta argument.")
    ap.add_argument("--deficit", action="store_true",
                    help="measure the deficit distribution (mean, variance, "
                         "Fano, P(deficit=0)) instead of the solve rate. "
                         "Required to test FINDINGS 29's dispersion gate under "
                         "any policy: the rate alone cannot, since -ln(rate) "
                         "assumes the Poisson relation being checked.")
    ap.add_argument("--loss", action="store_true",
                    help="measure the per-level loss profile instead of "
                         "solve rates; settles whether lambda saturates")
    ap.add_argument("--lossout", default="dst_loss.csv")
    a = ap.parse_args()
    signal.signal(signal.SIGINT, _on_sigint)
    sm.ADAPTIVE_THETA = a.theta
    sm.ADAPTIVE_LAMBDA = a.lam
    procs = a.procs or cpu_count()
    cells = [tuple(int(x) for x in c.split(":")) for c in a.cells.split(",")]
    if not os.path.exists(a.out):
        with open(a.out, "w", newline="") as f:
            csv.writer(f).writerow(FIELDS)
    if a.sweep:
        specs = []
        for tok in a.sweep.split(","):
            tok = tok.strip()
            if ":" in tok:
                name, val = tok.split(":", 1)
                name = name.strip()
                if name == "gradient":
                    specs.append((name, 0, float(val)))
                else:
                    specs.append((name, int(val), 0.0))
            else:
                specs.append((tok, 0, 0.0))
        rc = 0
        for name, th, lm in specs:
            a.carry, a.theta, a.lam = name, th, lm
            sm.ADAPTIVE_THETA = th
            sm.ADAPTIVE_LAMBDA = lm
            print(f"\n===== carry={_clabel(a)} =====", flush=True)
            # dispatch to the mode the flags ask for, not always solve-rate:
            # --sweep used to reach _run_cells unconditionally, so a swept
            # --deficit or --loss run silently measured something else.
            if a.deficit:
                rc = _run_deficit(a, procs, cells) or rc
            elif a.loss:
                rc = _run_loss(a, procs, cells) or rc
            else:
                rc = _run_cells(a, procs, cells) or rc
            if STOP:
                break
        return rc
    if a.deficit:
        return _run_deficit(a, procs, cells)
    if a.loss:
        return _run_loss(a, procs, cells)
    return _run_cells(a, procs, cells)


def _run_cells(a, procs, cells):
    skip = done_cells(a.out, a.seeds, _clabel(a))
    print(f"host={os.uname().nodename} procs={procs} python="
          f"{sys.version.split()[0]}")
    print(f"budget={a.budget} arity={a.arity} mode={a.mode} carry={a.carry} "
          f"seeds<={a.seeds} batch={a.batch} base={a.base}")
    print(f"out={a.out}\n")
    for (n, L) in cells:
        if (n, a.budget, L, _clabel(a)) in skip:
            print(f"  n={n} L={L}: cached, skipping", flush=True)
            continue
        print(f"  n={n} L={L}  ({a.arity**L:,} leaves)", flush=True)
        t0 = time.time()
        solves = best = seen = 0
        with Pool(procs, initializer=_worker_init,
                  initargs=(a.theta, a.lam)) as p:
            for start in range(0, a.seeds, a.batch):
                k = min(a.batch, a.seeds - start)
                args = [(n, a.budget, L, a.arity, a.mode, a.carry,
                         a.base + start + i) for i in range(k)]
                try:
                    res = p.map(job, args, chunksize=32)
                except KeyboardInterrupt:
                    break
                seen += k
                solves += sum(x[0] for x in res)
                best = max([best] + [x[1] for x in res])
                print(f"    {seen:>9,} seeds  {solves:>5} solves  "
                      f"best sum_t {best:>4}/{n}  {time.time()-t0:>6.0f}s  "
                      f"{seen/max(time.time()-t0,1e-9):>5.1f}/s", flush=True)
                if STOP:
                    break
        secs = time.time() - t0
        status = "interrupted" if (STOP and seen < a.seeds) else "done"
        rate = solves / seen if seen else 0.0
        bound = "" if solves else (f"{3.0/seen:.2e}" if seen else "")
        with open(a.out, "a", newline="") as f:
            csv.writer(f).writerow([
                time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), n,
                a.budget, L, a.arity, a.mode, _clabel(a), seen, a.base, solves,
                f"{rate:.6f}", bound, best, f"{secs:.1f}", status])
        verdict = (f"SOLVES, rate {rate:.4f}" if solves
                   else f"no solve; rate < {bound} at 95%")
        print(f"  => n={n} L={L} budget={a.budget}: {verdict}. "
              f"best sum_t {best}/{n}\n", flush=True)
        if STOP:
            print("  stopping after interrupt.", flush=True)
            break
    print("done.")
    return 0


def _run_deficit(a, procs, cells):
    print(f"host={os.uname().nodename} procs={procs} python="
          f"{sys.version.split()[0]}")
    print(f"DEFICIT  budget={a.budget} arity={a.arity} carry={_clabel(a)} "
          f"seeds={a.seeds} base={a.base}\n")
    print(f"  {'cell':<14}{'mean':>8}{'var':>8}{'Fano':>8}{'rate':>8}"
          f"{'exp(-mean)':>12}{'verdict':>14}")
    for (n, L) in cells:
        mean, var, fano, rate, ds = deficit_stats(
            n, a.budget, L, a.arity, a.mode, a.carry, a.seeds, a.base, procs,
            a.theta, a.lam)
        emu = math.exp(-mean)
        if fano != fano:
            verdict = "no deficit"
        elif fano > 1.15:
            verdict = "OVER-disp"
        elif fano >= 0.75:
            verdict = "Poisson ok"
        else:
            verdict = "under-disp"
        print(f"  n={n} L={L:<9}{mean:>8.3f}{var:>8.3f}{fano:>8.3f}"
              f"{rate:>8.3f}{emu:>12.3f}{verdict:>14}", flush=True)
        if STOP:
            break
    print("done.")
    return 0


def _run_loss(a, procs, cells):
    if not os.path.exists(a.lossout):
        with open(a.lossout, "w", newline="") as f:
            csv.writer(f).writerow(LOSS_FIELDS)
    print(f"host={os.uname().nodename} procs={procs} python="
          f"{sys.version.split()[0]}")
    print(f"LOSS PROFILE  budget={a.budget} arity={a.arity} carry={a.carry} "
          f"seeds={a.seeds} base={a.base}")
    print(f"out={a.lossout}\n")
    for (n, L) in cells:
        t0 = time.time()
        prof = loss_profile(n, a.budget, L, a.arity, a.mode, a.carry,
                            a.seeds, a.base, procs, a.theta, a.lam)
        if not prof:
            print(f"  n={n} L={L}: no productive levels\n", flush=True)
            continue
        lam = sum(v for v, _ in prof.values()) / len(prof)
        print(f"  n={n} L={L}  ({a.arity**L:,} leaves)  "
              f"{len(prof)} productive levels  {time.time()-t0:.0f}s")
        print(f"    {'level':>7}{'mean loss':>12}{'obs':>8}")
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with open(a.lossout, "a", newline="") as f:
            w = csv.writer(f)
            for idx, (v, c) in prof.items():
                print(f"    {idx:>7}{v:>12.4f}{c:>8}", flush=True)
                w.writerow([now, n, a.budget, L, a.arity, _clabel(a), a.seeds,
                            idx, f"{v:.6f}", c])
        print(f"    => lambda {lam:.4f} bits/level, lambda/L "
              f"{lam/len(prof):.5f}, total loss {lam*len(prof):.2f} bits\n",
              flush=True)
        if STOP:
            break
    print("done.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
