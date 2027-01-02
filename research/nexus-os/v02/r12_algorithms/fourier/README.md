# R12 Fourier gate simulation (QFT, QPE)

This additive Rust module is bounded fixed-buffer complex-f64 statevector execution, not a physical quantum device and not exact symbolic arithmetic. No heap, dependencies, std-only trigonometry, or closed-form distribution shortcuts in implementation. QFT applies one Hadamard per qubit, controlled phases, and bit reversal; inverse reverses the unitary circuit. QPE initializes target eigenstate |1> via X, applies H, controlled phase U^(2^j), and inverse QFT. Readout is deterministic simulated probability, not sampled measurement. Phase factors are computed via range-reduced 18-term sine/cosine recurrences. Independent host tests use standard trig in direct DFT sums. The numerical norm gate rejects nonfinite states or norm drift beyond 1e-10; it is not formal roundoff certification.

## Interface
Both return Result<([i64;16],usize),u32>; the count indicates meaningful fields. Probability and amplitude fields use nearest signed integer scaling 10^9. No unsupported inputs silently mapped. Error 1=arity, 2=range, 3=numerical/norm.

- qft [n,basis,inverse,probe]: n 1..8, inverse exactly 0 or 1, basis/probe < 2^n. Output real, imaginary, probability, norm (all ×10^9), H, controlled phase, SWAP, qubits. QFT convention positive phase, inverse negative. Full transform executed for specified basis state (not arbitrary supplied state).
- qpe [t,numerator,denominator]: t 1..8, denominator 1..65536, numerator < denominator. Output peak bin, peak probability ×10^9, norm ×10^9, nominal nearest bin (half-up with wrap), H, controlled phase, SWAP, X, total qubits. Numerically tied peaks choose lowest index, which can differ from nominal half-up bin. General oracle synthesis and arbitrary eigenstates not supported.

Fixed array 512 amplitudes ×16 bytes =8192 bytes maximum state storage; Rust compiler may additionally use stack temporary copies. Guest integration must provide sufficient stack. Maximum 8 QFT wires, 9 QPE wires. Counts are conceptual H, phase and SWAP gates, not fault-tolerant T-depth/CCX cost or runtime performance guarantees.

## Independent tests
- 124 entire QFT/inverse basis columns at n1..5, all 2728 amplitudes and roundtrip amplitudes.
- Fresh LCG seed 0x5badbeef: 120 width6–8 columns, 17,920 amplitudes; 136 phase-estimation full distribution comparisons across t1..8, 8,670 joint target-1 amplitudes, target-0 amplitudes zero.
- Negative arity, width, wire/probe, denominator and overflow inputs, exact dyadic QPE and explicit tie.
- 3 Rust tests pass; no_std rlib compilation succeeds on existing rustc 1.85.1. Tolerances up to 3e-13 in independent amplitude checks. Not general numerical proof.

Reproduce from directory: rustc --edition=2021 --test tests.rs -O -o fourier-tests && ./fourier-tests; rustc --edition=2021 --crate-type=rlib no_std.rs -O -o libfourier.rlib.
