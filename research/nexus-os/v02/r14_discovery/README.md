# NEXUS-QOS R14 — native mathematical relationship discovery

R14 extends the existing native OS, while preserving all seven R12 algorithms,
their R13 challengers and the user-mode execution image. It introduces bounded
scientific hypothesis discovery for signed integer observations. This is a
native, freestanding Rust service called by the kernel's scientific terminal;
the actual AXIOM ecosystem companion software remains on the host.

## Use from the NEXUS-QOS terminal

| Command | Meaning |
| --- | --- |
| `math-discoveries` | list the supported forms |
| `math-discover poly 4 3 6 11 18 27 38` | infer a sequence law with first four observations as training |
| `math-discover recurrence 5 1 1 2 3 5 8 13` | infer a homogeneous recurrence |
| `math-discover conic 3 0 1 1 3 2 5 3 7 4 9` | infer a geometric relation from (x,y) pairs |
| `math-scan sequence 3 1 1 1 1 1` | independently test both sequence families; report ambiguity |
| `math-result 2` | display exact signed coefficients of the last admitted hypothesis |
| `math-example poly /example.nq` then `run /example.nq` | save and execute example observations |
| `math-save /my-proof.nq` then `run /my-proof.nq` | persist original observations and canonical result, then recompute and compare at replay |

The commands above discover, respectively:

* `y(n)=3+3n+2*C(n,2)=n²+2n+3`, with n starting at 0.
* `y[n]=y[n-1]+y[n-2]`.
* `1+2x-y=0`.
* A constant sequence fits both the constant polynomial and order-one
  recurrence; R14 reports both and explicitly refuses global uniqueness.

The file is a replayable hypothesis record, **not** a digitally signed proof
or a general quantified theorem. A changed receipt that does not match the
recomputed result is refused. Unavailable, abstained and malformed inputs do
not leave a stale admitted result. As a basic scientific discipline, the user
must supply truly withheld representative observations; exact agreement does
not establish causality, noise robustness, or universal extrapolation.

## Contracts and boundaries

* ≤64 scalar observations, signed magnitude ≤1,000,000; conics use distinct
  pairs, up to 32. Training count refers to observations (pairs for geometry).
* At least two held-out observations; one or more redundant training equations
  after degrees of freedom. Holdout is never used to fit or change coefficients.
* Polynomial: Newton binomial basis degrees 0–5, exact integers; sequence
  positions are implicit consecutive integers. No claim for arbitrary x or
  real/noisy measurements.
* Recurrence: homogeneous order 1 or 2, unique rational normalized
  coefficients with a shared positive denominator. Singular training design
  is refused.
* Geometry: primitive line or general quadratic conic coefficients in
  [1,x,y,x²,xy,y²]; unique one-dimensional nullspace, first nonzero positive,
  exact integer rank and replay. Degenerate conics allowed if identifiable.
  Duplicate points, ambiguous nullspace, and arithmetic overflow refuse.
* Native independent gate: Pascal triangle value replay, recurrence
  determinant rank and residual verification, and conic modular nonzero-minor
  rank certificate plus exact integer residual verification. The modular rank
  bound is conservative and may refuse if the selected primes hide all minors.
* Host independent Fraction RREF oracle separately verifies the complete
  model and holdout, with false certificates rejected even when resealed.
* A hypothesis is not evidence of a globally new equation. Search is bounded,
  not a replacement for formal proof of unrestricted mathematics.

### ABI

`nx_math_discover(kind,train,values,len,out)`: 12 signed 64-bit words
[kind,status,ncoeff,train,holdout,denominator,c0..c5].
Kinds = 1 polynomial, 2 recurrence, 3 conic. Status 1 admitted, 2 abstain.
Return 0 for valid shape, 1 for invalid (output unchanged).
`nx_math_replay` validates an admitted receipt against the observations,
returning 1 on success and 0 otherwise. ABI uses trusted owned kernel buffers,
not arbitrary userspace pointers.

## Verification

Run the host independent oracle and actual freestanding target-linked replay:

```sh
rustc --edition=2021 --test -O -C overflow-checks=yes rust/math_discovery_harness.rs -o math-tests
./math-tests
rustc --edition=2021 --crate-type cdylib -C opt-level=3 -C overflow-checks=yes rust/math_discovery_harness.rs -o libmath_discovery.so
python tools/independent_math_oracle.py --library ./libmath_discovery.so --output math-oracle.json
make -C kernel BUILD=/tmp/nx14guest RUSTC="rustc +1.85.1"
gcc -O2 -Wall -Wextra -Werror -no-pie -Wl,--gc-sections tools/math_discovery_driver.c /tmp/nx14guest/services.a -o math-driver
python tools/math_discovery_target_replay.py math-oracle.json ./math-driver math-target.json
```

Local R14 signature evidence: 997 independent inputs, 489 admitted,
494 correct abstentions, 14 malformed inputs; all 5,868 receipt-field
mutations, 978 holdout/split mutations, both nonunique relationship controls
and 2,445 external certificate alterations refused. The target-linked replay
checked 11,964 exact fields and rechecked all 489 admitted outputs. Separate
specialists tested 84,737 recurrence cases and 2,482 geometry cases against
independent rational reference implementations. These panel counts are not
counts of novel discoveries. See evidence summaries and the full research backup.

The existing host `scientific_portfolio` supports verified restart/cache
reuse. See [cross-repository audit](CROSS_REPO.md); it invokes actual SCIENTIA-X,
AXIOM-GEO, AXIOM-GTC, and AXIOM-LOOP APIs and matches 148 full native receipts.
The OS does not execute those Python packages directly. Native computation,
host discovery/verification and real quantum hardware are distinct.

R14 does not claim general mathematical discovery, new foundational
mathematics, or quantum computational advantage. The next frontier is
multivariate rational functional discovery, noise/uncertainty modeling,
unit-aware symbolic identities, and selected proof-producing domains.
