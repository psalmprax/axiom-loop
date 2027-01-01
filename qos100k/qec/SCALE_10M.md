# Scaling the model to ten million logical qubits

No physically realized or general 10M quantum computer is claimed. This is a conservative error-model certificate and compressed Monte Carlo for independently tiled logical memories. Use the existing exact graph-proof and ideal-recovery CSS archives for assumptions and mathematics.

## Rigorous independent graphlike phenomenological rotated surface model
Noise: p=0.1% independent X and Z data errors each round and p=0.1% readout flips. Gates and reset ideal; uniform MWPM. Separate X/Z memory tests. Joint both-basis upper obtained by multiplying each exact one-logical upper by 10M and summing; no logical block independence assumption added to the union bound.

| Distance/rounds | Physical modeled qubits/logical | Modeled physical footprint 10M logical | Both-basis joint upper (%) | Threshold 0.05% |
|---:|---:|---:|---:|---|
|13|337|3.37 billion|0.088262705|Fail|
|15|449|4.49 billion|0.031821553|Pass|
|17|577|5.77 billion|0.043632730|Pass|

Distance-17 looser absolute numerical bound is due to the conservative finite-state ceiling tail, not evidence that the actual distance-17 decoder is worse. This does not cover interconnect, arbitrary logical operations, gate faults, correlated faults, hardware, or OS-wide failure.

## Separate ideal-recovery model
Exact concatenated Steane CSS probability recursion (independent physical single-shot Pauli depolarization p=0.1%, ideal syndrome and recovery).

| Level | Physical data positions/logical | Data positions for 10M | Exact upper (%) |
|---:|---:|---:|---:|
|2|49|490 million|3.521665712|
|3|343|3.43 billion|0.000000138527205|

The level-3 bound follows from exact rational logical probability 1.3852720418215352e-16 and union bound; no hardware or noisy syndrome recovery claimed.

Compressed Monte Carlo uses the exact level1 decoded Pauli channel probabilities converted to float64 for sampling. For each of 12 runs (10M logical level3 blocks), the total count of nonidentity level1 outputs across 490M independent level1 blocks is binomial sampled, their distinct indices are uniformly sampled, and nonidentity Pauli types are sampled conditionally. This represents the independent sparse decoded-channel draws without drawing all 3.43B raw physical Pauli positions. The actual sparse indices and types are reduced through levels2 and3. Across12 runs 5.88B channel outputs were represented, 95,292 nonidentity events actually sampled, 4 level2 errors, zero level3 errors. High-noise controls use 3×100k logical blocks at p=5% and produce681 level3 failures. Binomial/sparse channel samples do not certify system-wide errors; the exact scope-specific probability computation does.

Reproduce with prior graph QEC dependencies:
```sh
python scale_10m.py
python fullwidth_10m_compressed.py
python -m unittest -v test_scale_10m.py
```
