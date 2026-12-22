#!/usr/bin/env python3
"""Golden-trace benchmark: pins BEHAVIOUR, not statistics.

The gates in regress.py check properties (all but golden-trace, which since
CHANGELOG 52 runs this pin from inside the runner) -- that a bound holds, that
a bias sits in a range. Every one of those property gates passed while two
headline claims were wrong, because a property test cannot see a changed
execution path that still satisfies the property.

This records the exact level-by-level trace of a fixed set of runs. Any change
to collimation, the carry rule or the schedule shows up as a diff on a specific
level of a specific cell, immediately, with no seeds to tune and no p-values.

  python3 bench/benchmark.py                 # check against bench/golden.json
  python3 bench/benchmark.py --record        # re-baseline (review the diff first)
  python3 bench/benchmark.py --accept-python # traces identical here: say so in the file

LIMITATION, and it is real: a golden trace pins behaviour to this Python's
random module. `choices` and `sample` are implementation details, so a Python
upgrade can require re-baselining. The recorded file carries the version it was
made with. Re-baseline deliberately, read the diff, never auto-accept.

The verdict is about the traces, and only the traces. A trace difference exits
1 whatever the interpreter. An interpreter change with every trace identical
exits 0 and says so in the OK line: the limitation above did not bite, and the
file should record which interpreters have been checked. `--accept-python`
does that, after checking the traces: it adds the running interpreter to
golden.json's `python_verified` list and refuses if any trace differs.
`python` stays the version the traces were recorded with. Before CHANGELOG 51
the version line sat in the same list as the trace lines, so on any
interpreter but the recording one the check exited 1 with no trace to show,
and the pin asserted nothing there.
"""
import argparse, json, os, sys, platform
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "analysis"))
from trace import run

GOLDEN = os.path.join(HERE, "golden.json")

# chosen to span the regimes, not to be exhaustive
CELLS = [
    ("n20_b16_L8_deferred",  dict(n=20, budget=16, levels=8, carry_mode="deferred", arity=2)),
    ("n20_b18_L8_greedy",    dict(n=20, budget=18, levels=8, carry_mode="greedy",   arity=2)),
    ("n20_b14_L8_deferred",  dict(n=20, budget=14, levels=8, carry_mode="deferred", arity=2)),
    ("n24_b22_L9_deferred",  dict(n=24, budget=22, levels=9, carry_mode="deferred", arity=2)),
    ("n20_b18_L4_r3",        dict(n=20, budget=18, levels=4, carry_mode="deferred", arity=3)),
    ("n20_b18_L3_r4",        dict(n=20, budget=18, levels=3, carry_mode="deferred", arity=4)),
]
SEED = 0

def collect():
    out = {"python": platform.python_version(), "seed": SEED, "cells": {}}
    for name, kw in CELLS:
        for mode in ("mask", "interval"):
            log, solved, st = run(mode, kw["carry_mode"], kw["n"], kw["budget"],
                                  kw["levels"], SEED, kw["arity"])
            out["cells"][f"{name}/{mode}"] = {
                "solved": solved, "sum_t": st,
                "levels": [{"lvl": d["lvl"], "t": d["t"],
                            "carry": round(d["carry"], 6),
                            "minlen": d["minlen"],
                            "buckets": round(d["buckets"], 4),
                            "chosen": round(d["chosen"], 4),
                            "M_bits": d["M_bits"], "sum_t": d["sum_t"]}
                           for d in log]}
    return out

def diff(old, new):
    """Trace differences only, one line each. The interpreter is not a trace."""
    out = []
    for k in sorted(set(old["cells"]) | set(new["cells"])):
        a, b = old["cells"].get(k), new["cells"].get(k)
        if a is None: out.append(f"  {k}: NEW cell"); continue
        if b is None: out.append(f"  {k}: MISSING"); continue
        if a["solved"] != b["solved"] or a["sum_t"] != b["sum_t"]:
            out.append(f"  {k}: solved {a['solved']}->{b['solved']}  "
                       f"sum_t {a['sum_t']}->{b['sum_t']}")
        for la, lb in zip(a["levels"], b["levels"]):
            for f in ("t", "carry", "minlen", "buckets", "chosen", "M_bits"):
                if la[f] != lb[f]:
                    out.append(f"  {k} level {la['lvl']}: {f} "
                               f"{la[f]} -> {lb[f]}")
        if len(a["levels"]) != len(b["levels"]):
            out.append(f"  {k}: level count {len(a['levels'])} -> {len(b['levels'])}")
    return out

def python_known(old, version=None):
    """True iff `version` (default: the running interpreter) is the version the
    golden file was recorded with, or one --accept-python has since verified."""
    v = version or platform.python_version()
    return v == old.get("python") or v in (old.get("python_verified") or [])

def write_golden(obj):
    with open(GOLDEN, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)

def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--record", action="store_true",
                   help="re-baseline: write every trace and this interpreter's version")
    g.add_argument("--accept-python", action="store_true",
                   help="traces identical on this interpreter: add it to python_verified")
    a = ap.parse_args()
    new = collect()
    here = new["python"]
    if a.record:
        write_golden(new)
        print(f"recorded {len(new['cells'])} traces to {GOLDEN}  (python {here})")
        return 0
    if not os.path.exists(GOLDEN):
        print("no golden.json; run with --record", file=sys.stderr); return 2
    old = json.load(open(GOLDEN))
    there = old.get("python")
    d = diff(old, new)
    n = len(new["cells"])
    tot = sum(len(v["levels"]) for v in new["cells"].values())
    if d:
        print(f"BENCHMARK CHANGED: {len(d)} trace difference(s)\n")
        for line in d[:40]: print(line)
        if len(d) > 40: print(f"  ... and {len(d) - 40} more")
        if here != there:
            print(f"\n  note: the interpreter changed too (python {there} -> {here});"
                  f" the trace lines above are the finding, this line is not")
        if a.accept_python:
            print(f"\nrefusing to record python {here}: {len(d)} trace difference(s)")
        else:
            print("\nIf the change is intended, re-record and commit the golden.json diff\n"
                  "so the behaviour change is reviewable in the history.")
        return 1
    # The OK line for the file as it stands. --accept-python prints it too when
    # it has nothing to write, so its output always says the traces were checked.
    if here == there:
        ok = f"BENCHMARK OK: {n} traces, {tot} levels, byte-identical behaviour"
    elif python_known(old, here):
        ok = (f"BENCHMARK OK: {n} traces, {tot} levels, byte-identical behaviour "
              f"(python {here}, in python_verified; recorded on {there})")
    else:
        ok = (f"BENCHMARK OK: {n} traces, {tot} levels, byte-identical behaviour on "
              f"python {here} (recorded on {there}; not yet in python_verified -- "
              f"run --accept-python to record it)")
    if not a.accept_python:
        print(ok)
        return 0
    verified = old.get("python_verified") or []
    if here == there:
        print(ok)
        print(f"python {here} is the version {GOLDEN} was recorded with; "
              f"nothing written")
        return 0
    if here in verified:
        print(ok)
        print(f"python {here} already in python_verified of {GOLDEN}; "
              f"nothing written")
        return 0
    old["python_verified"] = verified + [here]
    write_golden(old)
    print(f"BENCHMARK OK: {n} traces, {tot} levels, byte-identical behaviour on "
          f"python {here} (recorded on {there})")
    print(f"recorded python {here} in python_verified of {GOLDEN}: "
          f"{old['python_verified']}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
