#!/usr/bin/env python3
"""Self-test for the golden-trace harness.

CHANGELOG 49's lesson applied to this file's neighbour: check the gate's own
instrument before concluding anything from it. `benchmark.py` decides whether
a difference is a BEHAVIOUR change or only an interpreter change, and for two
days it could not tell them apart (CHANGELOG 51). These cases pin that
decision, against a golden file built in a temp directory -- the real
bench/golden.json is never written.

  python3 bench/test_benchmark.py

Seven cases:
  1. identical traces, same interpreter        -> OK, exit 0, no note
  2. identical traces, new interpreter         -> OK, exit 0, note names both
  3. a trace difference, same interpreter      -> CHANGED, exit 1
  4. a trace difference AND a new interpreter  -> CHANGED, exit 1, the trace
                                                  line is shown, not masked
  5. --accept-python on case 2                 -> records it, traces untouched
  6. --accept-python on case 4                 -> REFUSED, exit 1
  7. an accepted interpreter                   -> OK, exit 0, note gone
"""
import copy, io, json, os, sys, tempfile, contextlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import benchmark as B

FAILED = []

def check(label, cond, detail=""):
    print(f"{'ok  ' if cond else 'FAIL'}  {label}" + (f"   {detail}" if detail and not cond else ""))
    if not cond: FAILED.append(label)

def run_main(golden_path, argv, python_version):
    """Run benchmark.main() against one golden file, with collect() stubbed to
    the real traces at a stated interpreter version. Returns (exit, stdout+stderr)."""
    real_collect, real_golden = B.collect, B.GOLDEN
    B.GOLDEN = golden_path
    def fake_collect():
        out = copy.deepcopy(TRACES)
        out["python"] = python_version
        out["python_verified"] = [python_version]
        return out
    B.collect = fake_collect
    buf = io.StringIO()
    old_argv = sys.argv
    sys.argv = ["benchmark.py"] + argv
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            rc = B.main()
    finally:
        B.collect, B.GOLDEN, sys.argv = real_collect, real_golden, old_argv
    return rc, buf.getvalue()

def golden(tmp, name, traces, python, verified=None):
    d = copy.deepcopy(traces)
    d["python"] = python
    if verified is not None: d["python_verified"] = verified
    else: d.pop("python_verified", None)
    p = os.path.join(tmp, name)
    json.dump(d, open(p, "w"), indent=1, sort_keys=True)
    return p

print("collecting the real traces once ...")
TRACES = B.collect()
NLEV = sum(len(v["levels"]) for v in TRACES["cells"].values())
print(f"  {len(TRACES['cells'])} traces, {NLEV} levels\n")

with tempfile.TemporaryDirectory() as tmp:
    # A golden with one level perturbed: a real behaviour difference.
    moved = copy.deepcopy(TRACES)
    k = sorted(moved["cells"])[0]
    moved["cells"][k]["levels"][2]["t"] += 1

    # 1. identical, same interpreter
    g = golden(tmp, "same.json", TRACES, "3.12.16", verified=["3.12.16"])
    rc, out = run_main(g, [], "3.12.16")
    check("identical traces, same interpreter: exit 0", rc == 0, f"rc={rc}")
    check("  reports OK with the level count", "BENCHMARK OK" in out and str(NLEV) in out)
    check("  no interpreter note", "NOTE" not in out)

    # 2. identical, new interpreter  (the live 2026-12-22 situation)
    g = golden(tmp, "newpy.json", TRACES, "3.10.12")
    rc, out = run_main(g, [], "3.12.16")
    check("identical traces, new interpreter: exit 0", rc == 0, f"rc={rc}")
    check("  still reports OK", "BENCHMARK OK" in out)
    check("  note names both interpreters", "3.10.12" in out and "3.12.16" in out and "NOTE" in out)
    check("  note points at --accept-python", "--accept-python" in out)

    # 3. a trace difference, same interpreter
    g = golden(tmp, "moved.json", moved, "3.12.16", verified=["3.12.16"])
    rc, out = run_main(g, [], "3.12.16")
    check("trace difference, same interpreter: exit 1", rc == 1, f"rc={rc}")
    check("  names the cell and the level", k in out and "level" in out)

    # 4. a trace difference AND a new interpreter: the trace line must survive
    g = golden(tmp, "movedpy.json", moved, "3.10.12")
    rc, out = run_main(g, [], "3.12.16")
    check("trace difference + new interpreter: exit 1", rc == 1, f"rc={rc}")
    check("  the trace difference is still shown", k in out and "level" in out)
    check("  CHANGED, not OK", "BENCHMARK CHANGED" in out and "BENCHMARK OK" not in out)
    check("  the interpreter is mentioned as context only",
          "does not excuse" in out)

    # 5. --accept-python where only the interpreter moved
    g = golden(tmp, "accept.json", TRACES, "3.10.12")
    before = open(g).read()
    rc, out = run_main(g, ["--accept-python"], "3.12.16")
    after = json.load(open(g))
    check("--accept-python on an identical-trace mismatch: exit 0", rc == 0, f"rc={rc}")
    check("  records the new interpreter",
          after.get("python_verified") == ["3.10.12", "3.12.16"],
          str(after.get("python_verified")))
    check("  leaves `python` as first recorded", after["python"] == "3.10.12")
    check("  leaves every trace untouched",
          after["cells"] == json.loads(before)["cells"])

    # 6. --accept-python where the traces really differ
    g = golden(tmp, "refuse.json", moved, "3.10.12")
    before = open(g).read()
    rc, out = run_main(g, ["--accept-python"], "3.12.16")
    check("--accept-python with a trace difference: exit 1", rc == 1, f"rc={rc}")
    check("  refuses", "REFUSED" in out)
    check("  writes nothing", open(g).read() == before)

    # 7. the accepted interpreter is quiet from then on
    rc, out = run_main(os.path.join(tmp, "accept.json"), [], "3.12.16")
    check("an accepted interpreter: exit 0, note gone", rc == 0 and "NOTE" not in out,
          f"rc={rc}")

print()
if FAILED:
    print(f"{len(FAILED)} FAILED: " + ", ".join(FAILED)); sys.exit(1)
print("ALL PASS")
