# R19 candidate — graphical native dataset workflow

R18 introduced CLI CSV dataset creation, revision and import. R19 makes the
ordinary guest Science Studio itself a usable path to file-backed data rather
than requiring a separate manual terminal command.

1. Open Science Studio and select Discovery; select Polynomial, Recurrence,
   or Line / conic.
2. Select **Edit input** and replace the starter with your own TRAIN and
   observations. Enter runs exact hypothesis discovery and returns to Studio.
3. **Save CSV** creates a real, new native file with the observations. Enter
   accepts the proposed filename, or use a new name for a versioned revision.
   Existing CSVs are never overwritten. Merely saving observations preserves
   the current solver receipt, if one was admitted.
4. **Import CSV** opens a native input field with the training count and a CSV
   path. Edit the values or path, then Enter. The guest reads raw file bytes
   using R18's strict CSV parser and runs the existing exact solver with the
   requested training/held-out split. Results and abstentions return to Studio.
5. **Save result** writes the separate exact hypothesis certificate.
   **Replay saved** recomputes it, including after a cold restart. A failed
   holdout or malformed import invalidates the previous admitted receipt and
   disables save. Save CSV remains available for valid observations that do
   not fit a supported equation.

At compact window sizes the four input/data actions occupy a single row,
leaving the result pane and certificate buttons accessible. Canceling an
editor returns without writing or running. The path currently targets the
bounded native root filesystem; no Windows/VMware shared-folder import or
general networking is introduced.

Evidence: native host control-path probes with the actual Rust math kernel
exercise CSV create, no-overwrite, import, held-out refusal, invalid split,
missing file, cancel, and cold-state import. The existing actual-QEMU
Science Studio workflow is extended for real mouse/keyboard CSV create,
revision, import, original byte readback, cold import and certificate replay.
Actual QEMU execution is required before promotion; the local worker does
not provide QEMU or VMware.
