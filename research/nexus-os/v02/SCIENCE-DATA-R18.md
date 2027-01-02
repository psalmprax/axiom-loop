# R18 candidate — native persistent science datasets

Science Studio's finite exact integer equation engine now has a file-backed CSV
workflow in its guest Terminal, rather than only fixed examples and ephemeral
inline observations. The Discovery Guide points users to `math-data-help`.

For example, enter each line in the guest Terminal (press 5 to open Terminal):

```text
math-data-help
math-dataset poly /obs.csv 3 6 11 18 27 38
read /obs.csv
math-import poly 4 /obs.csv /obs.nq
math-result 2
run /obs.nq
```

The example writes an ordinary native CSV file containing six observations.
The first four are training and the last two held out; discovery uses the
existing exact R14 solver. If it admits a unique supported hypothesis, the
optional fourth argument saves a standalone certificate with the original
observations and exact receipt. The file is not a proof of a universal theorem.
`run /obs.nq` recomputes it independently of later edits to the data, including
after a cold restart. Import without the last optional argument runs the data
without saving a certificate. `math-save NEWPATH` still saves the last admitted
hypothesis separately.

For a reproducible revision, keep the baseline and create a new dataset file:

```text
math-dataset-revise poly /obs.csv /rev.csv 3 6 11 18 28 38
math-import poly 4 /rev.csv /rev.nq
```

The changed holdout deliberately causes the original family to abstain; no
stale model or certificate is promoted. The original observation and certificate
files remain unchanged. Versioned revisions validate the original CSV and
create a new file without overwriting existing files. The ordinary native
filesystem can import previously created compatible CSV bytes. This does not
introduce a host shared-folder or removable-media driver for external files.

Supported grammar:

- Polynomial and recurrence: optional `value` header; one integer per row.
- Conic: optional `x,y` header; two integers per row; TRAIN counts pairs.
- LF or CRLF line endings; optional final newline; spaces/tabs around each
  number are accepted. Strict decimal signed integer values limited to
  [-1,000,000, 1,000,000]. No quotes, floating-point, empty cells, blank rows,
  extra columns, bare CR, header repetition or NUL. Maximum 64 scalar values,
  32 conic pairs, 960 input bytes, and at least two held-out observations.
- Dataset and receipt paths refer to the bounded native root filesystem.
  Existing files never get overwritten by these commands.
- The certificate contains canonical observations, not a byte-for-byte
  external CSV provenance hash; replay is self-contained and not a claim that
  a subsequently edited external file still has the same contents.

Independent host verification exercises deterministic generated data, malformed
CSV, versioning/overwrite refusals and the actual freestanding Rust solver with
native terminal/file service IO doubles. A hosted actual-QEMU route extends the
existing math-discovery integration to create/read CSV bytes, import and save an
exact result, create a changed held-out revision, refuse its certificate,
re-read the preserved baseline, cold-import and replay the original certificate.
Native guest/VMware claims require exact hosted/device evidence; no QEMU or
VMware launch has been executed on the local candidate worker.
