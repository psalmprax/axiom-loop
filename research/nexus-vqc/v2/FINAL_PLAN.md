# Final native materialization confirmation
The packed-bit confirmation showed severe data-dependent branch cost when unpacking
random measurement bits; retain that failed experiment unchanged. Replace the
per-bit conditional decoder with a 256-entry byte-expansion table and native run
materialization using validated bounds. Add an independent classical interval
baseline using the same new native expansion kernel as a stronger comparator.
Freeze fresh range seeds 543211 and 998631, tape seed 20270131, nine rotated trials,
same 10M states and output/census/measurement contracts. No performance objective is
accepted without equality of all output bytes and counts. Keep all slowdowns.
