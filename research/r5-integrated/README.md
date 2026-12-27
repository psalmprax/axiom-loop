# AXIOM R5 joint phase/permutation compiler

First-principles construction: every monomial unitary over the eighth roots of
unity has a unique basis action |x⟩ ↦ ω^f(x)|P(x)⟩. This representation works
even when diagonal and reversible updates were interleaved. It does not imply
that generic non-monomial unitaries have such a representation. A contiguous
window with at most eight active wires is evaluated exhaustively to recover f
and P, without giving either specialized proposer the original phase ordering
as an optimization template. SCIENTIA-X synthesizes f using exact Boolean
coordinate discovery; LOOP synthesizes P from its induced table, using the
source's reversible portion as an admitted control. The joint result is lowered
to concrete gate names, with global phase preserved explicitly. Every local
basis action must agree exactly, even after lowering. The source remains an
admitted fallback for unsupported phase hierarchy or unfavorable costs.

The old verified R4 rewrite (lookback 1 and 64) is independently checked and its
output permutation materialized, with full physical wire-label restoration.
The strongest of those candidates and source is the control. New local
admission requires no increases in native gates, logical depth, CCX/CCZ count,
T proxy or entangler proxy. A final whole-circuit guard rejects regressions.
Cost proxies are logical, not physical hardware timing. H gates (and changes
to active window width) delimit local certificates. Cached proofs bind the
normalized local source, then replay on each use.

The independent checker replays the old rewrite and explicitly verifies its
materialized bit permutation, then uses a separate exact one-sparse cyclotomic
oracle on every original and new window (all basis states and inferred global
phase), checks H barriers and the cumulative global phase. This proves coherent
circuit equality by composition for the 64/128-wire examples without claiming
that their arbitrary full state vectors are simulated. Independent exact dense
oracle on the small circuits checks 1,584 raw amplitudes (three initial states),
1,056 old and new exact-GTC probabilities, and 114 phase-sensitive Pauli
observables.

| circuit | strongest R4/source gates → R5 | R4/source logical depth → R5 |
|---|---:|---:|
| mixed 4 | 69 → 25 | 61 →16 |
| mixed 5 | 81 →39 | 68→26 |
| mixed 6 | 78→49 | 58→27 |
| mixed 7 | 91→45 | 49→23 |
| mixed 8 | 84→83 | 47→46 |
| unsupported/optimal controls | 5→5, 4→4 | unchanged |
| connected 64 | 711→687 | 56→45 |
| connected 128 | 1,423→1,375 | 56→45 |

On the 128-wire inter-register circuit (actual coherent entangling links),
CCX/CCZ 128→112, entangler proxy 1775→1455, T proxy 992→944. This is measured
logical compilation, not a simulator execution time or general physical speedup.
The connected circuit was not fully state-simulated. Per-block proof checks
are 4,156 with repetitions, 260 distinct due to cache reuse.

## Run
With reconstructed SCIENTIA-X R5, AXIOM-LOOP R5, APEDP R5, AXIOM-GTC R5 and the
independent oracle on PYTHONPATH:
```bash
python monomial_compiler.py input.json output.json
python benchmark.py
python verify_integrated.py
python -m unittest -v
```
input.json has {"n": 4, "gates": [["H",0],["CX",0,1],["T",1]]}.
Final result includes the exact global exponent of ω, output gate list, old
rewrite certificate, source/selected cost and local receipts. Benchmark
regenerates deterministic source fixtures using the adjacent r5-independent
sealed reversible benchmark. The verifier is separate from all proposer code.
Six focused unit tests pass; independent results and full JSON receipts included.
