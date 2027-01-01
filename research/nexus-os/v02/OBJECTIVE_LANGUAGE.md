# NEXUS-Q objective discovery language (NQL08 bounded executable pilot)

The new objective language is parsed in Rust, without an interpreter eval, host imports, arbitrary verification plugins, or substring-based admission. The existing quantum-function grammar remains unchanged. The objective specification binds to a separately supplied existing NEXUS-Q Circuit. The no_std frontend generates a typed plan and existing native compiler proposals; it does not pretend that APEDP runs inside the guest. The full host discovery command requires and actually invokes source-pinned APEDP exact verification before promotion.

## Exact syntax
See examples/discover-optimize.nqd, examples/discover-circuit.nq and examples/discover-field.nqd. Circuit objectives support ordered nonduplicate subsets of toffoli_count, peak_workspace, execution_cost. All three preserve constraints (mathematical_equivalence, quantum_phase, output_contract) are required, exactly once. Budget is 1..128 distinct proof evaluations including baseline. Invalid syntax, unknown identifiers, unsupported verifier or constraint, missing mandatory constraint, malformed integer, duplicate objective, unsupported type, extra statement, Unicode or trailing token are refused. Comments and ASCII whitespace are supported.

    discover fn optimize_circuit(circuit: Circuit) {
        objective {
            minimize toffoli_count;
            minimize peak_workspace;
            minimize execution_cost;
        }
        constraints {
            preserve mathematical_equivalence;
            preserve quantum_phase;
            preserve output_contract;
        }
        search budget = 32;
        verify using APEDP;
        return best_verified_candidate;
    }

The host invokes pinned actual APEDP omega_qdc_unitary.verify, reconstructing the entire original logical program as source target and lowering candidate gates to exact admitted APEDP Clifford+T primitives. Every computational basis column is checked, including global phase and absence of scratch changes. Independent existing Python grammar confirms Rust baseline IR, exact allocated width, preparation copies and terminal-Z bit ordering. Certificate source module pair is admitted by exact SHA256, including its digest helper. Tested exact public APEDP stage commit 5816c65833db903f9b93568b71e165eb7bf28f36 and exact local verified APEDP revision a26216c1141a277ed43ed59258efac96365891ba; mixed/unknown/missing verifier versions refuse. No untrusted source can request any other backend. The trusted local Python package and native library environment is a prerequisite; file hashes are not sandboxing or attestation of an adversarial host.

Resource vector: toffoli_count = actual logical CCX gate count; peak_workspace = allocated logical wire count (no ancillas in this compiler); execution_cost = deterministic one-unit-per-logical-gate proxy, NOT wall time, T-count, hardware depth or monetary cost. CCZ count is also protected. All three resource metrics and CCZ must not worsen for strict promotion, and at least one requested objective must strictly improve. Objective order ranks the deterministic frontier. A peak-workspace-only policy correctly retains the original when no allocated width can be reduced, even if gate shortcuts exist.

Search uses the existing native recursive proof-replayed compiler, existing host adjacent-cancellation optimizer, and bounded recursive local inverse/diagonal fusion across disjoint wires. Every distinct candidate admitted is independently APEDP checked; failure is retained as negative history. Objective vector is not a guarantee of unrestricted global optimum. Limits 4096 ASCII bytes, 64 gates, 1..6 data wires at host verifier; generation cap 4096 distinct queue entries and 524288 pair inspections. No approximations, arbitrary synthesis or unbounded search. Checkpoints use locked atomic replacement on POSIX; each new verified row is committed after exact saved-prefix replay, so an increased budget continues from preserved history. Saved proofs are replayed (cost reported separately) rather than trusted or silently migrated. Refuse stale source, altered proof, or budget below prefix. No arbitrary executable is loaded from the language.

## Host commands
From repository root, build the trusted Rust host library using the existing compiler module:

    rustc --edition=2021 --crate-type cdylib -C opt-level=3 -C overflow-checks=yes research/nexus-os/v02/rust/discover_harness.rs -o /tmp/libnexus_discover.so

Set PYTHONPATH to the repository and a source-pinned APEDP checkout/package:

    PYTHONPATH=.:/path/to/apedp python -m axiom_loop.nexusq.discover research/nexus-os/v02/examples/discover-optimize.nqd research/nexus-os/v02/examples/discover-circuit.nq --native-library /tmp/libnexus_discover.so --checkpoint /tmp/nql-objective-checkpoint.json --receipt /tmp/nql-objective.json

Begin with budget2 then increase to32 using same checkpoint on same circuit and objective contract. The first 2 APEDP proof receipts independently replay; next 30 are fresh, no duplicate candidate search accounting. Unknown APEDP source revisions refuse. To run without checkpoint omit --checkpoint. Host Linux/POSIX checkpoint lock is required when checkpoint specified.

## Actual fixed field dispatch

    discover fn field_multiply(a: GF<4096>, b: GF<4096>) -> GF<4096> {
        ensure result == a * b;
        minimize { quantum_gates, ancilla_qubits, computational_cost }
        certify exact;
    }

The native frontend parses this fixed signature, domain, multiplication relation, objective order and exact certification token into FieldPlan. It is not generic source-text matching for arbitrary synthesis. The host checks both exact source hashes of the existing objective_field adapter (native and host) before dispatching. Only GF(4096), fixed modulus 0x1053, is admitted. The map is the exact reversible embedding (a,b,z) -> (a,b,z XOR a*b), preserving a,b; pure multiplication output requires z=0. 36 wires include inputs/output; zero extra ancilla. Literal Boolean ANF over arbitrary 36-bit input and dirty-target coordinates establishes exact permutation, with no phase debt because circuit consists of CNOT/CCX permutations. Native and host independent replay plus 256 fresh dirty vectors confirm the admitted candidate, not an arbitrary future synthesis. Field trial budget is explicit separate CLI control 1..100000 per round, 1..10 rounds; checkpoint mandatory.

    rustc -C opt-level=3 -C overflow-checks=yes research/nexus-os/v02/rust/objective_field.rs -o /tmp/nql-field
    PYTHONPATH=. python -m axiom_loop.nexusq.discover research/nexus-os/v02/examples/discover-field.nqd --native-library /tmp/libnexus_discover.so --field-repo-root . --field-binary /tmp/nql-field --checkpoint /tmp/nql-field-checkpoint.json --field-trials 1000 --field-rounds 1 --receipt /tmp/nql-field.json

Fresh DSL dispatch 399->396 total logical gates under1000 trials, 42 CCX unchanged,354 CNOTs,36 wires; no claim to surpass separate 392 incumbent. A separate **copied** generation5 392 checkpoint was continued using typed DSL: 1000 trials, generation6, all 1000 not improved, retained392 (42CCX,350CNOTs), exact replay and fresh dirty controls passed. Original checkpoint SHA70fd786dda6ae75403437780789e834f9e08544f6573803d66512de56c7fb517 unchanged.

## Tested scope and evidence

5 Rust parser/compiler unit tests and exact no_std staticlib build. Host 25/25 tests with public stage APEDP and field executable present; local verified APEDP pair also tested separately. 24 additional mixed optimization-rich circuits use deliberately inserted CCX involution pairs; 20 unplanted random circuits have separately documented retained/tied outcomes. Deliberately rich example 10->1 gate, 2->0 CCX, fixed 4 allocated logical wires, selected S(q1); 32 candidates verified over all16 basis columns, 2 prior prefix proofs replayed +30 fresh. Phase-only false equivalence (same zero-state measurement but different global unitary), altered output contract, invalid grammar, malformed checkpoint, unknown APEDP source, unsupported field relation, oversized width, and native failed-output mutation controls refused. No general quantum hardware advantage or arbitrary synthesis claim.

The guest may expose native plan status, never call a host verifier from raw guest language. Public ABI in Rust discover.rs: DiscoveryPlan32 bytes; DiscoveryCompiled592; FieldPlan28. C callbacks nx_discovery_plan, nx_discover_compile, nx_discover_field_plan return 0 success,1 invalid buffers,2 invalid policy,3 invalid circuit where applicable. Host full verifier required before promotion.
