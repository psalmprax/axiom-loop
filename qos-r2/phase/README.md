# State-specific cubic phase chart (independent R2 audit)

**Scope:** fixed ideal preparation of a coherent state from |0>^n with initial H on every wire. Not a unitary identity on arbitrary inputs, not HMR/circuit-noise or universal simulation evidence.

For k tiles at consecutive physical positions (a,b,c,d)=(3i,3i+1,3i+2,3i+3), define the desired real phase
f(x)= Σ_i x_a x_b (x_c+x_d) + Σ_j x_j x_(j+1) (the second sum only in the 10M chain benchmark), all arithmetic in F2.

The previous arbitrary-input phase compiler executes CX(c,d); CCZ(a,b,d); CX(c,d). The new state-specific tape prepares uniform H amplitudes, applies CCZ(a,b,c) for every tile, then CX(d,c) for every tile, then the CZ chain. The CX pairs have disjoint endpoints, so the permutation T is globally invertible and self-inverse, touches only c positions, and leaves each a,b,d unchanged. An output coordinate x comes from y=T x, with y_c=x_c+x_d. The prep amplitude is therefore exactly 2^(-n/2)(−1)^f(x) for **every** x. This is a global algebraic certificate, no extrapolation from samples.

The optional chain complement arm applies an extra final X(c) to each chart target (after all CX, before the CZs), and removes the CZ(a,b) per cubic tile from the chain. Inverse coordinate y_c=x_c+x_d+1 produces the needed x_a x_b term automatically. The total gate count is unchanged; 50,000 CZs are replaced by 50,000 one-qubit Xs. This is a multiwire/gate-mix improvement, not a further total-count improvement.

## Exact lower bound in the restricted affine-diagonal model

The top-degree F2 Boolean polynomial is represented as an alternating 3-form
ω=Σ_i e_a∧e_b∧(e_c+e_d). All 3k generating forms are independent: choose coefficient of e_b and e_c first, then e_a. Its contraction support (smallest vector subspace supporting the form) therefore has dimension 3k. Each affine-conjugated CCZ contributes at most 3 dimensions; affine and quadratic phase gates contribute no cubic term. At least k CCZ are necessary, achieved.

Moreover minimum-k decompositions have unique factor 3-spaces. Since 3k support dimension saturates the sum of the k wedge supports, those supports are independent and form a direct sum. In a direct sum decomposition, contraction by any covector on the support has alternating matrix rank 2 per nonzero block restriction, adding across independent blocks. The rank-2 nonzero locus is the disjoint union of nonzero vectors of the k dual block 3-spaces. Its maximal linear subspaces are uniquely determined intrinsically: adding nonzero vectors from distinct blocks gives rank 4. Dualizing recovers the original wedge supports. Therefore every k-CCZ decomposition uses each L_i = span(e_a,e_b,e_c+e_d) once.

Each L_i has only two linearly independent coordinate wire forms; to span L_i, at least one non-coordinate parity form is needed. The different L_i intersect trivially, so at least k distinct non-coordinate forms must occur across the CCZs. In the backwards traversal of the circuit relative to output labels, the initial rows are coordinate forms, and each elementary CX changes only one row, creating at most one new form. X changes constant offsets only. Therefore **at least k CX** are required if there are exactly k CCZ, within the model permitting initial all-H, subsequent CX/X/permutations and diagonal degree<=3 phases. The chart attains both bounds. This proof excludes arbitrary Hadamards after the initial layer, teleportation, generic Clifford+T or HMR. It does not lower-bound CZ count, native T count, or total cost across higher-CCZ circuits.

## Independent execution

Compile and run:
```
g++ -O3 -std=c++17 chart.cpp -lcrypto -o chart
./chart 100000 33333 0
./chart 10000000 50000 1
./chart 10000000 50000 2
python dense_check.py
```

All expanded chart gate records are hashed (1-byte opcode followed by 3 little-endian uint32; H=1,CZ=2,CCZ=3,CX=4,X=5). Actual 64 bitplanes replay every output coordinate and compare exact signed phase after independent inverse-coordinate generation; these are coordinate-transformed tests, NOT identical dirty input states. See JSON receipts. Independent small dense oracle compared 54 circuits (70,224 complex amplitudes, 1,296 signed Paulis, exactly zero amplitude delta), rejected all126 deliberate gate omissions. Verified the contraction-rank locus for4,676 nonzero covectors through four cubic blocks. Source depends on the independent dense oracle in qos100k/audit/oracle.py.

100K pure phase: previous 199,999→166,666 total, CCZ33,333 unchanged, CX66,666→33,333. 10M chain: previous20,149,999→20,099,999 total, CCZ50,000 unchanged, CX100,000→50,000. Complement chain: identical total, CZ9,999,999→9,949,999, X0→50,000. No HMR reduction was imported where unsupported.

## Logical depth with all-to-all connectivity

The previous sandwich can be regrouped as H(1), chain CZ(2 alternating colors), opening CX(1 disjoint), CCZ(2 alternating colors because d_i=a_(i+1)), closing CX(1 disjoint): depth at most7 (pure 100K without chain:5). Regrouping conjugate sandwiches is valid since the CX pair endpoints are disjoint, and the transformed CCZs commute as diagonal gates; however this grouping requires care because a CX endpoint d of one tile is a control a of next tile. The orientations in the previous tape are c→d, so an opening gate can modify the following CCZ's control a. **Consequently the naïve grouped old sandwich is NOT generally valid.** The previous circuit uses per-tile sandwiches, and its fully grouped depth shall not be claimed without an independent schedule proof. A valid schedule colors entire sandwiches by alternating tile parity (each color disjoint). Since the CX pairs are pairwise disjoint, closing the even color and opening the odd color can share a layer. Thus five sandwich layers: open even; CCZ even; close even + open odd; CCZ odd; close odd. Together with H1 and chain CZ2, valid old depth upper bounds are8 (chain) and6 (pure). Independent small dense checks confirm this schedule and detect the invalid all-open grouping. For new tape, all CCZ(a,b,c) disjoint in one layer, all CX(d,c) disjoint in one layer, followed by chain CZ alternating in two layers. New depths exactly3 (pure100K) and5 (10M chain): the chart c wire itself participates in respectively3 and5 gates. Complement X adds one layer, exact6 by the same c-wire count. No hardware routing or physical decomposition is implied.
