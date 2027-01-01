# R14 mathematical discovery on actual quantum algorithm outputs

## Reproduce

From the NEXUS-QOS v02 source directory, with a freshly compiled native target archive:

```sh
q=r14_discovery/quantum_transfer
make -C kernel BUILD=/tmp/nx14guest RUSTC="rustc +1.85.1"
gcc -std=c17 -O2 -Wall -Wextra -Werror -Wl,--gc-sections -no-pie "$q/driver.c" /tmp/nx14guest/services.a -o /tmp/nx14quantum
python "$q/quantum_transfer.py" --driver /tmp/nx14quantum --archive /tmp/nx14guest/services.a --output /tmp/nx14quantum-receipts.json
```

This driver links the real freestanding NEXUS-QOS Rust service code, invoking
the public `nx_eval_algorithm`, `nx_math_discover`, and `nx_math_replay` ABIs.
It is a host-linked execution of the **target-compiled** service archive,
not a replacement oracle or a QEMU/VM boot.

The experiment compares every receipt field of the unchanged R12 baseline
and R13 optimization, preserves raw results, fits on the first six (Grover),
five (QPE) or two/five (QFT) samples, independently predicts the final samples
without feeding them into the recurrence, and replays mathematical receipts
against the original data. Training-only integer scaling is frozen before
validation; unsupported scales do not trigger refitting.

## Exact relationships

- In 20 Grover amplitude-amplification trajectories with K/N = 1/4 or 3/4,
  the measured probability sequence has training mean 1/2. Define
  `y = (P - 1/2) / (1/4)`. R14 discovers the canonical second-order
  recurrence `y_n = - y_(n-1) - y_(n-2)` on all 20 trajectories.
  The recurrence free-runs on held-out rounds 6–10.
- All-marked or half-marked Grover trajectories yield constant P and an
  exact degree-zero polynomial after training-only scaling.
- Dyadic QPE trajectories use a sequence of eigenphase numerators
  `p_j = p_0 + step*j`, denominator 2^width. R14 recovers the peak-bin
  polynomial `p_0 + step*j` from native output, with exact peak probability 1.
- QFT uniform input-basis measurement probabilities across separately
  selected probes give the constant degree-zero relation.
- An independent dense rational simulation checks 2,706 Grover output
  probabilities. Known Grover probability dynamics also imply the exact
  centered recurrence `z_n = [2-16r(1-r)]z_(n-1)-z_(n-2)`, where
  `z=P-1/2` and `r=K/N`; that formula is **not supplied** to R14.
  The 208 other trajectories are not admitted by the bounded ppb chart and
  are recorded as preprocessing refusals, not as native solver failures.

See `receipts.json` for every observed algorithm output, training transform,
native equation receipt, held-out forecast, and mutated-data refusal, and
`summary.json` for the local summary. All admitted relations are known mathematics,
not novelty or a universal proof; testing is bounded classical simulation.
