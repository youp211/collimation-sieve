#!/usr/bin/env python3
"""Golden-trace benchmark: pins BEHAVIOUR, not statistics.

The gates in regress.py check properties -- that a bound holds, that a bias
sits in a range. Every one of them passed while two headline claims were wrong,
because a property test cannot see a changed execution path that still
satisfies the property.

This records the exact level-by-level trace of a fixed set of runs. Any change
to collimation, the carry rule or the schedule shows up as a diff on a specific
level of a specific cell, immediately, with no seeds to tune and no p-values.

  python3 bench/benchmark.py                   # check against bench/golden.json
  python3 bench/benchmark.py --record          # re-baseline (read the diff first)
  python3 bench/benchmark.py --accept-python   # record this interpreter only

LIMITATION, and it is real: a golden trace pins behaviour to this Python's
random module. `choices` and `sample` are implementation details, so a Python
upgrade can require re-baselining. Re-baseline deliberately, read the diff,
never auto-accept.

An interpreter change is NOT a behaviour change, and conflating the two cost
this gate two days (CHANGELOG 51). A version mismatch alone, with all 80 levels
identical, is reported and exits 0; any trace difference exits 1, whether or not
the interpreter also moved. `python` is the version the traces were first
recorded with and is never overwritten; `python_verified` lists every
interpreter the traces have been confirmed identical under, appended by
--accept-python. The note recurs on every run until that is done, which is the
deliberate step the docstring above asks for.
"""
import argparse, json, os, sys, platform
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "analysis"))
from trace import run

GOLDEN = os.path.join(HERE, "golden.json")

# Chosen to span the regimes, not to be exhaustive: a solving cell and a dead
# one at the same n, both carry rules, a deeper cell, and arity 3 and 4 so a
# change to the arity path cannot hide behind the arity-2 cells.
CELLS = [
    ("n20_b16_L8_deferred",  dict(n=20, budget=16, levels=8, carry_mode="deferred", arity=2)),
    ("n20_b18_L8_greedy",    dict(n=20, budget=18, levels=8, carry_mode="greedy",   arity=2)),
    ("n20_b14_L8_deferred",  dict(n=20, budget=14, levels=8, carry_mode="deferred", arity=2)),
    ("n24_b22_L9_deferred",  dict(n=24, budget=22, levels=9, carry_mode="deferred", arity=2)),
    ("n20_b18_L4_r3",        dict(n=20, budget=18, levels=4, carry_mode="deferred", arity=3)),
    ("n20_b18_L3_r4",        dict(n=20, budget=18, levels=3, carry_mode="deferred", arity=4)),
]
SEED = 0   # one fixed seed: this pins a trace, it does not sample a rate.

def collect():
    """Walk every cell under both collimation rules and record its trace.

    The recorded fields are the ones that move when the behaviour moves: `t`
    and `carry` for the bit ledger, `minlen` for what the level actually
    realised, `buckets` and `chosen` for the collimation step, `M_bits` for
    the remaining modulus. Floats are rounded on the way in, because a trace
    has to compare equal across machines and the last bits of a repr do not.
    """
    out = {"python": platform.python_version(), "seed": SEED,
           "python_verified": [platform.python_version()], "cells": {}}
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

def python_known(old, new):
    """Has this interpreter been confirmed against these traces before?"""
    seen = old.get("python_verified") or [old.get("python")]
    return new.get("python") in seen

def diff(old, new):
    """Trace differences only. The interpreter version is metadata and is
    reported by python_known, because a version bump with identical traces is
    not a behaviour change and must not fail the gate (CHANGELOG 51)."""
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

def main():
    """Compare against the recorded traces, or re-baseline on request.

    Three outcomes, kept apart on purpose. Identical traces exit 0, and if the
    interpreter has moved the run says so and keeps saying so until someone
    records that interpreter deliberately. Any trace difference exits 1,
    whether or not the interpreter moved. --accept-python refuses to run at
    all while a trace difference stands, so the interpreter can never be used
    to wave one through.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", action="store_true",
                    help="re-baseline the traces themselves")
    ap.add_argument("--accept-python", action="store_true",
                    help="record this interpreter as verified; traces untouched")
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
    tot = sum(len(v["levels"]) for v in new["cells"].values())
    here, known = new["python"], python_known(old, new)

    if a.accept_python:
        if d:
            print("REFUSED: traces differ, so this interpreter is not verified.\n",
                  file=sys.stderr)
            for line in d[:40]: print(line, file=sys.stderr)
            return 1
        if known:
            print(f"python {here} already recorded as verified"); return 0
        seen = old.get("python_verified") or [old.get("python")]
        old["python_verified"] = seen + [here]
        json.dump(old, open(GOLDEN, "w"), indent=1, sort_keys=True)
        print(f"python {here} recorded as verified against the existing traces\n"
              f"  ({len(new['cells'])} traces, {tot} levels identical; "
              f"traces and `python` unchanged)")
        return 0

    if not d:
        print(f"BENCHMARK OK: {len(new['cells'])} traces, {tot} levels, "
              f"byte-identical behaviour")
        if not known:
            print(f"\n  NOTE: these traces were recorded under python "
                  f"{old.get('python')} and are running under {here}.\n"
                  f"  All {tot} levels are identical, so the interpreter change "
                  f"did not move behaviour.\n"
                  f"  Record it deliberately with:  "
                  f"python3 bench/benchmark.py --accept-python")
        return 0
    print(f"BENCHMARK CHANGED: {len(d)} difference(s)\n")
    for line in d[:40]: print(line)
    if len(d) > 40: print(f"  ... and {len(d)-40} more")
    if not known:
        print(f"\n  (also: python {old.get('python')} -> {here}. An interpreter\n"
              f"  change can move `choices`/`sample`; it does not excuse a trace\n"
              f"  difference without checking which one this is.)")
    print("\nIf the change is intended, re-record and commit the golden.json diff\n"
          "so the behaviour change is reviewable in the history.")
    return 1

if __name__ == "__main__":
    sys.exit(main())
