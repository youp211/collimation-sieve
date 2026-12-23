import math
# blind, unsaturated budget-axis crossings from v3 (n: [(levels, budget50)])
data = {24: [(8,26.45),(9,17.08),(10,13.94)],
        28: [(8,51.48),(9,27.12),(10,19.27)],
        32: [(9,47.63),(10,27.64)]}

print("per-level c and local slope (c = L + log2(b) - n/4)\n")
for n, pts in data.items():
    cs = [(L, L + math.log2(b) - n/4) for L, b in pts]
    print(f"  n={n}: " + "  ".join(f"L{L} c={c:.3f}" for L, c in cs))
    sl = [(cs[i+1][1]-cs[i][1]) for i in range(len(cs)-1)]
    print(f"         slopes per level: {[round(s,3) for s in sl]}")

print("\nmodel comparison -- spread of the claimed invariant across levels (lower = better)\n")
print(f"  {'n':>4}{'T*M':>10}{'T*M^2':>10}{'best alpha':>12}{'spread@alpha':>14}{'capacity':>11}")
for n, pts in data.items():
    v1 = [L + math.log2(b) for L, b in pts]
    v2 = [L + 2*math.log2(b) for L, b in pts]
    # best alpha: minimise spread of L + alpha*log2(b)
    best = min(((max(L + a*math.log2(b) for L, b in pts)
                 - min(L + a*math.log2(b) for L, b in pts)), a)
               for a in [i/200 for i in range(0, 1200)])
    # capacity closed form: (L - log2(log2 b)) * log2(b);
    # should equal ~n if structural
    cap = [(L - math.log2(math.log2(b))) * math.log2(b) for L, b in pts]
    print(f"  {n:>4}{max(v1)-min(v1):>10.3f}{max(v2)-min(v2):>10.3f}"
          f"{best[1]:>12.2f}{best[0]:>14.3f}{max(cap)-min(cap):>11.3f}")

print("\ncapacity closed-form values vs n (want: each row near its own n)\n")
for n, pts in data.items():
    cap = [(L - math.log2(math.log2(b))) * math.log2(b) for L, b in pts]
    print(f"  n={n}: " + "  ".join(f"{c:.1f}" for c in cap) + f"   (n = {n})")

print("\nis log2(budget50) approaching a floor? successive differences\n")
for n, pts in data.items():
    lg = [math.log2(b) for _, b in pts]
    d = [lg[i+1]-lg[i] for i in range(len(lg)-1)]
    r = [d[i+1]/d[i] for i in range(len(d)-1)] if len(d) > 1 else []
    print(f"  n={n}: log2(b50) {[round(x,3) for x in lg]}  diffs {[round(x,3) for x in d]}"
          + (f"  ratio {[round(x,3) for x in r]}" if r else ""))
