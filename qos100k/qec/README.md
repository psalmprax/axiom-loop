# Independent quantum-memory/QEC validation

This module distinguishes three distinct claims:

1. **Circuit-level noisy memory, per logical qubit.** Stim 1.16 / PyMatching 2.4 rotated surface memory in separate X and Z bases; equal synthetic 0.1% gate depolarization, round data depolarization, readout flips and reset flips; independent model, d rounds. Eight independently seeded 200,000-shot panels (1.6M total). Familywise 95% upper bounds use one-sided exact Clopper–Pearson with alpha=0.05/8.
2. **Exact 100,000 logical-block ideal recovery model.** Steane [[7,1,3]] CSS decoding of independently depolarized data with perfect syndrome/recovery. Enumerating all 4^7 Pauli patterns and recursively composing nonoverlapping blocks gives exact rational logical Pauli probability. An independent binary stabilizer coset oracle checks all 16,384 patterns. The union bound on any logical failure is valid irrespective of dependence between resulting logical failures, under the stated independent physical data input and block composition. It is not a circuit-level fault-tolerance guarantee.
3. **Actual full-width ideal recovery experiment.** Independent physical Pauli draws on 4.9M physical data positions per 100k-logical level2 block run, hierarchical decoding rather than sampling directly from the final logical distribution. A true quantum state vector is not simulated; these are error channels on encoded memory.

| Memory p=0.1% | Physical qubits/logical | X fails/200k | Z fails/200k | X/Z familywise upper |
|---|---:|---:|---:|---:|
| d3 |17|190|166|0.11362% / 0.10050%|
| d5 |49|22|32|0.01835% / 0.02454%|
| d7 |97|4|3|0.00614% / 0.00534%|

The 0.05% per-memory target is met in both bases at d5 and d7, not d3. At p=0.5%, d7 fails in both bases (1.1845%, 1.041%). Deliberate inverse decoder and uncorrected outcomes are recorded as adverse controls. The sampled per-logical rates do not establish joint failure <0.05% for 100k logical blocks; d7 uses 9.7M physical qubits if tiled independently, plus any interconnect not modeled.

Exact perfect-recovery p=0.1% level2 yields 100k joint union <=0.035217% with 4.9M data qubits (plus unmodeled recovery hardware). Level3 yields <=1.386e-9% with 34.3M data qubits. At p=1%, even level3 fails 0.05%. Actual 12 level2 runs p=0.1% sampled 58.8M physical errors, 58,821 nonzero physical errors and 123 level1 errors, zero level2 errors. Three adverse p=5% runs sampled 14.7M, generated 734,492 nonzero physical errors and 4,265 level2 failures. Zero observed outer failures are not proof of zero failure: the exact arithmetic bound supplies the scoped guarantee.

## Reproduction
```sh
python -m pip install stim==1.16.0 pymatching==2.4.0
python validate_qec.py --out receipt.json --shots 200000
python -m unittest -v test_qec.py
python fullwidth_css.py
```
All random draws are seeded and recorded. Receipt digests include circuit/DEM and exact rational probability hashes, and full-width data/decoded error digests. No quantum advantage, universal circuit-level failure bound, or hardware realization is asserted. Logical gates, coupled logical storage, correlated noise, imperfect extraction for concatenated CSS, long-duration executions and OS-wide correctness require separate validation.
