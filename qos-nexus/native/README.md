# NEXUS-QOS native campaign adapter

Problem ID `dea7b8386f11fca637b6f82559c279273157a7432e8396e21fb9b89d354c68c8`.
This verifier is separate from the candidate compiler and APEDP formal proof.
It accepts only the pinned 100,000-wire CX/CCX Boolean-permutation IR with
empty measurement list, composes 100 disjoint offsets, and checks every
dirty output wire against original published row-block data. This proves
sampled basis behavior, not generic statevector/physical hardware correctness.
An independent exact semantic proof (APEDP or equivalent) is required for
promotion. GHZ, phase, tensor and QEC are separate workload classes; their
counts/error metrics must not be added to arithmetic gate counts.

## Execution

Run from the root of the sibling source trees. Linux, little-endian uint64,
C++17/g++, OpenSSL libcrypto and Python 3.12. Inputs are exact compressed R4
templates and original row-block JSON, verified against hard pins. A new
candidate must supply both independently trusted canonical JSON hashes.
Candidate circuits and compiler proofs belong to GTC, not this adapter.

```bash
python qos-nexus/native/run_native.py --candidate-workers 8 \
  --out qos-nexus/native/scheduler-final-8.json
python qos-nexus/native/run_native.py \
  --candidate qos-nexus/gtc/output/primary-nexus-candidate.json.gz \
              qos-nexus/gtc/output/heldout-nexus-candidate.json.gz \
  --expected cae96af35b13e0ebbe77f1012dbef1d5943437273900c6cb1a654508b90756d2 \
             d0a9c2ee386b52c390befa1a88bafd40a23f80fec36376804ce841b358027643 \
  --seed 20270101170159 --candidate-workers 4 \
  --out qos-nexus/native/nexus-native.json
python qos-nexus/native/run_memory.py --native qos-nexus/native/nexus-native.json \
  --candidate qos-nexus/gtc/output/primary-nexus-candidate.json.gz \
              qos-nexus/gtc/output/heldout-nexus-candidate.json.gz \
  --out qos-nexus/native/memory-native.json
cd qos-nexus/native && python -m pytest -q test_native.py
```

The scheduler partitions disjoint global offsets among threads in contiguous
exclusive ranges. Each worker writes only its own slice of the full resident
state; per-tile gate order is unchanged. Randomized per-round arm execution
order reduces systematic timing bias. The 64 packed bitplanes per wire are
fresh pseudorandom dirty basis assignments, reproducible by seed and global
coordinate. Every arm compares all output words and hashes their little-endian
bytes across all eight rounds. A skip-first-CCX negative control must fail.
The source is snapshotted for C++ compilation and source/file/semantic pins
are checked. Native sample acceptance does not itself constitute an exact
ANF proof.

## Measured final candidate results

| Arm | Gates | CCX | Gate median | Verified job median |
|---|---:|---:|---:|---:|
| R4 serial | 44,379,900 | 1,146,400 | 95.804 ms | 166.869 ms |
| R4 exclusive4 | 44,379,900 | 1,146,400 | 37.193 ms | 109.210 ms |
| NEXUS candidate serial | 43,802,950 | 1,146,400 | 93.414 ms | 170.047 ms |
| NEXUS candidate exclusive4 | 43,802,950 | 1,146,400 | 38.371 ms | 110.846 ms |

All four arms ran 512 full-width dirty basis lanes (5.12 billion comparisons
per arm), zero errors, identical output digest
`364cc79e8033b8a9ef87ba4dc0f8857224704bea95f957d3303830625a982045`.
Negative gate omission changed 330 dirty bits, detected. Exact static gate
reduction 576,950, approximately 1.30%, with unchanged CCX. The candidate's
own exclusive4 acceleration is 2.43x for gate replay, 1.53x for verified
job. Candidate serial gate time is slightly lower, parallel gate time is
slightly higher than incumbent; no universal runtime improvement claimed.

Gate timings exclude preparation, copies, oracle and digest. Verified job
timings include copying original state, gate execution, checking every
word against the shared oracle, and hashing output; initial original
input/oracle construction is common to all arms and separately recorded.
Six timed samples/arm and two warmup rounds; raw vectors included. Median
is upper-middle of sorted six samples. Timings are machine/load-dependent,
not a theoretical quantum speedup.

Same-R4 scheduler control compared 4 and 8 threads: 39.462 vs 41.836 ms
kernel (upper-middle six), 108.450 vs110.488 ms verified job. Eight was not
faster; no claim that more concurrent workers necessarily improves speed.

## Verification memory tradeoff

`memory-native.json` reuses exactly the same candidate and seed, retaining
all ten million actual uint64 wire planes simultaneously (80,000,000
bytes). Instead of a full original and independent expected array, it
regenerates one tile's original input using the seeded coordinate function
and computes the independent row oracle in a second tile array. These
1,600,000 scratch bytes plus the full actual state reduce state-array
allocation from 240,000,000 to 81,600,000 bytes (66.0%). This is exact
allocation of state buffers only, not process RSS or a quantum statevector
memory claim. It compared all5.12B bits again, exact same input and output
digests. Full job median419.452ms includes input generation and independent
oracle regeneration, not directly matched to verified-job timing above;
it is an optional low-memory tradeoff, not a speed promotion.

## Other workload checks

`ghz-campaign.json` independently binds fresh literal 10M connected GHZ
stabilizer Z and X outputs (64 shots each; all bits sampled, 0 violations,
zero Toffoli). It references earlier frozen source, not a new GHZ compiler.
64 shots do not support <0.05% statistical constraint bound; previous
8192-shot exact-support route is separate. No aggregate cross-workload
gate count or error claim.

Nine adapter unit test groups pass, covering gate serialization, explicit
hashes, malformed gates, campaign tampering and original oracle pin
refusal. The full runtime negative omission was separately tested.
