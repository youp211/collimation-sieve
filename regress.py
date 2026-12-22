#!/usr/bin/env python3
"""Regression gates. Each gate encodes a finding, so the findings become
executable rather than prose that rots.

  ./regress.py              # all gates
  ./regress.py --quick      # skip the slow statistical gates
  ./regress.py --list       # what each gate locks in

Exit 0 when every gate holds. XFAIL gates are known-broken and reported
separately -- if one starts passing, that is also news.
"""
import argparse, math, os, random, sys, time
from multiprocessing import Pool, cpu_count
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src")); sys.path.insert(0, os.path.join(HERE, "analysis"))
from deferred import collimate, level_t
from fitlib import strict_crossing

RESULTS = []
def gate(name, locks, xfail=False):
    def deco(fn):
        RESULTS.append((name, locks, fn, xfail)); return fn
    return deco

def schedule(mode, n, budget, levels, seed):
    rng = random.Random(seed)
    M, carry, ts = 1 << n, 0.0, []
    pool = [[0, rng.randrange(M)] for _ in range(1 << levels)]
    while len(pool) > 1 and M > 1:
        t, carry = level_t(pool, M, budget, carry, mode)
        if carry < 0.0:
            raise AssertionError(f"negative carry: {carry}")
        if carry > n:
            raise AssertionError(f"carry diverged past n: {carry}")
        ts.append(t)
        out, nM = [], M
        for i in range(0, len(pool)-1, 2):
            v, nM = collimate(pool[i], pool[i+1], M, budget, rng, t)
            out.append(v)
        pool, M = out, nM
    return int(M == 1), sum(ts), ts

@gate("determinism", "same seed reproduces the same run exactly")
def g_determinism():
    for args in (("greedy",20,18,8,7), ("deferred",24,22,8,11)):
        a, b = schedule(*args), schedule(*args)
        if a != b: return f"{args} not reproducible"
    return None

@gate("bit-accounting", "FINDINGS 3: carry accumulates, sum(t) never exceeds n")
def g_bits():
    for mode in ("greedy", "deferred"):
        for n, b, L in ((20,18,8), (24,22,8), (28,26,9)):
            for s in range(40):
                solved, st, ts = schedule(mode, n, b, L, 1000+s)
                if st > n: return f"{mode} n={n} b={b} cleared {st} > n"
                if any(t < 0 for t in ts): return f"{mode} negative t: {ts}"
    return None

@gate("mechanism", "FINDINGS 9: solved iff the cleared bits sum to exactly n")
def g_mechanism():
    for mode in ("greedy", "deferred"):
        for n, b, L in ((20,16,8), (20,18,8), (24,24,8), (24,28,8)):
            for s in range(40):
                solved, st, _ = schedule(mode, n, b, L, 2000+s)
                if solved != int(st == n): return f"{mode} n={n} b={b}: solved={solved} sum={st}"
    return None

@gate("feasibility", "FINDINGS 9: never solves iff max sum(t) < n, 48/48 cells")
def g_feasible():
    for mode in ("greedy", "deferred"):
        for n, b, L in ((20,14,8), (20,18,8), (24,22,8), (24,28,8)):
            rs = [schedule(mode, n, b, L, 3000+s) for s in range(60)]
            dead = not any(r[0] for r in rs)
            ceiling = max(r[1] for r in rs)
            if dead != (ceiling < n): return f"{mode} n={n} b={b}: dead={dead} ceiling={ceiling} n={n}"
    return None

def _ceiling(job):
    """Pool worker: max sum(t) over seeds for one (n, budget, levels) cell."""
    n, b, L = job
    return (n, b, L, max(schedule("deferred", n, b, L, 4000+s)[1] for s in range(30)))

@gate("closed-form", "FINDINGS 12: L_min = ceil(n/floor(log2 b)) + growth, deferred exact")
def g_closed():
    GROWTH = {"greedy": 2, "deferred": 3}
    cells = {}
    jobs = []
    for n in (20, 28, 36):
        for b in (22, 26, 48):
            p = -(-n // int(math.log2(b))) + GROWTH["deferred"]
            cells[(n, b)] = p
            jobs += [(n, b, p-1), (n, b, p)]
    with Pool(min(cpu_count(), len(jobs))) as pool:
        got = {(n, b, L): mx for n, b, L, mx in pool.map(_ceiling, jobs)}
    bad = []
    for (n, b), p in cells.items():
        below, at = got[(n, b, p-1)], got[(n, b, p)]
        if not (below < n <= at): bad.append((n, b, p, below, at))
    # 29/30 in the full grid, so allow at most one miss across these 9 spot cells
    return f"{len(bad)} cells off: {bad}" if len(bad) > 1 else None

@gate("estimator-recovery", "CHANGELOG: strict_crossing recovers a known crossing")
def g_recovery():
    rng = random.Random(99)
    true, slope = 18.06, 8.0
    pts = [(b, sum(rng.random() < 1/(1+math.exp(-slope*(math.log2(b)-math.log2(true))))
                   for _ in range(4000)), 4000) for b in (16,17,18,19,20,21)]
    r, why = strict_crossing(pts)
    if r is None: return f"refused a usable grid: {why}"
    if abs(r[0]-true) > 4*r[1]: return f"recovered {r[0]:.3f} vs true {true}"
    return None

def _dst_cells():
    """The gate's subject, imported from remote/ rather than reimplemented.
    CHANGELOG 19 is what reimplementing a thing under test costs."""
    sys.path.insert(0, os.path.join(HERE, "remote"))
    import dst_cells
    return dst_cells


@gate("memory-model",
      "CHANGELOG 48: predicted peak RSS is never below measured, 29 cells")
def g_memory_model():
    """results/memcal.csv is the measurement; this locks the model to it.

    The direction is the whole point. A refusal gate that under-predicts lets
    the run that CHANGELOG 37 records through, so `low` is a failure and `high`
    is only a cost. The 1.30 ceiling is the measured worst over-prediction
    (1.27x at n=80 budget=128 arity=3) with room for allocator noise; if a
    future measurement exceeds it the model has drifted and should be refitted,
    not have the ceiling raised.
    """
    import csv as _csv
    dc = _dst_cells()
    path = os.path.join(HERE, "results", "memcal.csv")
    if not os.path.exists(path):
        return "results/memcal.csv missing: run analysis/memcal.py"
    rows, low, high = 0, [], []
    for r in _csv.DictReader(open(path)):
        pred = dc.peak_bytes(int(r["n"]), int(r["budget"]), int(r["levels"]),
                             int(r["arity"]), r["mode"])
        ratio = pred / int(r["rss_bytes"])
        cell = f'n={r["n"]} b={r["budget"]} L={r["levels"]} {r["mode"]}'
        if ratio < 1.0: low.append(f"{cell} {ratio:.2f}x")
        if ratio > 1.30: high.append(f"{cell} {ratio:.2f}x")
        rows += 1
    if rows < 29: return f"only {rows} calibration rows; 29 were measured"
    if low: return f"UNDER-predicts (would not refuse an OOM): {low}"
    if high: return f"over-predicts past 1.30x (refuses runs that fit): {high}"
    return None


@gate("memory-refusal",
      "CHANGELOG 48: the gate refuses CHANGELOG 37's cell and passes one that fits")
def g_memory_refusal():
    """Both directions. A gate that refuses everything also never OOMs."""
    import contextlib, io
    dc = _dst_cells()
    with contextlib.redirect_stdout(io.StringIO()):   # it prints a table a call
        return _refusal_checks(dc)


def _refusal_checks(dc):
    class A:                      # the fields memory_gate reads
        budget, arity, mode, force_memory = 64, 2, "mask", False
        ram = 64.0                # GiB, CHANGELOG 37's machine

    # the cell that died: n=108 L=23 at 27 procs
    keep, rc = dc.memory_gate([(108, 23)], A, 27)
    if keep: return "did not refuse n=108 L=23 at 27 procs against 64 GiB"
    if rc != 1: return f"refused but carried exit code {rc}"

    # the boundary: accepted at exactly as many workers as fit, refused at one
    # more. This is the arithmetic the OOM turned on, so it is checked on both
    # sides rather than only where it is comfortable.
    per = dc.peak_bytes(108, 64, 23, 2, "mask")
    fit = int(A.ram * 2 ** 30) // per
    if fit < 1: return f"n=108 L=23 predicted at {per/2**30:.1f} GiB/proc"
    keep, _ = dc.memory_gate([(108, 23)], A, fit)
    if not keep: return f"refused n=108 L=23 at {fit} procs, which fits"
    keep, _ = dc.memory_gate([(108, 23)], A, fit + 1)
    if keep: return f"accepted n=108 L=23 at {fit + 1} procs, which does not"

    # a cell that fits must not be refused
    keep, rc = dc.memory_gate([(40, 17)], A, 27)
    if not keep: return "refused n=40 L=17 at 27 procs, which needs ~2 GiB"
    if rc != 0: return f"passed a fitting cell but carried exit code {rc}"

    # mixed: the fitting cell survives, the other does not, exit code is set
    keep, rc = dc.memory_gate([(40, 17), (108, 23)], A, 27)
    if keep != [(40, 17)]: return f"mixed list kept {keep}"
    if rc != 1: return f"mixed list carried exit code {rc}"

    # mask_fast pays no bucket dict, so a cell that budget 1024 refuses under
    # mask must pass under mask_fast -- the measured 61.5 MiB vs 2.2 MiB term
    class B(A):
        budget, ram = 1024, 2.0
    if dc.memory_gate([(80, 6)], B, 27)[0]:
        return "budget 1024 at 27 procs passed under mask, with 2 GiB"
    class C(B):
        mode = "mask_fast"
    if not dc.memory_gate([(80, 6)], C, 27)[0]:
        return "mask_fast refused a cell whose dict it never builds"

    # --force-memory runs it anyway
    class F(A):
        force_memory = True
    keep, _ = dc.memory_gate([(108, 23)], F, 27)
    if keep != [(108, 23)]: return "--force-memory did not override the refusal"
    return None


@gate("grid-refusal", "FINDINGS 7: strict_crossing refuses a grid too coarse")
def g_refusal():
    pts = [(16, 10, 1000), (32, 1000, 1000), (64, 1000, 1000)]
    r, why = strict_crossing(pts)
    return None if r is None else f"accepted a power-of-two grid: {r}"

@gate("percentile-coverage",
      "FINDINGS 15: bootstrap PERCENTILE intervals cover ~95% on a logistic curve")
def g_pct_coverage():
    from bootlib import boot
    rng = random.Random(17); true, slope, hits, tot = 18.06, 8.0, 0, 0
    for _ in range(120):
        pts = []
        for b in (16, 17, 18, 19, 20, 21):
            pr = 1/(1+math.exp(-slope*(math.log2(b)-math.log2(true))))
            pts.append((b, sum(rng.random() < pr for _ in range(800)), 800))
        br = boot(pts, strict_crossing, B=120, seed=rng.randrange(1 << 30))
        if br.lo is None: continue
        tot += 1; hits += br.lo <= true <= br.hi
    cov = hits/tot if tot else 0
    return None if cov >= 0.90 else f"percentile coverage {cov:.3f} of {tot}, want >=0.90"

@gate("kinked-bias",
      "Locks +0.044 on the UNCALIBRATED kinked curve at b50 = 18.06, as a "
      "change-detector for that curve. Not a property of the estimator: the "
      "same curve gives +0.0015 with the crossing on a grid point and -0.109 "
      "at 0.8 of a step, and the ranking of the fits changes with it "
      "(CHANGELOG 47, 49). FINDINGS 16's 'IRREDUCIBLE' is true at this offset.")
def g_kinked_bias():
    def kinked(b, segs=((0.6, 21.0), (1.0, 4.0), (10.0, 10.0))):
        x = math.log2(b) - math.log2(18.06); y, rem = 0.0, abs(x)
        for w, sl in segs:
            step = min(rem, w/sl); y += step*sl; rem -= step
            if rem <= 0: break
        return 1/(1+math.exp(-math.copysign(y, x)))
    rng = random.Random(31); vals = []
    for _ in range(200):
        pts = [(b, sum(rng.random() < kinked(b) for _ in range(800)), 800)
               for b in (16, 17, 18, 19, 20, 21)]
        r, _ = strict_crossing(pts)
        if r: vals.append(r[0])
    bias = sum(vals)/len(vals) - 18.06
    return None if 0.02 <= bias <= 0.07 else f"bias {bias:+.4f}, expected +0.044 (0.02..0.07)"

def _unused_old_coverage():
    from bootlib import boot
    def kinked(b, segs=((0.6, 21.0), (1.0, 4.0), (10.0, 10.0))):
        x = math.log2(b) - math.log2(18.06); y, rem = 0.0, abs(x)
        for w, sl in segs:
            step = min(rem, w/sl); y += step*sl; rem -= step
            if rem <= 0: break
        return 1/(1+math.exp(-math.copysign(y, x)))
    rng = random.Random(7); hits = tot = 0
    for _ in range(120):
        pts = [(b, sum(rng.random() < kinked(b) for _ in range(800)), 800)
               for b in (16, 17, 18, 19, 20, 21)]
        br = boot(pts, strict_crossing, B=120, seed=rng.randrange(1 << 30))
        if br.lo is None: continue
        tot += 1; hits += br.lo <= 18.06 <= br.hi
    cov = hits/tot if tot else 0
    return None if cov >= 0.92 else f"percentile coverage {cov:.3f} of {tot} on a kinked curve, want >=0.92"

@gate("bracket-agreement",
      "strict_crossing is bracket-insensitive ON LOGISTIC DATA. Does NOT cover "
      "FINDINGS 13: synthetic logistic draws do not reproduce the real 0.21 "
      "disagreement, because real curves are kinked. Needs a real-data gate.")
def g_bracket():
    import random as _r
    true, slope = 18.06, 8.0
    def measure(grid, seed):
        rng = _r.Random(seed); pts = []
        for b in grid:
            pr = 1/(1+math.exp(-slope*(math.log2(b)-math.log2(true))))
            pts.append((b, sum(rng.random() < pr for _ in range(4000)), 4000))
        return strict_crossing(pts)[0]
    bad = []
    for k in range(40):
        a = measure((15, 16, 17, 18, 21, 24), 6000+k)      # brackets lower
        b = measure((16, 19, 20, 21, 22, 23), 7000+k)      # brackets higher
        if not a or not b: continue
        if abs(a[0]-b[0]) > 1.96*math.hypot(a[1], b[1]): bad.append((k, a[0], b[0]))
    return None if len(bad) <= 2 else (f"{len(bad)}/40 pairs disagree beyond "
                                       f"their intervals, e.g. {bad[:3]}")

@gate("golden-trace",
      "CHANGELOG 51: the 12 golden traces (80 levels) in bench/golden.json "
      "reproduce byte-identically; an interpreter change alone is not a "
      "difference")
def g_golden_trace():
    """The project's one BEHAVIOUR pin, run from inside the property runner.

    CHANGELOG 51: before this gate the benchmark sat outside regress.py, and
    its diff() counted the recorded interpreter version as a difference, so
    "twelve gates pass" never included the pin and the pin itself asserted
    nothing on any interpreter but the one that recorded golden.json. The
    gate reports trace differences and nothing else: a PASS line has nowhere
    to carry a caveat, so an interpreter note does not belong in it.

    bench/benchmark.py is loaded by path, not by module name, so the file this
    gate ran is the one beside regress.py whatever sys.modules holds. That file
    does `from trace import run`, meaning analysis/trace.py, which shadows the
    stdlib `trace` module by sys.path order alone; if the stdlib module is
    already imported in this process the import would raise, and the gate
    would FAIL on an ImportError rather than on a trace. It checks first and
    says so instead.
    """
    import importlib.util, json as _json
    want = os.path.realpath(os.path.join(HERE, "analysis", "trace.py"))
    t = sys.modules.get("trace")
    if t is not None and os.path.realpath(getattr(t, "__file__", "") or "") != want:
        return (f"stdlib trace already imported ({getattr(t, '__file__', '?')}); "
                f"bench/benchmark.py's `from trace import run` needs {want}")
    spec = importlib.util.spec_from_file_location(
        "benchmark", os.path.join(HERE, "bench", "benchmark.py"))
    bm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bm)
    if not hasattr(bm, "python_known"):
        return ("bench/benchmark.py predates CHANGELOG 51 (no python_known): "
                "the gate would fail on the interpreter line, not on a trace")
    old = _json.load(open(bm.GOLDEN))
    d = bm.diff(old, bm.collect())
    if not d: return None
    return f"{len(d)} trace difference(s), first: {d[0].strip()}"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for name, locks, _, xf in RESULTS:
            print(f"{'XFAIL' if xf else '  ok ':>6}  {name:<20} {locks}")
        return 0
    slow = {"closed-form", "se-coverage"}
    fails = xfails = unexpected = 0
    t0 = time.time()
    for name, locks, fn, xf in RESULTS:
        if a.quick and name in slow:
            print(f"{'SKIP':>7}  {name}"); continue
        t = time.time()
        try: why = fn()
        except Exception as e: why = f"{type(e).__name__}: {e}"
        dt = time.time()-t
        if why is None and not xf: print(f"{'PASS':>7}  {name:<20} {dt:>5.1f}s")
        elif why is None and xf:
            print(f"{'XPASS':>7}  {name:<20} {dt:>5.1f}s  <- now passing, update the gate")
            unexpected += 1
        elif xf:
            print(f"{'XFAIL':>7}  {name:<20} {dt:>5.1f}s  {why}"); xfails += 1
        else:
            print(f"{'FAIL':>7}  {name:<20} {dt:>5.1f}s  {why}"); fails += 1
    print(f"\n  {fails} failed, {xfails} known-broken, {unexpected} unexpectedly passing"
          f"   ({time.time()-t0:.0f}s)")
    return 1 if (fails or unexpected) else 0

if __name__ == "__main__":
    sys.exit(main())
