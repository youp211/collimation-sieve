# Running on dst

Two runners. Prefer `dst_cells.py`.

## dst_cells.py — classify named cells

    scp src/sieve_modes.py remote/dst_cells.py pc:~/
    nohup python3 dst_cells.py --cells 80:16,80:17,80:18 \
          --budget 64 --seeds 600 > dst_80.log 2>&1 &
    tail -f dst_80.log

Copy **both** files: this one imports `sieve_modes` from its own directory
rather than embedding a copy of the simulator. That is deliberate.
`dst_run.py` carries a duplicate that had to be verified behaviourally
identical to production, and CHANGELOG 19 records a benchmark that went blind
to three real perturbations because `analysis/trace.py` had reimplemented
collimation. Nothing here can drift.

Takes `--budget`, `--arity`, `--mode`, `--carry`, `--base`, `--batch`,
`--procs`, `--out`. Resumable: skips any (n, budget, L) already in the CSV at
or above the requested seed count. Interrupt-safe: workers ignore SIGINT, the
parent records the completed batches and stops (CHANGELOG 22).

### Sizing

Classification needs far fewer seeds than bounding. Where a cell's rate is
either high or near zero, a few hundred seeds separate the classes decisively:
seeing zero solves at a true rate of 0.4 has probability 1e-44 at 200 seeds.

That gap is not universal. At budget 64 every measured rate was above 0.47 or
below 1e-3, but at budget 128 a cell sits at 0.020, which 64 seeds would miss
about a quarter of the time. Use large seed counts when the goal is a tight
rule-of-three bound, or when a cell may land in that middle band.

### --loss: the per-level loss profile

    nohup python3 dst_cells.py --cells 64:15,72:16,80:18 --budget 64 \
          --seeds 300 --loss > dst_loss.log 2>&1 &

Measures loss per level INDEX rather than solve rates, writing
`dst_loss.csv`. This settles whether lambda (mean loss per productive level)
keeps growing with depth or saturates.

It matters because the two give different scaling behaviour. Growing lambda makes
total loss quadratic in depth, which puts a ceiling on n at fixed budget.
Saturating lambda makes it linear, and there is no ceiling.

The profile alternates: a level loses heavily, the next recovers to near
zero, and at n=40 L=10 the lossy-level envelope declines with depth (1.28,
0.75, 0.47, 0.23 bits). If that decline continues at depth, lambda saturates.
Cross-cell lambda comparisons are confounded, since level 3 loses 1.28 bits at
n=40 and 0.29 at n=24 -- different schedules, not different depths -- so the
profile at a single deep cell is the measurement that decides it.

## dst_run.py — sweep levels at one n

    scp remote/dst_run.py pc:~/
    nohup python3 dst_run.py --n 72 --levels 15,16,17 --budget 64 \
          --seeds 20000 > dst_72.log 2>&1 &

Standalone, no repo files needed. Stops early on the first solve, so a
feasible L finishes fast. Seed base 20,000,000.

## Both

A zero is reported as a rule-of-three bound (0 of N bounds the rate under 3/N
at 95%) rather than as an extrapolated tail -- that estimator failed
calibration, over-predicting by more than 53x on a cell whose true rate was
zero (CHANGELOG 20).

Bring back the CSV and the log. The CSV on dst is the authoritative record;
transcribing a row from the console into `results/` loses its real timestamp,
so prefer `scp pc:~/<file>.csv results/`.
