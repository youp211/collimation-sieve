# Reproduction scripts for sections 5 and 6 - STAGED, NOT YET DECIDED

`02-results.md` section 10 says, of these files:

> Anyone archiving this package should decide whether those three files go in
> with it; without them, the streaming and recovery results are reported but
> not reproducible.

That decision is Mason's, so the files are staged here rather than committed on
anyone else's judgment. Nothing in the repository or in the verification gates
reads anything in this directory; deleting the directory changes no test result.

## What is here

| file | source key in `02-results.md` | what it is |
|---|---|---|
| `stream_collimate.py` | P3 | the depth-first (streaming) evaluator behind section 5 |
| `stream_resumable.py` | P3 | the journalling / resumable variant, and the multistream runs |
| `recovery_harness.py` | P3 | the value-faithful harness behind section 6: plants a secret, carries it as a phase, verifies the recovered root |
| `decrypt_demo_README.py` | P3 | the 48-bit and 64-bit planted-key demonstrations |
| `n257_stream_result.json` | P1 | the n=257 streaming run's recorded result |
| `demo64_result.json` | P2 | the 64-bit planted-key demo's recorded result |

These were written in the work folder, outside the repository, so they have
never been under the repository's gates and carry none of its guarantees. They
are research scripts, not part of the harness.

## The case for keeping them

Section 4 of `02-results.md` reproduces from the repository alone. Sections 5
and 6 do not. Without these six files the two strongest measurements in the
package - the n=257 schedule cleared in 129.4 MiB, and recovery measured at
0.00 without the real fat-level survivors - are reported but cannot be checked
by anyone else. For a package whose stated purpose is to be peer reviewable,
that is the gap a reviewer would find first.

## The case against

They are unreviewed, single-session code that no gate covers, committed into a
tree whose discipline is that everything in it is tested. Shipping them invites
the reader to treat them as part of the harness, which they are not. The
alternative is to leave them out and have section 10 say plainly that the
streaming and recovery results are not independently reproducible - which is
what it already says.

## If they stay

Nothing further is needed; they sit here and the section 10 caveat should be
softened to say the scripts are included but ungated.

## If they go

`rm -r writeups/release/repro/`, and leave section 10 exactly as it is.

Also on pc and NOT staged, in case the decision is to archive more widely:
`results/sweep_lever.py`, `sweep_slope.py`, `sweep_highbudget.py`,
`sweep_spare.py`, `levertest.py`, `probe_lever.py`, `replicate_lever.py`,
`tail_lever.py` - the sweep drivers behind the frontier CSVs in `data/`.
