"""Scratch-clean, signed-channel-preserving reversible lowering.

All product coordinates are computed exactly; output is XORed into arbitrary
dirty output registers. Each temporary product is X-measured and its phase
paid with a classically guarded CZ between its original affine operands.
This is a simple clean-ancilla backend, not an optimal allocator.
"""
from .charts import Certificate

def compile_certificate(c:Certificate,*,measurement_cleanup=True):
    n=c.input_bits;no=len(c.outputs);ng=len(c.gates)
    lines=[]
    for i in range(n):lines.append(f"APPEND_TO_REGISTER q{i} r0")
    lines.append("REGISTER r0")
    for j in range(no):lines.append(f"APPEND_TO_REGISTER q{n+j} r1")
    lines.append("REGISTER r1")
    wires=[None]+list(range(n))+list(range(n+no,n+no+ng))
    s0=n+no+ng;s1=s0+1
    def terms(mask,t):
        out=[]
        if mask&1:out.append(f"X q{t}")
        for i in range(1,len(wires)):
            if mask>>i&1:out.append(f"CX q{wires[i]} q{t}")
        return out
    def coords(a,b):
        return terms(a,s0)+terms(b,s1)
    for k,(a,b) in enumerate(c.gates):
        if a<0 or b<0 or a.bit_length()>n+1+k or b.bit_length()>n+1+k:raise ValueError("noncausal gate")
        ops=coords(a,b);lines+=ops
        lines.append(f"CCX q{s0} q{s1} q{wires[n+1+k]}")
        lines+=list(reversed(ops))
    for j,o in enumerate(c.outputs):
        if o<0 or o.bit_length()>len(wires):raise ValueError("output mask")
        lines+=terms(o,n+j)
    for k in reversed(range(ng)):
        a,b=c.gates[k];ops=coords(a,b);lines+=ops
        t=wires[n+1+k]
        if measurement_cleanup:
            lines.append(f"HMR q{t} b{k}")
            lines.append(f"CZ q{s0} q{s1} if b{k}")
        else:lines.append(f"CCX q{s0} q{s1} q{t}")
        lines+=list(reversed(ops))
    return "\n".join(lines)+"\n",dict(input_qubits=n,output_qubits=no,temporary_product_qubits=ng,
        scratch_qubits=2 if ng else 0,total_qubits=n+no+ng+2 if ng else n+no,
        toffoli_like=ng if measurement_cleanup else 2*ng,measurement_bits=ng if measurement_cleanup else 0)
