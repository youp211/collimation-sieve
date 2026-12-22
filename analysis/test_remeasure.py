#!/usr/bin/env python3
"""Verification for the extension pass in remeasure.py (CHANGELOG 50).

remeasure.main() is run against a synthetic trial whose solve rate is a known
logistic in log2(budget), local slope 14 logit units (the measured median,
CHANGELOG 49), with ONE curve for the locate seeds and ANOTHER for the deep
seeds. That lets the locate bracket miss the deep crossing on purpose, which is
the CHANGELOG 14 defect, and the pass is then checked scenario by scenario:

  up      deep crossing just above the locate bracket -> one budget added above, b50 within 0.3 of truth
  down    just below it                               -> one budget added below, b50 within 0.3 of truth
  cap     far above it                                -> --max-extend budgets added, still refused, note says so
  mixed   deep rates non-monotone about 0.5           -> nothing added, refused, note carries the rates
  off     the 'up' curve with --max-extend 0          -> pre-50 behaviour: refused, no extension
  clean   crossing inside the bracket                 -> no extension; row identical with --max-extend 3 and 0

The record path is pointed at a temporary directory, so analysis/REMEASURE.tsv
is never written, and the process pool is replaced by a plain map. Exit 0 when
every scenario holds; each failing check is printed.

  python3 analysis/test_remeasure.py
"""
import contextlib, io, math, os, random, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import remeasure

SLOPE = 14.0                     # logit units per log2(budget)
BASE, LOCATE, DEEP = 20_000_000, 500, 2000

def logistic(b, b50):
    return 1.0 / (1.0 + math.exp(-SLOPE * (math.log2(b) - math.log2(b50))))

def make_trial(locate_b50, deep_b50, deep_p=None):
    def trial(args):
        variant, n, budget, levels, seed = args
        if seed - BASE >= remeasure.DEEP_OFFSET:
            p = (deep_p or {}).get(budget, logistic(budget, deep_b50))
        else:
            p = logistic(budget, locate_b50)
        rng = random.Random(seed * 1_000_003 + budget * 7919)
        return dict(variant=variant, n=n, budget=budget, levels=levels, seed=seed,
                    solved=int(rng.random() < p))
    return trial

def scenario(trial, max_extend):
    tmp = tempfile.mkdtemp(prefix="remeasure-test-")
    remeasure.HERE = tmp
    remeasure.run = lambda jobs, procs: [trial(j) for j in jobs]
    sys.argv = ["remeasure.py", "--n", "28", "--levels", "10", "--variants", "grow",
                "--locate-seeds", str(LOCATE), "--deep-seeds", str(DEEP),
                "--base", str(BASE), "--max-extend", str(max_extend), "--procs", "1"]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        remeasure.main()
    with open(os.path.join(tmp, "REMEASURE.tsv")) as f:
        rows = [r.split("\t") for r in f.read().splitlines()[1:]]
    return buf.getvalue(), rows

FAILS = []
def check(cond, msg):
    print(("ok    " if cond else "FAIL  ") + msg)
    if not cond: FAILS.append(msg)

NB = remeasure.NOT_BRACKETED
# columns: 0 utc 1 params 2 variant 3 levels 4 b50 5 lo 6 hi 7 c 8 se_c 9 note

log, rows = scenario(make_trial(17.8, 18.3), 3); r = rows[0]
check(len(rows) == 1 and len(r) == 10, "up: one row of ten columns")
check(log.count("adding budget") == 1 and "adding budget 19" in log, "up: exactly one extension, budget 19")
check(r[4] != "" and abs(float(r[4]) - 18.3) < 0.3, f"up: b50 {r[4][:7]} within 0.3 of 18.3")
check("extended by [19]" in r[9] and "deep rates" in r[9], "up: note records the extension and the rates")
check("extend=3" in r[1], "up: params column records the cap")

log, rows = scenario(make_trial(18.2, 17.7), 3); r = rows[0]
check(log.count("adding budget") == 1 and "adding budget 17" in log, "down: exactly one extension, budget 17")
check(r[4] != "" and abs(float(r[4]) - 17.7) < 0.3, f"down: b50 {r[4][:7]} within 0.3 of 17.7")
check("extended by [17]" in r[9], "down: note records the extension")

log, rows = scenario(make_trial(17.8, 23.0), 3); r = rows[0]
check(log.count("adding budget") == 3, "cap: three extensions, then stop")
check(r[4] == "" and r[9].startswith(NB), "cap: still refused as not bracketed")
check("extended by [19, 20, 21]" in r[9] and "cap 3" in r[9], "cap: note names the budgets added and the cap")

log, rows = scenario(make_trial(17.8, 18.3, deep_p={16: 0.45, 17: 0.55, 18: 0.45}), 3); r = rows[0]
check("adding budget" not in log and "mixed about 0.5" in log, "mixed: no extension, reason printed")
check(r[4] == "" and r[9].startswith(NB) and "deep rates" in r[9], "mixed: refused, rates recorded")

log, rows = scenario(make_trial(17.8, 18.3), 0); r = rows[0]
check("adding budget" not in log and r[4] == "" and r[9].startswith(NB),
      "off: --max-extend 0 reproduces the pre-50 refusal")

log3, rows3 = scenario(make_trial(17.5, 17.5), 3)
log0, rows0 = scenario(make_trial(17.5, 17.5), 0)
check("adding budget" not in log3, "clean: bracketed at depth, no extension")
check(rows3[0][4] != "" and rows3[0][4:9] == rows0[0][4:9] and rows3[0][9] == rows0[0][9] == "",
      "clean: b50, interval, c, se_c identical with --max-extend 3 and 0; empty note")

print("\nALL PASS" if not FAILS else f"\n{len(FAILS)} FAILED")
sys.exit(1 if FAILS else 0)
