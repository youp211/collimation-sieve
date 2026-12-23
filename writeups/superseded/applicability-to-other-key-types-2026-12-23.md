# Applicability of the collimation sieve to other key types

Prepared for Mason, 23 December 2026. Scope: which deployed and post-quantum
schemes carry the structure the collimation sieve attacks, and what this
project's measurements do and do not say about any of them.

## The short answer

The collimation sieve attacks one specific structure: the abelian hidden-shift
problem on a cyclic group, equivalently the dihedral hidden-subgroup problem
([Kuperberg 2005](https://doi.org/10.1137/S0097539703436345);
[Kuperberg 2013](https://doi.org/10.4230/LIPIcs.TQC.2013.20) (not read in
full)). Of the schemes people actually deploy or standardise, that structure
appears in exactly one family: commutative group actions of the
Couveignes–Rostovtsev–Stolbunov type, of which CSIDH is the practical instance.
It does not appear in ECDSA, ECDH, RSA, AES, the NIST lattice standards,
code-based or hash-based schemes, or in SIDH/SIKE. For the first three the
reason is not that the sieve is too weak but that it is the wrong tool: those
fall to Shor's algorithm in polynomial time, which is strictly better than any
subexponential sieve.

The second thing to carry into any write-up is the boundary this project's own
harness sits behind. Every figure measured here, the n=136 confirmation and the
n=257 streaming run included, is a statement about whether a schedule clears its
bits, not about recovering a key. The value-faithful harness built on
23 December settles that: with the real survivors stored it recovers 0.52 of
planted secrets per run, and with the fat level fabricated at the same survivor
count it recovers 0.00 while still reporting a completed schedule. Schedule
reach and key recovery are different quantities, and only the first has been
measured.

## Where the structure is present

### Commutative isogeny group actions

CSIDH is the one deployed-candidate family the technique genuinely targets. It
is a commutative group action of an ideal class group on supersingular curves
over a prime field, following the Couveignes–Rostovtsev–Stolbunov layout
([Castryck, Lange, Martindale, Panny, Renes 2018](https://doi.org/10.1007/978-3-030-03332-3_15)).
The reduction to hidden shift is the Childs–Jao–Soukharev observation: with a
free and transitive action, set f_b(g) = g ⋆ z_b for the base value and the
public key, so that f_1(x) = f_0(x + s) and the hidden shift s is the secret
([Childs, Jao, Soukharev 2013](https://doi.org/10.1515/jmc-2012-0016)). That
paper's own setting is ordinary curves sharing an endomorphism ring, and it
reaches L_q(1/2, √3/2) using Kuperberg's algorithm as the hidden-shift solver;
CSIDH moved the same action to supersingular curves for efficiency, which is why
the attack carried over unchanged.

The concrete costs on CSIDH-512 are Peikert's, and they are the numbers this
project has been reproducing: the group is Z_N with N ≈ 2^257.1, and the sieve
recovers almost all secret bits with about 2^16 oracle queries given 2^40 bits
of quantumly accessible classical memory, or about 2^19.3 queries given 2^32
bits, at roughly 2^56 to 2^60 T-gates under an optimistic assumption about the
isogeny oracle's cost
([Peikert 2020](https://doi.org/10.1007/978-3-030-45724-2_16)). Whether
CSIDH-512 meets its claimed security level has been contested since:
[Bonnetain and Schrottenloher 2020](https://doi.org/10.1007/978-3-030-45724-2_17)
conclude the proposed parameters fall short of their expected quantum security,
[Bernstein, Lange, Martindale and Panny 2019](https://doi.org/10.1007/978-3-030-17656-3_15)
(not read in full) cost the quantum evaluation of the isogeny oracle that the
sieve must call, and
[Chávez-Saab and co-authors 2021](https://doi.org/10.1007/s13389-021-00271-w)
(not read in full) respond with much larger parameter sets. Signature schemes
built on the same action, such as
[CSI-FiSh](https://doi.org/10.1007/978-3-030-34578-5_9) (not read in full),
inherit the same exposure, and variants that hand the adversary extra shifted
inputs have their own, sometimes cheaper, hidden-shift analysis
([Frixons and co-authors, ePrint 2025/376](https://eprint.iacr.org/2025/376),
abstract only).

### Why the curve drops out

Mason's observation that elimination behaves the same whatever the curve, and
depends on the total bit size, is correct, and it is worth separating from the
conclusion it invites. The sieve's own cost is a function of log N alone: it
works over Z_N and never touches a curve, which is why Peikert states his
CSIDH-512 figures against N ≈ 2^257.1 rather than against anything specific to
that class group
([Peikert 2020](https://doi.org/10.1007/978-3-030-45724-2_16)). The scheme
enters only through the oracle, the superposition evaluation of f_b(g) = g ⋆ z_b,
and that is where the isogeny arithmetic and most of the gate count live
([Bernstein, Lange, Martindale, Panny 2019](https://doi.org/10.1007/978-3-030-17656-3_15)
(not read in full)). So size-only elimination is not a surprising finding to be
defended; it is how the published cost model is already factored, and this
project's harness reproduces it because the harness has no group action,
isogenies or quantum state in it at all.

What that buys is portability of the sieve's cost across abelian group actions
of the same order — a 257-bit class group, a different 257-bit one — not
portability to key types of the same bit length. A 256-bit ECDSA key and a
257-bit class-group action agree on nothing but the size. The reduction, not the
bit count, is what supplies a hidden shift for the sieve to eliminate against,
and where no reduction exists there is no instance to run on, however well the
elimination would have behaved had there been one. The bit size sets the price;
it does not establish that there is something to buy.

### The general condition

The condition for the sieve to apply at all is commutativity of the acting
group, which is what makes the problem an abelian one; the general framework for
reasoning about these schemes, including which hardness assumptions a group
action supports, is set out in
[Alamati, De Feo, Montgomery and Patranabis 2020](https://doi.org/10.1007/978-3-030-64834-3_14)
(not read in full). Peikert says the point plainly for his own work: it applies
to CRS-style commutative group actions generally, and it has no implications for
SIDH or SIKE, which are not built from one.

## Where the structure is absent

### ECDSA and ECDH

This is the one that matters most for how the work is described, because
"applies to ECC keys" is the claim a reader will test first. ECDSA and ECDH rest
on the elliptic-curve discrete logarithm, and that problem is already solved in
polynomial time by Shor's algorithm
([Shor 1997](https://doi.org/10.1137/S0097539795293172) (not read in full)),
with concrete circuits since: [Proos and Zalka
2003](https://doi.org/10.26421/QIC3.4-3) (not read in full) and, with simulated
Toffoli networks for the NIST curves,
[Roetteler, Naehrig, Svore and Lauter 2017](https://doi.org/10.1007/978-3-319-70697-9_9),
who bound an n-bit prime-field ECDLP at 9n + 2⌈log₂ n⌉ + 10 qubits and
448·n³·log₂ n + 4090·n³ Toffoli gates — about 2,330 qubits and 1.3 × 10¹¹
Toffoli gates at n = 256, by arithmetic from their formulas rather than a figure
quoted from the paper.

There is no hidden shift to find in ECDLP. It is a hidden-subgroup problem over
an abelian group that the standard quantum Fourier approach already handles, so
a subexponential sieve is not an improvement on anything; it is a slower route
to a problem that has a polynomial one. Any claim that this project's technique
bears on ECDSA or ECDH keys is therefore not a weak claim but a category error,
and it would be the first thing a cryptographer rejected.

### RSA

Same reasoning. Factoring reduces to order finding and falls to Shor in
polynomial time ([Shor 1997](https://doi.org/10.1137/S0097539795293172) (not
read in full)). No hidden-shift structure is involved, and nothing in a
collimation sieve improves on a polynomial algorithm.

### AES and symmetric ciphers

The generic quantum attack on a block cipher is Grover search, a quadratic
speedup ([Grover 1996](https://doi.org/10.1145/237814.237866) (not read in
full)), and AES is not a hidden-shift target. The qualification worth knowing is
that hidden-shift and period-finding attacks do bite particular symmetric
*constructions* whose structure is a group action in disguise — Even–Mansour,
the FX construction and several MAC and authenticated-encryption modes — when
the adversary is granted superposition access to the keyed primitive
([Kaplan, Leurent, Leverrier and Naya-Plasencia 2016](https://doi.org/10.1007/978-3-662-53008-5_8)
(not read in full);
[Bonnetain and Naya-Plasencia 2018](https://doi.org/10.1007/978-3-030-03326-2_19)
(not read in full)). That is a real line of work and it uses the same
Kuperberg machinery, but it attacks the construction around a cipher under a
strong query model, not the cipher, and it has no bearing on AES-GCM as
deployed.

### Lattice schemes, including ML-KEM and ML-DSA

There is a genuine connection here, and it is the one place where overclaiming
is tempting, so it is worth stating exactly.
[Regev 2004](https://doi.org/10.1137/S0097539703440678) gives a quantum
reduction from unique-SVP to the dihedral coset problem: a DCP solver yields an
algorithm for Θ(n^{1/2+2f})-unique-SVP. The reduction requires a solver running
in time polynomial in log N. Kuperberg's algorithms, the collimation sieve
included, are subexponential, so they do not meet that bar and the reduction
does not fire. The gap is not a constant factor; it is the difference between
polynomial and subexponential.

Even granting the stronger hypothesis, the consequences for the standards are
narrower than people assume. A 2026 preprint works through what an efficient DCP
solver would and would not give, and reports that the compositions yield no
attack certificate for the parameters of
[ML-KEM (FIPS 203)](https://doi.org/10.6028/NIST.FIPS.203) or
[ML-DSA (FIPS 204)](https://doi.org/10.6028/NIST.FIPS.204), that standard-noise
LWE is not certified, and that code-based, hash-based, multivariate and
non-commutative isogeny problems get no applicable route from the dihedral
reductions at all
([Fernandez 2026, arXiv:2610.36731](https://arxiv.org/abs/2610.36731), preprint,
author's account of the paper rather than a refereed result). Treat that as one
author's conditional survey, not as settled, but note which way it points: even
a break of the problem our sieve only partially solves would not hand anyone
Kyber or Dilithium.

### SIDH, SIKE and the newer isogeny schemes

SIDH and SIKE are isogeny-based but are not commutative group actions, so the
sieve never reached them, and they were broken from another direction entirely:
a classical, heuristically polynomial-time key recovery using the exchanged
torsion-point images
([Castryck and Decru 2023](https://doi.org/10.1007/978-3-031-30589-4_15)),
which broke SIKEp434 in about ten minutes on one core. The lesson for framing is
that structural attacks are specific. Being "isogeny-based" is not the property
that mattered, in either direction.

## What this project has measured, and what it has not

The harness measures schedule reach: a trial is recorded as solved when the
schedule clears n bits, M == 1. No secret is planted in those runs and no value
is checked against one, so the n=136 confirmation, the 198-bit figure and the
n=257 streaming result are statements about capacity and scheduling, not about
key recovery.

The separate value-faithful harness, built and run on 23 December 2026 at
budget 2^8, capacity 48, over 200 seeds, is what pins the boundary down. With
the real survivors kept it solves 0.96 and recovers 0.52 of planted secrets, the
0.52 being the power-of-two structure of the labels rather than a failure, since
pooling two runs gives near-certain recovery. Fabricating the whole fat level at
the same survivor count solves 0.99 and recovers 0.00, and keeping 50%, 25% or
10% of survivors real and refilling the count with fakes solves 1.00 and recovers
0.00 in every case. The reason is lineage: a final survivor yields the secret
only if its entire path back to the leaves is real, and each root survivor draws
one element from each of the fat level's 64 nodes.

The same boundary applies to the streaming result. Depth-first regeneration cut
the n=257 peak from the eager evaluator's 580 GiB to a measured 129.4 MiB of
resident memory on pc, clearing all 257 bits in 69 minutes on one core. That
removes the storage barrier for schedule completion only. Regenerating a node
breaks the phase that carries the secret, so streaming recovers nothing, and a
real recovery at that size still needs the real fat level stored. The 129 MiB
figure must never appear in a write-up as a recovery cost.

## How to state the claim

The defensible sentence is narrow: this is a measurement harness for the
scheduling and memory behaviour of a collimation-style combination tree over
Z_N, the structure behind CSIDH-type commutative group actions, and it measures
when such a schedule clears its bits. Everything beyond that needs new evidence.

Three framings would not survive contact with a reviewer. Calling the work
applicable to ECC keys invites the Shor objection above and loses the reader
immediately. Describing the reach as extending to "nonlinear problems" in
general has no content a cryptographer can check: the thing that transfers
between problems is a reduction, and a reduction has to be exhibited — a
mapping from the target problem to abelian hidden shift together with an oracle
that can be evaluated in superposition. Two problems producing curves of the
same shape is not such a mapping, and sqrt(n)-shaped cost curves in particular
are common to any budget-capped level-doubling tree, Wagner's generalised
birthday tree included. Third, any sentence that moves from a completed
schedule to a recovered key crosses the boundary the recovery harness measured,
and that one is now settled by this project's own data rather than by argument.

If the goal is to show wider reach, the work that would do it is a reduction,
stated and checked, from whatever other problem is in view to the abelian
hidden-shift problem — not more cells of the same sweep.
