"""Compile proof-selected affine leaves using clean prefix flags.

A leaf phase is an XOR of constant and linear syndrome contributions. The
classical mask enters only as conditions on phase gates. No decoded error
register is materialized. Measurement-based AND cleanup is independently
checked in APEDP's phase_contract module.
"""
from scientia_x.affine_conjecture import tree_resources

def compile_affine(tree,b,ns,m):
    width=b*ns;bits=b*m;depth,branches,_=tree_resources(tree)
    lines=[]
    for i in range(ns):
        lines.extend(f'APPEND_TO_REGISTER q{i*b+j} r{i}' for j in range(b));lines.append(f'REGISTER r{i} "S{i}"')
    for i in range(m):
        lines.extend(f'APPEND_TO_REGISTER b{i*b+j} r{ns+i}' for j in range(b));lines.append(f'REGISTER r{ns+i} "E{i}"')
    def term(mask,q,ctrl):
        if not 0<=mask<1<<bits:raise ValueError('mask outside contract')
        op=('NEG' if ctrl is None else f'Z q{ctrl}') if q is None else (f'Z q{q}' if ctrl is None else f'CZ q{ctrl} q{q}')
        for k in range(bits):
            if mask>>k&1:lines.append(f'{op} if b{k}')
    def walk(t,ctrl,k,used):
        if t[0]=='affine':
            c,p=t[1];term(c,None,ctrl)
            for q,mask in p:
                if q in used or not 0<=q<width:raise ValueError('leaf reads modified selector')
                term(mask,q,ctrl)
            return
        _,q,lo,hi=t
        if q in used or not 0<=q<width:raise ValueError('repeated selector')
        seen=used|{q}
        if ctrl is None:
            lines.append(f'X q{q}');walk(lo,q,k,seen);lines.append(f'X q{q}');walk(hi,q,k,seen);return
        a=width+k
        lines.extend((f'X q{q}',f'CCX q{ctrl} q{q} q{a}',f'X q{q}'))
        walk(lo,a,k+1,seen);lines.append(f'CX q{ctrl} q{a}');walk(hi,a,k+1,seen)
        lines.extend((f'HMR q{a} b{bits+k}',f'CZ q{ctrl} q{q} if b{bits+k}'))
    walk(tree,None,0,set())
    return lines,dict(qubits=width+max(0,depth-1),toffoli_like=max(0,branches-1),depth=depth,branches=branches)
