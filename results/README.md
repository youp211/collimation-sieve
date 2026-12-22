# results/

Run records from `remote/dst_run.py`: what was run, on what seeds, and what
came back. One row per (n, L) attempt. These are tracked deliberately -- they
are the provenance of every claim in FINDINGS that rests on a long run.

Bulk simulation output stays ignored by `*.csv`; this directory is excepted.
The distinction is regenerability: a sweep of a million trials can be
reproduced from its seed base, a record of what was actually executed cannot.

## Known gap: n=72, L=15

That run completed 3,600 seeds with 0 solves and a ceiling frozen at 67 from
seed 200 onward, bounding its rate under 8.3e-4 at 95%. The row was lost: the
SIGINT handler discarded it (CHANGELOG 22, fixed since). The data survives in
the run log only.

It is deliberately NOT hand-written into dst_results.csv. A row in a
machine-generated record should mean the program wrote it; a reconstructed row
that looks like a run record corrupts the provenance of the whole file. To
restore it properly:

    python3 dst_run.py --n 72 --levels 15 --budget 64 --seeds 3600

Same seed base, same numbers expected, about 25 minutes on dst.

## Provenance note, 2026-12-19

The `n=72 L=15` row at 3,600 seeds was transcribed by hand from the dst console
output, not copied from the file the script wrote. The authoritative row lives
in `~/dst_results.csv` on dst; its `utc` field is the real finish time, where
the row here carries an approximation. To replace the transcription with the
original:

    scp pc:~/dst_results.csv results/dst_results.csv

An earlier 800-seed row for the same cell (status `interrupted`, CHANGELOG 22)
and a 600-seed re-run are superseded by this one: same ceiling, 6x tighter
bound. Only the 3,600-seed row is kept.

`remote/dst_run.py` produced every n=72 figure in this file and was living in
`~/math/remote/`, outside the repository, until this date. Results recorded
here before now were not reproducible from the repository alone. The copy in
`remote/` is byte-identical to the one that ran.

## memcal.csv

Not a run record: a calibration table. One row per cell measured by
`analysis/memcal.py` -- predicted peak live elements against the peak RSS one
worker actually reached. It is tracked for the same reason as the run records:
`remote/dst_cells.py` refuses runs on the strength of these numbers, and
`regress.py`'s `memory-model` gate re-checks the model against this file, so a
drift in either shows up as a failing gate rather than as an OOM. See
CHANGELOG 48; regenerate with

    python3 ../analysis/memcal.py --cells 40:17,98:21 --budget 64 --out memcal.csv
