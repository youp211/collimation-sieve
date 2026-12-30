> **Scope note added 29 December 2026.** Working evidence note, body unchanged, kept
> as the record behind the release package's footnotes (source key N7).
> **Every n = 512 cost figure below is superseded and must not be quoted from here** —
> the peak of `2^45` elements, 4.6 PiB, the ~320 single-core days, and the PiB-against-width
> table. The release package states widths past n = 257 as *potential reach and not a costed
> figure*, because the closed forms' inputs were fitted far below those budgets and depths,
> nothing near them has been run, and the one place the peak estimate could be checked
> against a real run it was 1.59x high. The rows this note is actually cited for — the
> `log2(min ops) - 2*sqrt(n)` values at n = 36, 64, 100, 144 in `writeups/release/03-mathematics.md`
> §8 — are unaffected.

# Cheapest tunable setting for n = 512 (2026-12-23)

Mason asked for the cheapest (budget, depth) that can literally be tuned to clear n = 512,
so that the equations need not be set up by hand first. Everything below is **arithmetic on
the model**, not a run. The model's three parts were measured today at n = 36, 64, 100, 144
(`notes/budget-lever-measured-2026-12-23.md`); n = 512 is sqrt(n) = 22.6, roughly double the
largest size measured, so treat these as planning numbers and nothing more.

## The four equations, so you can redo it by hand

**1. Capacity** — bits the schedule can clear, loss-free, at budget `b` over `L` levels.
Start with vectors of length `m = 2`; at each level take `prod = m*m`, clear
`t = floor(log2(prod/b))` bits when `prod > b` and 0 otherwise, then
`m <- min(prod >> t, b)`. Capacity is the sum of `t`. (No free parameters.)

**2. Loss** — bits the schedule drops below capacity:

    loss(b, L) = max(1, 3.693 * L / log2(b) - 1.870)

Fitted on budgets 2^6..2^16, floored at 1 bit. Over-predicts by about a sixth of a bit.

**3. The rule for choosing a setting** — run `n` only where

    n <= capacity(b, L) - loss(b, L)

Necessary, not sufficient: a planning number. Take the **shallowest** `L` that satisfies it.

**4. Peak memory** — live elements at the fattest level:

    peak(b, L) = max over j of  2^(L-j) * min(2^(2^j), b)

which is close to `2^(n/log2(b) + log2(b))`, minimised at `log2(b) = sqrt(n)`. Measured today
against 44 settings: median error 0.00%, worst 0.77%. Multiply by **145 bytes/element**
(measured 94-145; use the high end).

Code trap that cost a 2x error once: `min(2**(2**j), b)` tries to build a number with 2^j
bits. Length saturates at the budget once `j >= 6` for any budget up to 2^64, so write
`b if j >= 6 else min(2**(2**j), b)`.

## The answer

**n = 257** — cheapest setting **budget 2^17, depth 20**. Capacity 270, predicted loss 2.47 bits (1.0% of n). Peak **2^32 elements = 1 TiB** at 145 B/element. Extrapolated op cost ~2^34.3 = 2.06e+10 joins.

**n = 512** — cheapest setting **budget 2^22, depth 28**. Capacity 516, predicted loss 2.83 bits (0.6% of n). Peak **2^45 elements = 4,640 TiB** at 145 B/element. Extrapolated op cost ~2^47.5 = 1.93e+14 joins.

**The shape of the answer for 512: it is a storage problem, not a compute problem.** The op
cost, ~1.9e14 joins, is about 320 single-core days at the join rate measured today, so days
to weeks on one ordinary machine with enough memory, or hours spread across a cluster. The
4.6 PiB is the whole difficulty. Tuning the budget does not help: 2^22 is already the
cheapest column, and every other budget is worse, by up to 24 orders of magnitude at the
small end.

## What a memory ceiling buys

| RAM available | largest n it clears | budget | depth |
|---|---|---|---|
| 62 GiB (pc) | **200** | 2^17 | 16 |
| 1 TiB | **267** | 2^17 | 20 |
| 16 TiB | **335** | 2^18 | 23 |
| 1 PiB | **449** | 2^21 | 26 |
| 8 PiB | **513** | 2^22 | 28 |

n roughly tracks `(log2(bytes available) / 2)^2`, because the floor is `2^(2 sqrt n)`
elements. **Each doubling of memory buys only about 15 more bits**, and the increment
shrinks as n grows. That is the whole economics of the thing in one sentence.

## Where this is weakest

- **sqrt(512) = 22.6 against a largest measured 12.** Double the range, on every part of the model.

- The loss relation was fitted on budgets 2^6..2^16 and is being read at 2^22. Today's sweep
  found its first false positives below 2^6; nobody has tested the other end.

- Depth 28 is far past anything ever run here (deepest run: 19).

- The cost curve is jagged — one bit of budget swung the measured cost by 100x, and at
  n = 64 made the difference between unrunnable and 1.6 seconds. A single predicted setting
  can be badly wrong even where the envelope is right.

- The 2.2 in the op extrapolation is read off four points and still drifting down
  (3.17, 2.47, 2.34, 2.26).

- CSIDH-512 names the **prime's** bit length. Its class group is ~2^257, so the instance that
  matters for that target is the n = 257 row at 580 GiB, not this one.
