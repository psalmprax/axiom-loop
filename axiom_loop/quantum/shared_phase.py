from axiom_loop.quantum.phase_native import MOD,phase_angle

def compile_shared(blocks,width=22,qubits=23):
    """Measurement-free circuit, with one or two clean scratch wires.
    One-scratch mode uses s*chi(p) = (p xor s)-p and requires an
    unused input wire for prefix MCX. All-zero phase blocks are skipped.
    Multi-control XOR uses a recursively borrowed wire; every borrowed wire
    is restored for arbitrary values. No unchecked phase cancellation.
    """
    if qubits<width+1:raise ValueError("at least one scratch wire required")
    single=qubits==width+1
    # Reject overlapping block geometries; caller verifies coverage on legal domain.
    prev=0
    for b in sorted(blocks,key=lambda x:x.start):
        if b.low_bits>width or b.start<prev or b.start+(1<<b.low_bits)>1<<width:
            raise ValueError("invalid block geometry")
        prev=b.start+(1<<b.low_bits)
    lines=[f'APPEND_TO_REGISTER q{i} r0' for i in range(width)]+['REGISTER r0 "x"']
    def emit(op,*w):lines.append(' '.join([op]+[f'q{i}' for i in w]))
    def mcx(ctrl,t):
        if len(ctrl)<=2:emit(('X','CX','CCX')[len(ctrl)],*ctrl,t);return
        avail=[q for q in range(width,qubits) if q not in ctrl and q!=t]
        # Prefer scratch wires for borrowing. The recursion makes no zero
        # assumptions and restores arbitrary data.
        a=avail[0] if avail else next(q for q in range(qubits) if q not in ctrl and q!=t)
        k=(len(ctrl)+1)//2;A=ctrl[:k];B=[a]+ctrl[k:]
        for _ in range(2):mcx(A,a);mcx(B,t)
    def phase(q,units):
        units%=MOD
        if units:lines.append(f'Z_POW q{q} {phase_angle(units)}')
    # All unconditioned parity terms commute with the block-select phase.
    # Combine their coefficients exactly in Z/(2**64), then synthesize once.
    if not single:raise ValueError("one-scratch identity required")
    aggregate={}
    for b in blocks:
        for p,c in zip(b.masks,b.coeffs):
            if p:aggregate[p]=(aggregate.get(p,0)-c)%MOD
    for p,c in sorted(aggregate.items()):
        if not c:continue
        bits=[i for i in range(width) if p>>i&1];pivot=bits[0]
        for q in bits[1:]:emit('CX',q,pivot)
        phase(pivot,c)
        for q in reversed(bits[1:]):emit('CX',q,pivot)
    flag,t=width,width+1
    for b in sorted(blocks,key=lambda x:x.start):
        L=b.low_bits
        if all(c%MOD==0 for c in b.coeffs):continue
        if single and L==0:raise ValueError("singleton with nonzero phase needs a second scratch wire")
        ctrl=list(range(L,width));neg=[q for q in ctrl if not (b.start>>q)&1]
        for q in neg:emit('X',q)
        mcx(ctrl,flag)
        phase(flag,sum(c for p,c in zip(b.masks,b.coeffs) if not p) if single else sum(b.coeffs))
        for p,c in zip(b.masks,b.coeffs):
            if not p or not (c if single else 2*c)%MOD:continue
            bits=[i for i in range(L) if p>>i&1];pivot=bits[0]
            for q in bits[1:]:emit('CX',q,pivot)
            if single:
                emit('CX',flag,pivot);phase(pivot,c);emit('CX',flag,pivot)
            else:
                emit('CCX',flag,pivot,t);phase(t,-2*c);emit('CCX',flag,pivot,t)
            for q in reversed(bits[1:]):emit('CX',q,pivot)
        mcx(ctrl,flag)
        for q in reversed(neg):emit('X',q)
    return lines

