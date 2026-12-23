#!/usr/bin/env python3
"""End-to-end key-recovery DEMO in the Z/2^n hidden-shift model (2026-12-23).

SCOPE (read first): this recovers a PLANTED demo key in the abstract Z/2^n
hidden-shift problem, GIVEN hidden-shift samples (label, label*key mod 2^n). It
is NOT a break of CSIDH or any deployed scheme. Four limits, all load-bearing:
 1. abstract Z/2^n: no group action, no isogenies, no quantum state;
 2. the samples are injected -- in a real attack, producing them IS the quantum
    group-action oracle, not implemented here;
 3. the phase relation is linear (phase=label*key), so recovering key from one
    surviving (X, X*key) pair is a modular inverse -- trivial arithmetic;
 4. the "cipher" c=m+key is a toy chosen so the key decrypts.
Result: 48-bit demo key recovered exactly (1 sieve run), toy ciphertext
decrypted to b'HELLO!'. Uses sieve_survivors()/recover_key(); the recovery
harness is results/out/recovery_harness.py. Built on the repo mask arithmetic.
"""
# (demo body: sieve_survivors, recover_key, and the plant/encrypt/recover/decrypt
#  block, as run on 2026-12-23; see thread for the exact cell.)
