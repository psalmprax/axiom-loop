# Restricted GF8 norm-multiplier frontier

Domain: GF(8), polynomial modulus x³+x+1, full GF(64) input (a,b), norm a²+ab+5b², v=norm⁻¹ (0 maps to0). Both individual half maps use 36 distinct reachable pairs. The ordinary six-product GF8 kernel is correct for all64 bilinear pairs and all128 underlying half checks. No ≤5 sequential XOR-AND network exists for either half even allowing each gate to multiply arbitrary affine forms of original input and previous AND outputs. This is a classical Boolean-network count, not a reversible-wire or phase proof.

## Exact finite lower bound

Truth vectors represented as integers. L is the affine input span (dim7) and T adds3 output directions. All651 possible nonaffine first products have distinct nonzero projections modulo L+T. Exhaustive second-product scan shows no first product permits any new independent direction inside L+T+g1. A ≤5 circuit therefore has first two independent directions outside L+T. All gates in any such circuit must lie in the same dimension12 support H=L+T+g1+g2. Replacing g2 by another reachable product from the same coset preserves H and cannot hide a valid circuit: the closure of a subspace under all products that lie in H is monotone, independently of which product is chosen first. Greedy independent additions exhaust this closure while adding at most5 directions to L. Within H, success means T is spanned.

The 21 exact affine domain automorphisms preserve L and T and partition the first atoms into35 orbits, independently verified. Side1 is obtained by mapping the inverse-norm coordinate v to2v on side0. Exhaustive closure from all distinct second supports per first orbit found no success. The pair-product kernel enumeration uses alternating polar forms: for independent affine truth basis (excluding constant), every product modulo that span corresponds to a decomposable bivector a∧b. Enumerate the kernel modulo H, exactly test decomposability, reconstruct a,b and validate the truth product. No wide-case fallback occurred.

## Joint separable lower bound

For each v≠0 the nine valid x=(a,b) points affinely span F₂⁶. Thus any separable-affine-product network with linear outputs that agrees on domain extends to equality on all x for each nonzero v. Its coefficient matrix is affine in v so equality on all seven nonzero v implies equality everywhere. Absorb affine contributions into free linear corrections: the homogeneous joint multiplication tensor must itself decompose into the same number of rank-one products.

For every v≠0 the target map M(v) is invertible of rank6. Each nonzero scalar mask is active at four of seven v, so ≤10 terms cannot cover all ranks (40<42). For 11 terms, enumerate 12,376 multiplicity vectors over seven masks. Only seven vectors meet all active rank counts: each has one exceptional v0 with8 active and six others with6. Each mask not active at v0 occurs once, and is active at four values v where exactly6 terms contribute. Writing M(v)=U V with six rank-one summands, both factors invertible, each summand u wᵀ obeys wᵀ M(v)⁻¹u=1. For each of the21 required masks across the seven surviving cases, exhaustive63² nonzero factor pair checks find no pair satisfying all four equalities. Hence ≤11 impossible under separable affine factors, but nonseparable or sequential circuits are not excluded by this joint proof.

## Replay

```
python screen.py
python first_progress.py > first_progress.log
python prep.py > prep.log
c++ -O3 -std=c++17 seq_search.cpp -o seq
./seq seq-input.txt seq-result.json 2> seq.log
python verify.py
python bilinear11.py
```

Separate SMT searches for each five-gate sequential network timed out (180s each), not independent UNSAT proofs. Solver and executable are not needed for replay of the finite search.

Exploratory nonseparable joint search: `python joint.py` constructs all43,435 restricted quadratic atoms modulo affine span; all have distinct nonzero projections modulo target, quadratic atom rank33. `c++ -O3 -std=c++17 walk.cpp -o walk && ./walk 2000 42` explores rank12 support neighbors through one external direction and checks codimension2 support candidates. In this fixed-seed run:162 explored supports,162 moves,50,028 extra rank tests, no ≤11. This is not exhaustive and does not resolve general mixed or sequential joint networks.

Follow-up `c++ -O3 -std=c++17 walk2.cpp -o walk2 && ./walk2 1000 43` uses canonical external-support keys and productive revisits; the final counts are in `walk2.log`. It remains an exploratory support walk, not a proof over all nonseparable supports.
