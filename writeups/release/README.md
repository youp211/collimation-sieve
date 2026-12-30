# collimation-sieve — release package

**Mason Bramer** · assembled 23 December 2026 · repository `collimation-sieve`, tree `737599a`, tag `v0.7.3` (CHANGELOG entry 55)

This folder is the whole package, in four documents and one data set.

| | |
|---|---|
| [`01-harness.md`](01-harness.md) | **The harness.** What the object is, how a trial is defined, how to run and verify it, and what it does not contain. Read this first — every number in the second document is a number about this object. |
| [`02-results.md`](02-results.md) | **The results.** Every measured and derived figure, each footnoted to the cell, CSV or log that produced it, with the caveats attached to the claims they bound. |
| [`03-mathematics.md`](03-mathematics.md) | **The mathematics.** The capacity, depth, loss, memory and cost relations stated and derived, with each one's range, its fitted constants if any, and how it fails outside that range. Read this one for the derivations; the other two for the object and the evidence. |
| `../../data/`, `../../notes/` | The source files the footnotes point at. |
| `../../patches/` | Two unapplied patches: `effective-capacity.patch` (the planning rule of `02-results.md` §4) and `perlevel-progress.patch` (the per-level logging behind the frontier log). Both verified unapplied in the committed tree on 29 December 2026. A third patch, the repo-wide "law" wording change, **has landed** as part of CHANGELOG entry 56; its file stays on pc at `~/claude-science/results/law-wording.patch`. |
| `../superseded/` | The five drafts this package replaces, kept with a note on what moved where and which four figures were corrected. |

---

## What this package is

An honest, reproducible **measurement harness** for a classical budget-capped combination tree over `Z_{2^n}`, a **report** of what it measures, and a **defect log** of fifty-five instrument failures and how each was caught.

Its central results are an exact capacity relation with no fitted parameters, a strict negative bound (nothing solves at or below exact capacity, 7,200 trials), a measured loss relation with two fitted constants that predicts which parameter cells are worth running, and a streaming evaluator that cuts the schedule's peak memory by three orders of magnitude at the widths that matter.

**What came out strongest, stated as measurements rather than as adjectives — these are the four a reader should check first:**

- **The schedule at the CSIDH-512 class-group size ran on a desktop.** n = 257, budget `2^17`, depth 20: all 257 bits cleared, measured peak RSS **129.4 MiB**, 69 minutes on one core of a 64 GB machine. Not a forecast — a run, with its result file. The 3,156× cut is that measured peak against the eager evaluator's **computed** `2^32` elements (580 GiB at 145 B/element): one measured number over one closed-form number, since no eager run of that cell is possible on this hardware.
- **The planning rule has never produced a false positive inside its range.** Across 301 cells and 16,800+ trials under leave-one-budget-out refitting, no cell was called solvable that then failed to solve; it is conservative instead, missing 25 cells that did solve. The first false positives appear only below budget `2^6`, outside the fitted range, and the documents say so.
- **Cold out-of-sample predictions landed.** Ten `(budget, depth)` settings — 70 cells — at budget exponents never swept, predictions written down before the runs and constants not refitted: mean absolute error 0.28 bits on the loss, zero false positives, and no solve in any of 720 trials at or below exact capacity.
- **The planted-key recovery worked first try at both widths tested.** 48-bit and 64-bit keys recovered exactly on the first sieve run and used to decrypt, with the per-run rate of ~0.5 explained and measured rather than averaged away.

Each of those is bounded by something in the next section, and the bounds are the reason the figures can be trusted at all.

## What this package is not

- **It is not a cryptanalytic result, and nothing in it is evidence about CSIDH or any deployed scheme.** The simulator contains no group action, no isogenies and no quantum state, and the group order is hardwired to `M = 2^n` rather than a real class-group order.
- **A completed schedule is not a recovered key.** This is measured, not argued: with the real survivors of the widest level replaced by fabricated ones at the same count, the schedule still completes at 0.99–1.00 and key recovery is **0.00**. Every headline figure in this project — the n=136 confirmation, the n=198 frontier, the n=257 streaming run — is a statement about schedule reach, not about key recovery.
- **The planted-key demonstrations are toy word widths.** Keys were recovered exactly at 48 and 64 bits inside the abstract hidden-shift model from samples this project injected itself. 64 bits is a word width, not a deployed key size, and no modern asymmetric scheme uses one.
- **Widths past n = 257 are potential reach, not a costed figure.** The closed forms extend to them, but their inputs were fitted far below those budgets and depths, nothing near them has been run, and the one place the peak estimate could be checked against a real run it was 1.59× high. No memory figure or wall time is quoted for them anywhere in **these four documents**, deliberately. The promise stops there, and an earlier version of this line claimed the whole package: the evidence notes that ship in `../../notes/` predate the decision and still carry the old figures — 4.6 PiB and ~320 single-core days in `n512-cheapest-setting`, "4.5 PiB and about 19 years" in `solve-frontier-sweep`, the PiB figure again in `subsample-fat-level`. Each of those notes now carries a dated scope header withdrawing the figure, bodies unchanged. Anyone following a source key should read the header before the number.
- **The technique reaches one family of schemes.** Commutative (CRS-type) group actions — CSIDH and signatures on the same action. It does **not** reach ECDSA, ECDH or RSA, and the reason is that those fall to Shor in polynomial time, so a subexponential sieve is the wrong tool rather than a weak one. Calling the work applicable to ECC keys is a category error, and it is the first thing a reviewer would reject.

## The release route, stated plainly

**This is not publishable at a refereed cryptography venue, and the reasons are from this project's own files, not from outside.** Three of them:

1. The simulator has no group action, isogenies or quantum state, so the object measured is a model and not the sieve.
2. The load-bearing closed form for depth is a **rediscovery of Peikert's published formula**, recorded as such in the repository's own notes; Peikert also already published a classical c-sieve simulator.
3. The strongest confirmation is one cell, one policy, one arity, thirty seeds, and the estimator behind it carries a fitted parameter whose gate is in the wrong phase.

**Venue reality.** IACR ePrint is not refereed but is screened for being within the scope of cryptology, which a paper carrying the scope note above may well fail. arXiv cs.CR requires a personal endorser for a first-time independent author. Refereed venues are out until the object measured is the sieve itself — which, per §6 of `01-harness.md`, means replacing the scheduling rule and recalibrating everything downstream.

**The route that is open** is to archive the repository with a citable DOI (Zenodo or equivalent) as a measurement harness plus defect log, described as exactly that. There is no gatekeeper, the provenance apparatus already in the repository is stronger than most published work's, and the description is honest. Dressing the package up as more than it is would not get it past a reviewer; describing it accurately is what makes it reviewable at all.

**Current status: held offline on Mason's decision of 23 December 2026.** No archive, no preprint, no public repository until he says otherwise. This package is prepared so that it is ready to archive when he does, not so that it goes out now.

## How to verify it

From the repository root, on tree `737599a` under CPython 3.12.16 — all five pass there. **They were not re-run at the current head `e1ee60f`** for this package; `01-harness.md` §9 says so too.

```
python3 regress.py                     # 13 property gates, ~10 s
cd bench && python3 benchmark.py       # golden trace, 12 traces x 80 levels
python3 bench/test_benchmark.py
python3 analysis/test_estimators.py
python3 analysis/test_remeasure.py
```

Note that `regress.py` imports five of its thirteen gates' machinery from a superseded simulator module; `01-harness.md` §6 records this, with the 480-trial measurement showing the duplicate is behaviourally equivalent where it is used, and what coverage it costs.

## Reproduce it, and say where it disagrees

**Everything here was measured on one machine, with one implementation, and the n = 257 run is a single seed.** That is the main reason to archive it rather than to assert it, and independent replication is wanted, not merely tolerated. Four claims are worth re-running, and each is stated so that it can come out false:

| claim | how to reproduce | what would break it |
|---|---|---|
| Exact capacity never solves | any cell at `spare = capacity(budget, depth) − n ≤ 0`; the swept cells are in `data/solve-frontier-sweep-cells-2026-12-23.csv` | **one solve** at `spare ≤ 0`. None in 7,200 trials here, and none in a further 720 at four budget exponents never swept |
| The planning rule has no false positives | refit `loss ≈ a·depth/log2(budget) + b` on your own cells and score it, leave-one-budget-out | any cell called solvable at `n ≤ capacity − loss` that then never solves, at budget `2^6` or above |
| The schedule clears 257 bits in a few hundred MiB | the streaming evaluator at budget `2^17`, depth 20, n = 257, one core (`results/out/stream_collimate.py` on pc, committed at `writeups/release/repro/stream_collimate.py`) | a peak far above the measured 1,361,067 live elements / 129.4 MiB RSS. Note the closed form **over**-predicts this peak by 1.59× |
| Schedule completion does not give the key | the recovery harness at budget `2^8`, capacity 48: fabricate the fat level at the same survivor count | any recovery above 0 with the real survivors discarded. Measured 0.00 at fabricate-all and at keep-50/25/10-and-refill |

The frontier run's per-level log records its seed (20261223) and `data/frontier-run-levels-2026-12-23.log` carries the full level-by-level trace, including the two levels that delivered 16 bits of the 17 available — so a disagreement can be located at a level rather than argued about in aggregate. Every figure in `02-results.md` carries a source key, so a reader who finds a number they do not believe can go to the exact file it came from. Disagreements about the numbers are useful; disagreements about what the numbers mean are settled in `02-results.md` §6 and §7, which were written to pre-empt them.

## Status of the repository

**This package is committed, and the committed copies are not these.** Read on the author's machine on 29 December 2026: head `e1ee60f` (CHANGELOG entry 58), tag `v0.7.5`, with the package itself landed one commit earlier as `1c15f0b` — CHANGELOG entries 56–57, tag `v0.7.4`, 23 December. `main` is **two commits ahead of `origin/main`**, so none of it is on GitHub.

Three consequences, before anyone compares a copy against a copy:

- **The four documents committed at `writeups/release/` are this package's first version.** The corrections of 29 December — the five logged at `02-results.md` §9 item 6, the three at item 8, the source-note round at item 9 and the two rounds at items 10 and 11 — are in these project-folder copies only. Nothing in the repository tells a reader which version it is holding, and the word counts differ.
- **The record corrections listed in `01-harness.md` §8 are landed, all eight, as CHANGELOG entry 56,** the repo-wide "law" wording included. That section is now a record of what the repository used to claim, not a list of outstanding work. The two patches in `../../patches/` are genuinely still unapplied: `analysis/predict.py` in the committed tree contains neither the fitted constants nor an effective-capacity term.
- **The reproduction scripts are in the repository**, at `writeups/release/repro/`, along with the 15 data files the footnotes point at — so §5 and §6 of the results are reproducible from the repository even though they are not reproducible from this folder.

Earlier versions of this file said the repository was untouched and the corrections unlanded. That was true when it was written on 23 December and false from the moment the package was committed. It is corrected here rather than quietly dropped.
