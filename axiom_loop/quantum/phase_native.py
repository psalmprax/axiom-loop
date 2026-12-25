"""Phase-native diagonal synthesis and exact integer spectral certificates.

No quantum-mechanical interpretation is assumed. The Walsh coefficients are
integer phase units; equality modulo 2**64 is checked separately from fitting.
"""
from dataclasses import dataclass
from math import log2, pi
from decimal import Decimal, localcontext
import numpy as np

MOD=1<<64

@dataclass(frozen=True)
class WalshBlock:
    start: int
    low_bits: int
    masks: tuple[int,...]
    coeffs: tuple[int,...]

    def __post_init__(self):
        n=1<<self.low_bits
        if self.start<0 or self.start%n or len(self.masks)!=len(self.coeffs):
            raise ValueError("invalid aligned block")
        if len(set(self.masks))!=len(self.masks) or any(m<0 or m>=n for m in self.masks):
            raise ValueError("invalid Walsh mask")

def evaluate_block(block):
    """Integer Walsh transform in the ring Z/(2**64)."""
    x=np.zeros(1<<block.low_bits,dtype=np.uint64)
    x[list(block.masks)]=[c%MOD for c in block.coeffs]
    for k in range(block.low_bits):
        a=x.reshape(-1,2,1<<k);l=a[:,0,:].copy();r=a[:,1,:].copy()
        a[:,0,:]=l+r;a[:,1,:]=l-r
    return x

def verify_blocks(blocks, targets, tolerance, *, start=1):
    """Exhaustively check a disjoint domain with no floating-point tolerance."""
    targets=np.asarray(targets,dtype=np.uint64);tolerance=np.asarray(tolerance,dtype=np.uint64)
    if targets.shape!=tolerance.shape or targets.ndim!=1: raise ValueError("invalid reference")
    end=start+len(targets);cursor=start;min_margin=MOD;worst=0.;worst_x=None
    for b in sorted(blocks,key=lambda x:x.start):
        if b.start!=cursor or cursor>=end:raise ValueError("gap, overlap or extra block")
        values=evaluate_block(b)[:end-cursor]
        n=len(values);sl=slice(cursor-start,cursor-start+n)
        err=(values-targets[sl]).view(np.int64)
        # unsigned absolute value represents even the signed minimum exactly
        abs_err=np.where(err<0,np.uint64(0)-err.astype(np.uint64),err.astype(np.uint64))
        if np.any(abs_err>=tolerance[sl]):raise ValueError(f"phase tolerance failed at {cursor+int(np.flatnonzero(abs_err>=tolerance[sl])[0])}")
        m=int((tolerance[sl]-abs_err).min());min_margin=min(min_margin,m)
        ratio=abs_err.astype(float)/tolerance[sl].astype(float);i=int(ratio.argmax())
        if ratio[i]>worst:worst=float(ratio[i]);worst_x=cursor+i
        cursor+=n
    if cursor!=end:raise ValueError("incomplete domain")
    return dict(verified_inputs=cursor-start,min_margin_units=min_margin,worst_error_over_tolerance=worst,worst_x=worst_x)

def phase_angle(units):
    """Kickmix half turns as an exact decimal, modulo one full turn."""
    with localcontext() as ctx:
        ctx.prec=100
        v=format(Decimal(units%MOD)/Decimal(1<<63),'f')
        return v if '.' in v else v+'.0'

def compile_blocks(blocks,width=22,qubits=24):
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
                phase(pivot,-c);emit('CX',flag,pivot);phase(pivot,c);emit('CX',flag,pivot)
            else:
                emit('CCX',flag,pivot,t);phase(t,-2*c);emit('CCX',flag,pivot,t)
            for q in reversed(bits[1:]):emit('CX',q,pivot)
        mcx(ctrl,flag)
        for q in reversed(neg):emit('X',q)
    return lines

def rotation_cost(num_rotations, margin_units):
    if num_rotations==0:return 0.
    if margin_units<=0:raise ValueError("nonpositive margin")
    eps=pi*margin_units/MOD/num_rotations
    return num_rotations*(.56*log2(1/eps)+5.3)
