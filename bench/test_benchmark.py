#!/usr/bin/env python3
"""Verification for the benchmark verdict (CHANGELOG 51).

benchmark.main() is driven through sys.argv with collect() replaced by a
fixture and GOLDEN pointed at a file inside a temporary directory, so the real
bench/golden.json is only read -- for the fixtures, and for the sha256 taken
before and after -- and never written. The fixture is the recorded trace itself
(12 cells, 80 levels), perturbed where a case needs a difference, with the
interpreter version set per case so the outcome does not depend on which
Python runs this file.

What is checked, case by case:

  same        identical traces, recording version      -> 0, BENCHMARK OK, no CHANGED
  other       identical, version not yet verified      -> 0, OK names both versions, no CHANGED
  verified    identical, version in python_verified    -> 0, OK says so
  perturbed   one level field changed                  -> 1, names cell, level, field; no OK
  both        perturbed AND other version              -> 1 difference, trace line before the note
  accept      --accept-python, identical               -> 0, python_verified gains it, rest
                                                          untouched; rerun on that file: 0,
                                                          OK line, nothing written, file not
                                                          rewritten; recording version: 0,
                                                          plain OK line, nothing written
  refuse      --accept-python, one difference          -> 1, file byte-identical
  missing     no golden.json                           -> 2, with and without --accept-python
  known       python_known truth table
  diff        diff() unit: never an interpreter line; NEW, MISSING, level count
  cap         80 differences                           -> 40 printed, '... and 40 more'
  record      --record writes exactly json.dump(indent=1, sort_keys=True)
  flags       --record with --accept-python is refused by argparse
  untouched   bench/golden.json has the same sha256 after everything

Exit 0 when every check holds; each failing check is printed. The last line
counts the checks and cases actually run.

  python3 bench/test_benchmark.py
"""
import contextlib, copy, hashlib, io, json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import benchmark

REAL_GOLDEN = os.path.join(HERE, "golden.json")
def sha(path):
    with open(path, "rb") as f: return hashlib.sha256(f.read()).hexdigest()
SHA_BEFORE = sha(REAL_GOLDEN)

with open(REAL_GOLDEN) as f:
    BASE = json.load(f)
REC = BASE["python"]                       # the version the traces were recorded with
NEW = "3.98.7"                             # a version no golden file was ever recorded on
assert NEW != REC and NEW not in (BASE.get("python_verified") or [])
GOLDEN0 = {k: BASE[k] for k in ("python", "seed", "cells")}   # no python_verified
NCELLS = len(BASE["cells"])
NLEVELS = sum(len(v["levels"]) for v in BASE["cells"].values())
KEY = sorted(BASE["cells"])[0]
LVL = BASE["cells"][KEY]["levels"][2]["lvl"]

def fixture(version, cells=None):
    return {"python": version, "seed": BASE["seed"],
            "cells": copy.deepcopy(cells if cells is not None else BASE["cells"])}

def perturbed_cells():
    c = copy.deepcopy(BASE["cells"])
    c[KEY]["levels"][2]["chosen"] += 1
    return c

TMP = tempfile.TemporaryDirectory(prefix="benchmark-test-")
def dump(obj):
    return json.dumps(obj, indent=1, sort_keys=True)

def run(argv, golden, fix, label):
    """golden: dict to write first, or None for no file. fix: what collect() returns."""
    path = os.path.join(TMP.name, label, "golden.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if golden is not None:
        with open(path, "w") as f: f.write(dump(golden))
    benchmark.GOLDEN = path
    benchmark.collect = lambda: copy.deepcopy(fix)
    assert benchmark.GOLDEN != REAL_GOLDEN
    sys.argv = ["benchmark.py", *argv]
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = benchmark.main()
        except SystemExit as e:
            rc = e.code
    return rc, out.getvalue(), err.getvalue(), path

def read(path):
    with open(path) as f: return f.read()

def cells_segment(text):
    """The bytes of the file before the "python" key: with sort_keys that is the
    whole "cells" object."""
    return text.split('\n "python"')[0]

CHECKS, FAILS, CASES = [], [], []
def case(name): CASES.append(name)
def check(cond, msg):
    msg = f"{CASES[-1]}: {msg}"
    CHECKS.append(msg)
    print(("ok    " if cond else "FAIL  ") + msg)
    if not cond: FAILS.append(msg)

OKLINE = f"BENCHMARK OK: {NCELLS} traces, {NLEVELS} levels, byte-identical behaviour"

# -- same ---------------------------------------------------------------------
case("same")
rc, out, err, _ = run([], GOLDEN0, fixture(REC), "same")
check(rc == 0, "exit 0")
check(out.strip() == OKLINE, f"output is exactly the plain OK line: {out.strip()!r}")
check("CHANGED" not in out and err == "", "no CHANGED, nothing on stderr")

# -- other --------------------------------------------------------------------
case("other")
rc, out, err, _ = run([], GOLDEN0, fixture(NEW), "other")
check(rc == 0, "exit 0")
check(out.startswith(OKLINE), "starts with the OK line")
check(f"python {NEW}" in out and f"recorded on {REC}" in out, "names both versions")
check("not yet in python_verified" in out and "--accept-python" in out,
      "says the version is unverified and how to record it")
check("CHANGED" not in out and err == "", "no CHANGED, nothing on stderr")

# -- verified -----------------------------------------------------------------
case("verified")
g = dict(GOLDEN0, python_verified=[NEW])
rc, out, err, _ = run([], g, fixture(NEW), "verified")
check(rc == 0, "exit 0")
check(out.startswith(OKLINE) and "in python_verified" in out and "not yet" not in out,
      "OK line says the version is in python_verified")
check(f"python {NEW}" in out and f"recorded on {REC}" in out, "names both versions")

# -- perturbed ----------------------------------------------------------------
case("perturbed")
TRACE_LINE = f"  {KEY} level {LVL}: chosen "
rc, out, err, _ = run([], GOLDEN0, fixture(REC, perturbed_cells()), "perturbed")
check(rc == 1, "exit 1")
check(out.startswith("BENCHMARK CHANGED: 1 trace difference(s)"), "one trace difference")
check(TRACE_LINE in out, f"names the cell, the level and the field: {TRACE_LINE.strip()!r}")
check("BENCHMARK OK" not in out, "no BENCHMARK OK")
check("python" not in out, "no interpreter line when the interpreter is the same")
check("re-record" in out, "re-record advice present")

# -- both ---------------------------------------------------------------------
case("both")
rc, out, err, _ = run([], GOLDEN0, fixture(NEW, perturbed_cells()), "both")
check(rc == 1, "exit 1")
check(out.startswith("BENCHMARK CHANGED: 1 trace difference(s)"),
      "the count is 1: the interpreter is not counted as a difference")
NOTE = "the interpreter changed too"
check(NOTE in out and f"{REC} -> {NEW}" in out, "note names the interpreter change")
check(TRACE_LINE in out and NOTE in out and out.index(TRACE_LINE) < out.index(NOTE),
      "trace line printed before the interpreter note")
check("BENCHMARK OK" not in out, "no BENCHMARK OK")

# -- accept -------------------------------------------------------------------
case("accept")
rc, out, err, path = run(["--accept-python"], GOLDEN0, fixture(NEW), "accept")
before = dump(GOLDEN0); after = read(path); got = json.loads(after)
check(rc == 0, "exit 0")
check(got.get("python_verified") == [NEW], f"python_verified is [{NEW}]")
check(got["python"] == REC and got["seed"] == GOLDEN0["seed"], "python and seed untouched")
check(cells_segment(after) == cells_segment(before), "cells bytes unchanged")
check(f'\n "python": "{REC}"' in after, "python line bytes unchanged")
check(after == dump(got), "file is json.dump(indent=1, sort_keys=True) of its content")
check(f"recorded python {NEW}" in out and "BENCHMARK OK" in out, "says what it recorded")
# golden=None from here on: the file the first run wrote stays at `path`, so
# the reruns see exactly that file, not a copy this harness wrote over it.
mtime = os.stat(path).st_mtime_ns
rc2, out2, _, _ = run(["--accept-python"], None, fixture(NEW), "accept")
check(rc2 == 0 and read(path) == after and os.stat(path).st_mtime_ns == mtime,
      "rerun on the file the first run wrote: exit 0, same bytes, not rewritten")
check(out2.startswith(OKLINE) and "in python_verified" in out2,
      "rerun prints the OK line first: the traces were compared")
check("already in python_verified" in out2 and "nothing written" in out2,
      "rerun says the version is already there")
rc3, out3, _, path3 = run(["--accept-python"], GOLDEN0, fixture(REC), "accept-rec")
check(rc3 == 0 and read(path3) == before and "nothing written" in out3,
      "recording version itself: exit 0, nothing written")
check(out3.startswith(OKLINE + "\n"), "recording version itself: plain OK line first")
rc4, out4, _, _ = run([], None, fixture(NEW), "accept")
check(rc4 == 0 and "in python_verified" in out4 and "not yet" not in out4,
      "a plain check against the file --accept-python wrote reads it as verified")

# -- refuse -------------------------------------------------------------------
case("refuse")
rc, out, err, path = run(["--accept-python"], GOLDEN0, fixture(NEW, perturbed_cells()),
                         "refuse")
check(rc == 1, "exit 1")
check(read(path) == dump(GOLDEN0), "file byte-identical")
check(f"refusing to record python {NEW}: 1 trace difference(s)" in out, "refusal line")
check(TRACE_LINE in out and "BENCHMARK OK" not in out, "trace line shown, no BENCHMARK OK")

# -- missing ------------------------------------------------------------------
case("missing")
rc, out, err, path = run([], None, fixture(REC), "missing")
check(rc == 2 and "no golden.json" in err and out == "", "exit 2, message on stderr")
rc, out, err, path = run(["--accept-python"], None, fixture(REC), "missing")
check(rc == 2 and not os.path.exists(path), "--accept-python: exit 2, no file created")

# -- known --------------------------------------------------------------------
case("known")
pk = getattr(benchmark, "python_known", None)
check(callable(pk), "python_known exists")
if pk:
    check(pk({"python": REC}, REC) is True, "recording version -> True")
    check(pk({"python": REC}, NEW) is False, "other version, no list -> False")
    check(pk({"python": REC, "python_verified": [NEW]}, NEW) is True,
          "in python_verified -> True")
    check(pk({"python": REC, "python_verified": [NEW]}, "3.98.8") is False,
          "not in the list -> False")
    check(pk({"python": REC, "python_verified": [NEW]}, REC) is True,
          "recording version with a list present -> True")
    check(pk({}, REC) is False, "no python key -> False")
    check(pk({"python": REC, "python_verified": None}, NEW) is False, "null list -> False")
    check(pk({"python": benchmark.platform.python_version()}) is True,
          "version omitted -> the running interpreter")
    check(pk({"python": "0.0.0"}) is False, "version omitted, file says 0.0.0 -> False")

# -- diff ---------------------------------------------------------------------
case("diff")
check(benchmark.diff(GOLDEN0, fixture(NEW)) == [], "identical cells, other version -> no lines")
d = benchmark.diff(GOLDEN0, fixture(REC, perturbed_cells()))
check(len(d) == 1 and d[0].startswith(TRACE_LINE), "one perturbed field -> exactly one line")
c = copy.deepcopy(BASE["cells"]); del c[KEY]
check(benchmark.diff(GOLDEN0, fixture(REC, c)) == [f"  {KEY}: MISSING"], "dropped cell -> MISSING")
check(benchmark.diff(fixture(REC, c), GOLDEN0) == [f"  {KEY}: NEW cell"], "added cell -> NEW cell")
c = copy.deepcopy(BASE["cells"]); c[KEY]["levels"].pop()
d = benchmark.diff(GOLDEN0, fixture(REC, c))
check(any("level count" in x for x in d), "shorter trace -> level count line")

# -- cap ----------------------------------------------------------------------
case("cap")
c = copy.deepcopy(BASE["cells"])
for v in c.values():
    for lv in v["levels"]: lv["t"] += 1
rc, out, err, _ = run([], GOLDEN0, fixture(REC, c), "cap")
lines = out.splitlines()
shown = [x for x in lines if x.startswith("  ") and " level " in x]
check(rc == 1 and lines[0] == f"BENCHMARK CHANGED: {NLEVELS} trace difference(s)",
      f"{NLEVELS} differences counted")
check(len(shown) == 40 and f"  ... and {NLEVELS - 40} more" in lines, "40 shown, the rest counted")

# -- record -------------------------------------------------------------------
case("record")
rc, out, err, path = run(["--record"], None, fixture(NEW), "record")
check(rc == 0 and read(path) == dump(fixture(NEW)), "writes json.dump(indent=1, sort_keys=True)")
check(f"recorded {NCELLS} traces" in out and f"python {NEW}" in out, "says what it recorded")

# -- flags --------------------------------------------------------------------
case("flags")
rc, out, err, path = run(["--record", "--accept-python"], GOLDEN0, fixture(NEW), "flags")
check(rc == 2 and read(path) == dump(GOLDEN0) and "not allowed with" in err,
      "both flags: argparse exit 2, file untouched")

# -- untouched ----------------------------------------------------------------
case("untouched")
check(sha(REAL_GOLDEN) == SHA_BEFORE, f"bench/golden.json sha256 unchanged ({SHA_BEFORE[:16]})")

TMP.cleanup()
if FAILS:
    print(f"\n{len(FAILS)} of {len(CHECKS)} checks FAILED over {len(CASES)} cases:")
    for m in FAILS: print("  " + m)
    sys.exit(1)
print(f"\n{len(CHECKS)} checks over {len(CASES)} cases pass")
sys.exit(0)
