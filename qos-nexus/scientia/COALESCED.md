# APEDP → SCIENTIA-X recurrence coalescing challenger
Separately retains and binds the prior certified 256 recurrence table and
first study receipt. APEDP independent review found a work-count improvement:
adjacent maximal runs sharing the same exact (cubic, X mask, Z mask) key can
be merged. Their normalized transfer matrices are identical and
A^r A^s=A^(r+s), including zero/nilpotent cases. Shared dyadic shift and
mask-overlap parity sums are additive. No reassociation across different
keys or nonconsecutive intervals occurs. Parent source/payload/certificate
identities remain unchanged.

On the exact 10M/k50K parent: 45→24 runs, 25→16 vector products, 20→8 zero
skips. All nine observables match the prior certified candidate and R2,
and thus the originally verified native receipt. 1,006 newly selected
descriptors all match the two earlier evaluators without increasing
the product/run counts. Separate test validates expanded interval keys
on all m<18/k and actual parent counts; altered used recurrence fails closed.

Median 60 alternating paired cold timing (nanoseconds):
R2 1,458,579; first cached 315,523; coalesced cached 323,866 (2.64% slower);
first used-chart recertification 881,472; coalesced used-chart recertification
850,300 (3.54% faster). Retain first as cached runtime default; the new
coalescing challenger has fewer arithmetic work units, but no universal
runtime improvement. Existing full certificate admission still applies.
No gate changes, new samples, hardware execution, or error-margin claim.

Reproduce with frozen parent files:
```
python qos-nexus/scientia/phase_coalesced.py
python -m unittest discover -s qos-nexus/scientia -p test_phase_coalesced.py -v
```
