#!/usr/bin/env python3
"""Golden-trace benchmark: pins BEHAVIOUR, not statistics.

The gates in regress.py check properties -- that a bound holds, that a bias
sits in a range. Every one of them passed while two headline claims were wrong,
because a property test cannot see a changed execution path that still
satisfies the property.

This records the exact level-by-level trace of a fixed set of runs. Any change
to collimation, the carry rule or the schedule shows up as a diff on a specific
level of a specific cell, immediately, with no seeds to tune and no p-values.

  python3 bench/benchmark.py            # check against bench/golden.json
  python3 bench/benchmark.py --record   # re-baseline (review the diff first)

LIMITATION, and it is real: a golden trace pins behaviour to this Python's
random module. `choices` and `sample` are implementation details, so a Python
upgrade can require re-baselining. The recorded file carries the version it was
made with. Re-baseline deliberately, read the diff, never auto-accept.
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
    out = []
    if old.get("python") != new.get("python"):
        out.append(f"  python {old.get('python')} -> {new.get('python')}"
                   f"   (RNG internals may differ; see the module docstring)")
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

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args()
    new = collect()
    if a.record:
        json.dump(new, open(GOLDEN, "w"), indent=1, sort_keys=True)
        print(f"recorded {len(new['cells'])} traces to {GOLDEN}  "
              f"(python {new['python']})")
        return 0
    if not os.path.exists(GOLDEN):
        print("no golden.json; run with --record", file=sys.stderr); return 2
    old = json.load(open(GOLDEN))
    d = diff(old, new)
    if not d:
        tot = sum(len(v["levels"]) for v in new["cells"].values())
        print(f"BENCHMARK OK: {len(new['cells'])} traces, {tot} levels, "
              f"byte-identical behaviour")
        return 0
    print(f"BENCHMARK CHANGED: {len(d)} difference(s)\n")
    for line in d[:40]: print(line)
    if len(d) > 40: print(f"  ... and {len(d)-40} more")
    print("\nIf the change is intended, re-record and commit the golden.json diff\n"
          "so the behaviour change is reviewable in the history.")
    return 1

if __name__ == "__main__":
    sys.exit(main())
