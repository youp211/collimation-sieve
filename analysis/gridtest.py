"""Grid-sensitivity test: identical (n, levels, seeds), two budget grids.
Any disagreement beyond the quoted SE is systematic error the SE omits."""
import sys, os, csv, math
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fitlib import pair_crossing, window_crossing

def cells(path):
    c = defaultdict(lambda: [0,0])
    for r in csv.DictReader(open(path)):
        k = (int(r["n"]), int(r["levels"]), int(r["budget"]))
        c[k][0] += int(r["solved"]); c[k][1] += 1
    return c

grids = {g: cells(p) for g, p in (("A", sys.argv[1]), ("B", sys.argv[2]))}
keys = sorted({(n,l) for c in grids.values() for (n,l,_) in c})
print(f"{'n':>4}{'lvl':>5}{'grid':>6}{'pts':>5}  "
      f"{'pair b50':>10}{'se':>7}   {'window b50':>12}{'se':>7}{'used':>6}")
res = defaultdict(dict)
for n, l in keys:
    for g, c in grids.items():
        pts = [(b, s, t) for (nn,ll,b),(s,t) in c.items() if nn==n and ll==l]
        if len(pts) < 2: continue
        pr = pair_crossing(pts, log_x=True)
        wr = window_crossing(pts, log_x=True)
        if not pr or not wr: continue
        res[(n,l)][g] = (pr, wr)
        print(f"{n:>4}{l:>5}{g:>6}{len(pts):>5}  {pr[0]:>10.3f}{pr[1]:>7.3f}   "
              f"{wr[0]:>12.3f}{wr[1]:>7.3f}{wr[2]:>6}")
print()
for (n,l), d in res.items():
    if len(d) < 2: continue
    (pa, wa), (pb, wb) = d["A"], d["B"]
    for name, x, y in (("pair  ", pa, pb), ("window", wa, wb)):
        diff = abs(x[0]-y[0]); se = math.hypot(x[1], y[1])
        print(f"  n={n} L={l} {name}: |A-B| = {diff:.3f}, combined se = {se:.3f}, "
              f"|z| = {diff/se if se else float('inf'):.1f}")
