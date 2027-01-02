# R12 bounded MaxCut QAOA

`pub fn qaoa(args:&[u32])->Result<([i64;16],usize),u32>`

Args exactly `[n_vertices, edge_mask]`, n=2..6, nonempty simple undirected
graph with lexicographic edges (0,1),(0,2),…,(n-2,n-1), bit0 first.
Reject zero mask and any bit outside the graph. Result length12, remaining
elements zero. Fields:

0. n
1. edge count
2. selected gamma index (0..15), gamma=index*pi/8
3. selected beta index (0..7), beta=index*pi/8
4. expected cut x1e9
5. exact brute-force maximum cut (unscaled)
6. probability of sampling any optimum cut x1e9
7. expected-cut/max-cut ratio x1e9
8. uniform-superposition expected cut x1e9
9. most probable basis bitstring as unsigned integer, smallest tied index
10. most probable basis probability x1e9
11. total probability mass x1e9

Counts/indices unscaled, real values rounded nearest to signed i64.
Error1 invalid arguments; error2 normalization/objective invariant.
Diagnostic `qaoa_grid_point(args,gamma_index,beta_index)` returns
full ordered probability distribution and active length.

## Mathematical execution
p=1. Start normalized |+>^n. Compute cost C(z) as number of edges cut
by basis assignment z. Apply phase separator exp(-i gamma C(z)).
Apply exp(-i beta X) on each individual wire with paired complex
amplitude updates. Compute |amplitude|² and expectation. Search complete
128-point grid, maximizing expectation; first lexicographic point within
absolute 1e-12 objective tolerance wins ties. Brute-force maxcut is reported
for evaluation only and does not influence optimizer search. Native
fixed-size state length<=64, no heap/dependencies. f64 finite-grid
numerical computation, not exact symbolic arithmetic or a quantum device.

## Independent validation
Python oracle directly constructs full Kronecker-product mixer matrix:
matrix element `cos(beta)^(n-h)*(-i*sin(beta))^h` where h is Hamming
distance of basis labels. It independently computes diagonal phases and
dense matrix-vector product, enumerates exact cuts and all 128 objective
values. Source is distinct from native per-wire pair updates.
47 bounded graphs across n2..6 (including fresh randomized masks);
6,016 complete grid objective evaluations in oracle, 47/47 selected optima
matched. 891 native probability grid points, 22,048 individual probability
entries, max abs error9.99e-16; rounded output fields matched exactly.
10 negative controls rejected. All47 expectation above uniform, tested
approximation ratio ~0.711..1.0; no general advantage guarantee.

Example triangle [3,7]:
[3,3,1,1,1920495129,2,960247564,960247564,1500000000,1,160041261,1000000000]

Rebuild host with stable Rust:
```sh
rustc --edition=2021 -O -D warnings host.rs -o qaoa-host
rustc --edition=2021 --target x86_64-unknown-none --crate-type rlib -C opt-level=s -D warnings no_std.rs -o qaoa-guest.rlib
python independent_reference.py --host qaoa-host --out qaoa-receipt.json
```

Limitations: only p=1, n<=6, unweighted simple graphs, coarse fixed grid,
simulated amplitudes, exact brute-force reference limited to 64 assignments.
No claim of quantum speed advantage, universal MaxCut approximation, noisy
device tolerance, or physical quantum execution.
