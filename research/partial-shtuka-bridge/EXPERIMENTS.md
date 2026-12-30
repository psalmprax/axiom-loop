# Finite correspondence and circuit regressions

Run `python benchmark_equations.py` in this directory. The source of the local
factor equations is [Challenge.lean](https://math.mit.edu/~drew/gln/challenge/Challenge.lean)
at constantterm/gln revision 2e2c0bfdd88e, definitions Rep.eulerFactor and
Basics.unramified. The test specializes the characteristic polynomial to the
permutation representation on embeddings of Q(i). It verifies local splitting
at ten odd primes, tensor products and exact rational factors. No analytic
continuation, infinite product convergence or general reciprocity is inferred.

The Walsh transform simultaneously diagonalizes convolution on elementary
abelian 2-groups. Tensor-compatible signs on their simple objects recover
the finite group by evaluation. The torus example convolves multiplicities
on a cocharacter lattice. The remaining tests use truncated integer Witt
coordinates and bounded reconstruction from finite congruences. These are
limited examples, not general motivic, geometric or absolute-shtuka algorithms.

## Reversible arithmetic

`python certified_schedule.py --trials 256 --workers 2` reproduces the gate
counts in verified_schedule.json. Workers cover disjoint seeds. Repeated
schedules are possible. Times are observations and vary with the machine.
For a single worker, the parent time already includes search. For multiple
workers, the reported worker CPU covers their search and certificate checks,
excluding interpreter startup. This is not an equal-total-compute RSI trial.

Each tower uses Lagrange evaluation over an explicitly embedded subfield.
The binary tensor is checked on every basis pair. The schedule verifier
tracks all bilinear coefficients and dirty target coefficients, rejects
unsupported gates and requires exact input restoration. It additionally
rejects an omitted product. The inverse uses an addition chain, computes
into clean scratch, copies the result to the XOR target and uncomputes.
The composed circuit is exercised on zero, boundaries and seeded random
inputs. Its width includes all temporary registers. The 24-bit version
requires 216 wires, so no complete-decoder saving is credited. The
12-bit implementation also costs more CX than the existing specialized
357-CX multirow product. No decoder arithmetic was replaced by these trials.
