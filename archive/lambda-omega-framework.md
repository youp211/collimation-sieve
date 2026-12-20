# The λ–Ω Framework

**Mason Bramer**
December 2026

A method for analysing systems where a bounded reserve is consumed by an
accumulating drain, and success means never crossing zero.


## The shape

Two quantities govern these systems.

**Ω — the reserve.** Bounded, often periodic in the system's parameters, and
usually computable in closed form from the configuration. It does not grow with
the length of the run.

**λ — the drain.** Accumulates per step. An *observable*: the system produces it,
you do not set it. Measurable on every step of every run.

**λ is a rate, not a constant.** It is a function of the configuration, and the
configuration moves it. In the derived case λ varies with run length
(logarithmically), with the reserve's size (decaying about 0.70 per doubling),
and with where quantization first binds. Treating it as one number is the most
common way to misuse this framework: the useful object is λ(config), and
measuring it at one setting and carrying the value to another has its own entry
in the failure modes below.

Success is `λ·steps + overhead ≤ Ω`. Failure is the crossing. The entire
behaviour of such a system is decided by the race between a quantity that grows
with run length and one that does not.

## The condition, at three scales

Everything below is one comparison: **does the gradient stay ahead of the
positive loss.** It appears at three scales and the scales are not alternatives,
they answer different questions.

    differential   gain_per_step - lambda > 0        does it progress at all
    integral       capacity(L) - target > total_loss what depth it needs
    tail           P(l + c <= spare)                 what the success rate is

The differential form is the one that governs. Write net gain as
`g = gain_per_step - lambda`. Then depth goes as `target / g`, so **the pole is
at `lambda -> gain_per_step`**: as the loss rate approaches the gain rate, net
progress per step reaches zero and required depth diverges. Everything a
configuration does is decided by how far it sits from that pole.

In the derived case, `gain_per_step = log2(reserve)` and lambda is measured:

| reserve | gain/step | lambda | net gain | lambda/gain |
| --- | --- | --- | --- | --- |
| 16 | 4 | 0.673 | 3.33 | 0.168 |
| 32 | 5 | 0.536 | 4.46 | 0.107 |
| 64 | 6 | 0.411 | 5.59 | 0.069 |
| 128 | 7 | 0.291 | 6.71 | 0.042 |
| 256 | 8 | 0.274 | 7.73 | 0.034 |
| 1024 | 10 | 0.202 | 9.80 | 0.020 |

(Beyond 1024 lambda is extrapolated, not measured.)

**This is why one knob dominates the others.** Raising the reserve moves both
terms away from the pole at once: the gain rises as `log2(reserve)` while the
loss falls about 0.70 per doubling. Every other knob moves one term or neither.
The same target that needs depth 29 at reserve 64 needs 18 at 1024 -- same
comparison, same loss law, and the only thing that changed is distance from the
pole. A knob that improves numerator and denominator together is not merely a
bigger lever than one that improves either alone; it is a different kind of
knob, and finding whether one exists is worth more than tuning the ones that do
not.

The practical order follows. Check the differential form first, because it is
arithmetic and costs nothing: if `lambda >= gain_per_step` the configuration
never terminates and no amount of sampling is informative. Then the integral
form, which gives the depth and is also arithmetic. Only then the tail, which is
the only one that needs the distribution and the only one that gives a rate.
Skipping to the tail is how eleven hours were spent sampling a configuration
whose integral form was short before any loss existed.

## The four moves

**1. Write the exact identity, not a model.** Find the accounting that relates
the target to its components with zero residual. In the case this was derived
from: `deficit = loss + carry − spare`, maximum residual 0.000 over 250 trials in
each of four cells. This step is load-bearing. Composition is only valid if the
decomposition is exact, and a regression here poisons everything downstream.

**2. Measure λ, not the failures.** When failure is rare, measuring it is
expensive and often returns nothing. λ happens on every step of every run.
Measured directly: a drain profile cost 300 trials and always returned a result,
where hunting the rare event spent 1,450 seconds across two policies to return
nothing. **The advantage scales as 1/P(failure)**, so it grows precisely as the
problem gets harder. This is the move that inverts the cost structure.

**3. Classify the knobs.** Three kinds, each with its own failure mode.

*Control knobs* are the ones you set. They fail by being held fixed and then
generalised past that setting, by being pushed past a known limit, or by being
varied two at a time, which confounds.

*Observable knobs* are the ones the system sets and you measure — λ is one. They
fail by being mistaken for controls, or by being measured against the wrong
reference.

*Apparatus knobs* are thresholds inside the measuring equipment: significance
floors, grid-adequacy criteria, sample counts at which a condition is declared.
**These are the dangerous ones**, because a badly set apparatus knob produces
findings indistinguishable from real ones. In the derived case, roughly twelve of
fifteen recorded defects were knob-handling errors rather than wrong science, and
the worst was a discriminator that scored 5 of 8 while resting on a quantity that
was identically zero across the whole sample.

**4. Choose the parameterisation that bounds the extrapolation.** The same system
can be parameterised along axes with opposite properties. Along one, λ grows
without bound and predictions outside the measured range are unusable. Along
another, λ decays toward a floor, and once it is small its exact value stops
mattering. In the derived case the same prediction spanned a full unit on one
axis and half a unit on the other, from identical data. **When a quantity cannot
be measured where it matters, change the axis rather than buying more
measurement.** Measurement cost often grows exponentially while the lever arm
grows logarithmically; the axis choice is free.

## Recovering what the floor discards

A system that advances in whole units, taking `t = floor(x)` each step and
dropping the remainder, is solvable **only at configurations where the remainder
is identically zero.** Everywhere else the dropped fractions accumulate and the
run lands short of its target.

This is measurable, and was measured. In the derived case the step was
`t = floor(log2(product / budget))`. Sweeping one configuration across reserve
sizes 10 through 40 gave a success rate of 0.000 everywhere except 32 — a power
of two, the only value in range where the discarded fraction vanishes
identically. Every other size bled two to three units across a run.

Banking the remainder and spending it once it accumulates to a whole unit
restores the continuum:

| reserve size | floor, discard | carry the remainder |
| --- | --- | --- |
| 16 | 0.000 | 0.017 |
| 20 | 0.000 | 0.200 |
| 24 | 0.000 | 0.883 |
| 28 | 0.000 | 1.000 |
| 32 | 0.017 | 1.000 |

**The parameter was never discrete. The measurement was.** Before the fix, any
law fitted across that axis described the lattice of configurations where the
floor happened to be exact, not the system — which is how one apparently exact
invariant in the derived case turned out to be an artifact of precisely that
lattice.

The claim generalises wherever a continuous quantity is quantised into discrete
steps and the remainder dropped: rate limits in whole requests, budgets spent in
whole units, schedules advancing in whole periods, any accumulator with integer
output. **If a system only works at the values where the remainder vanishes, the
remainder is the thing to carry, not the thing to drop.**

Two policies follow, and they are not equivalent. **Greedy** spends the banked
remainder as soon as it reaches a whole unit. **Deferred** holds it unless
spending would leave the next step unable to proceed. Which one wins depends on
which side of the dispersion split the configuration sits on, and the gap is not
small: 0.609 against 0.023 at one measured cell.

## Where the shape appears

The structure is not specific to any domain. Wherever a bounded budget is drained
by accumulating consumption and the question is whether it survives:

- **Risk and solvency** — reserve against accumulated claims. This is the
  mathematically developed case; see below.
- **Reliability budgets** — an error budget drained by incidents over a period.
- **Energy and thermal** — a charge or thermal headroom drained by load.
- **Buffers and queues** — capacity drained by arrivals exceeding service.
- **Retry and rate budgets** — a quota drained by failures in a distributed call
  path.
- **Scheduling under a cap** — the case this was derived from: bits to clear
  against slack, drained by per-step shortfall under a survivor cap.

In each the four moves apply unchanged. What differs is only what λ and Ω are
made of.

## What is established mathematics, and what is method

**Established.** The λ–Ω structure itself is a ruin process, and classical risk
theory has studied it for a century. Lundberg's inequality bounds the failure
probability by `e^(−R·Ω)`, with the adjustment coefficient `R` solving a
moment-generating equation in the drain distribution. The light-tailed versus
heavy-tailed separation in that literature is the same regime split this
framework finds via dispersion. **None of the underlying mathematics is claimed
as new**, and anyone applying this framework should reach for that machinery
rather than rederiving it.

**Method.** What the four moves add is not mathematics but practice. Risk theory
tells you how to compute a ruin probability once you have the distributions. It
does not tell you to measure the drain instead of the failures, to audit the
thresholds in your own instruments as carefully as the system's parameters, or to
choose a parameterisation for the behaviour of its extrapolation. Those are
decisions about how to get the distributions in the first place, and they are
where the derived case spent most of its effort and made most of its errors.

## The regime split

λ's distribution decides which regime a configuration is in, and the dispersion
reveals it.

While the mean deficit is below roughly one unit, the deficit is Poisson-like,
Fano factor 0.79 to 1.00, and the success rate is `e^(−μ)` to within 0.03 with no
fitted parameter. Above that it is sharply under-dispersed, Fano near 0.2, and
the rate collapses an order of magnitude below `e^(−μ)`.

The mechanism is visible in the distribution: below the gate most runs lose
nothing and a few lose one unit — a rare-miss process. Above it every run loses,
the variation is small against the mean, and the floor itself has lifted off
zero, so no amount of luck reaches it.

**The consequence is practical.** Below the gate you can predict the success rate
from a mean, which is cheap. Above it only direct counting resolves the tail, and
the dispersion measured from the same samples tells you which situation you are
in. The regime is self-reporting.

**And variance is a resource, not only noise.** Below the gate it is pure
liability. Above it, where the mean cannot reach, it is the only thing that can —
in the derived case, holding the mean fixed and raising dispersion bought nine
percentage points of success rate. Which direction to push depends on which side
of the gate you are on.

## Failure modes of the framework itself

**No exact identity exists.** Then step 1 fails and composition is unjustified.
Do not substitute a regression.

**The terms are correlated.** In the derived case the drain and the carried
remainder sat at −0.38 to −0.88, so the sum was far more concentrated than
independence predicts. An independence convolution overstated the variance and
compressed every prediction toward the middle.

**The terms were measured under different conditions.** A decomposition whose
components come from mismatched configurations is not a decomposition. One
comparison here was confounded because depth moved while the budget was being
varied, which produced a confident law that later collapsed.

**λ measured at one configuration is used at another.** It is a rate function,
and the configuration moves it. In the derived case a predictor built on λ
measured at one reserve size missed by a factor of 3.5 to 7 when applied two
doublings away, because the quantization point and the prefix it implies had
both moved while still carrying their original values.

**The reserve is treated as growing.** Ω is bounded; that is what makes the
framework work. A result that holds while the drain is small will fail once
accumulation exceeds the bound, and extending it there is the most common error —
in the derived case it produced an asymptotic rule that was false at the first
point it was tested.

## Provenance

Derived from a self-directed study of collimation scheduling, December 2026. The
measurements, the thirty-seven recorded defects and the signed, timestamped tags
are in the `collimation-sieve` repository; `RESULTS.md` there states the exact
results and their scope, and `carry-scheduling-ruin-note.md` states the ruin
identification and the checks that would confirm or refute it.
