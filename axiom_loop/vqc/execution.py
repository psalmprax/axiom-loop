"""Isolated bounded exact Clifford+T jobs using the existing companion engine.
Independent APEDP certificate covers <=8 qubits; no physical submissions.
"""
def exact_job(n,gates):
    if type(n)is not int or not 1<=n<=8 or not isinstance(gates,list) or len(gates)>128:raise ValueError("independently verified job budget (8 qubits, 128 gates)")
    from axiom_gtc.qwp_quantum_processor import compile_gates,execute
    from apedp_dyn.nexus_qwp_r14 import exact_basis_probabilities
    program=compile_gates(n,gates)
    sim=execute(program,max_support=256,max_total_support=4096)
    truth=exact_basis_probabilities(n,gates);probs=[]
    for i,(coeffs,e) in enumerate(truth):
        z=sim.basis_probability(i)
        if (z.coeffs,z.exp)!=(coeffs,e):raise ArithmeticError("independent exact basis certificate disagreement")
        probs.append(float(complex(z).real))
    if abs(sum(probs)-1)>1e-12 or min(probs)<-1e-12:raise ArithmeticError("mass")
    return dict(scope="isolated ideal exact simulation",qubits=n,source_gates=len(gates),compiled_gates=len(program["gates"]),basis_probabilities=probs,exact_basis_certificate=True,physical_qubits=0)
