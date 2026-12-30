# Matched 889Q chart experiments

These are research candidates. Keep the 900Q GEO cost reference. No competition
submission or change to the verifier is involved.

| Circuit | Errors in batch 34, lane 392 (bits) | Batch 44, lane 1873 (bits) | Independent 426 failures | Frozen 570 failures |
|---|---:|---:|---:|---:|
| Original multirow |412|0|0|45|
| Frobenius power 1 |0|0|0|48|
| Frobenius power 11 |0|0|0|45|
| Support shift 1 |0|0|0|48|

The archived 570 cases include adversarial inputs. Power 11 fixes 12 failures
and introduces 12. Neither chart dominates. Each paired replay also tests every
mask bit, every ancilla and the raw phase even on lanes with a value error.
The explicit official seed 301230114500 is a known development panel. The
second seed 202612301833 was fixed before its run. A second seed is not
independent third-party certification.

On the first seed, both full Frobenius circuits passed the original CLI with zero
errors in 102,400 shots. Reaction depth is 39,540 and static Toffoli-like count
is unchanged at 334,768. Their scores are still above the GEO reference.
Support shift was tested on the paired panels only.

## Reproduction

Use the private matched binary, original Python 3.13 verifier kit and extracted
narrow-delivery archive. From the repository root, set INPUT to the raw multirow
KMB, KIT to the contest directory and DELIVERY to narrow-delivery.

```bash
export PYTHONPATH="$PWD/research/partial-shtuka-bridge:$KIT/kickmix:$KIT/verifiers"
export MALLOC_ARENA_MAX=1 MALLOC_TRIM_THRESHOLD_=131072 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
cd research/narrow889-multirow/stage/charts
python3.13 -m build_frob_final "$INPUT" f1.kmb new-f1.json --power 1
python3.13 -m build_frob_final "$INPUT" f11.kmb new-f11.json --power 11
python3.13 shift.py "$INPUT" shift1.kmb 1
for circuit in "$INPUT" f1.kmb f11.kmb shift1.kmb; do
  python3.13 paired.py "$KIT" "$DELIVERY" "$circuit"
done
for seed in 301230114500 202612301833; do
  python3.13 "$KIT/verifiers/dqi/verify_submission_dqi.py" f1.kmb --format kmb --max-workers 1 --num-shots 102400 --batch-size 2048 --seed "$seed"
done
```

Shift s sends support j to j+s modulo 4095 and multiplies syndrome i by
alpha^((i+1)s). Relabeling every mask operand preserves the bit pairing, and
reversing the linear maps restores the original external basis. These identities
are exact. They do not prove the internal decoder succeeds on every input.
