"""Emit actual 4-AND scalar reciprocal-norm readouts; X-measure scratch and repay phase."""
from pathlib import Path
import json,numpy as np,kickmix as km
H=Path(__file__).resolve().parent
W={4:([[2,60],[18,78],[26,74],[482,750]],1804),6:([[4,66],[36,82],[46,94],[432,694]],1798),5:([[6,122],[20,32],[28,42],[456,714]],1794),3:([[8,22],[38,72],[44,76],[496,766]],1806),2:([[10,34],[48,86],[50,90],[462,704]],1806),1:([[12,84],[16,98],[24,108],[426,684]],1798),7:([[14,100],[56,64],[58,68],[402,660]],1798)}
def m8(a,b):
    z=0
    while b:
        if b&1:z^=a
        b>>=1;a<<=1
        if a&8:a^=11
    return z
def f(x):
    a=x&7;b=x>>3;n=m8(a,a)^m8(a,b)^m8(5,m8(b,b))
    return next((y for y in range(1,8) if m8(n,y)==1),0)
def indices(m):return [i for i in range(1,11) if m>>i&1]
# Variable bits 1..6 source q0..5 ; 7..9 g1..3 q7..9. q6 dirty target.
def wire(i):return i-1 if i<=6 else i
def align(a,b):
    assert not (a|b)&1 and a and b and a!=b
    i=indices(a)[0]
    ops=[f'CX q{wire(k)} q{wire(i)}' for k in indices(a) if k!=i]
    if b>>i&1:b^=a^(1<<i)
    j=next(k for k in indices(b) if k!=i)
    ops += [f'CX q{wire(k)} q{wire(j)}' for k in indices(b) if k!=j]
    return ops,wire(i),wire(j)
def emit(gates,out,negative=False):
    L=[]
    for j,(a,b) in enumerate(gates):
        ops,i,k=align(a,b);q=7+j if j<3 else 6
        L+=ops+[f'CCX q{i} q{k} q{q}']+ops[::-1]
    assert out&(1<<10)
    L += [f'CX q{wire(i)} q6' for i in indices(out^(1<<10))]
    for j,(a,b) in reversed(list(enumerate(gates[:3]))):
        L += [f'HMR q{7+j} b{j}'];ops,i,k=align(a,b)
        if not negative:L+=ops+[f'CZ q{i} q{k} if b{j}']+ops[::-1]
    return '\n'.join(L)+'\n'
def verify(mask,path):
    c=km.Circuit.from_file(str(path));q=km.array([km.q(i) for i in range(7)]);scratch=km.array([km.q(i)for i in range(7,10)])
    v=np.arange(128,dtype=np.uint16)
    desired=v^np.array([(((f(int(x)&63)&mask).bit_count()%2)<<6) for x in v],dtype=np.uint16)
    bits=lambda w:np.array([(w>>i)&1 for i in range(7)],dtype=bool)
    results=[]
    for seed in range(4401,4405):
        sim=km.Simulator(batch_size=128,seed=seed,counting_operations=True);sim.use_same_registers_as(c);sim.write_across_shots(q,bits(v));sim.do(c)
        results.append(dict(seed=seed,shots=128,value_errors=int((sim.read_across_shots(q)!=bits(desired)).any(axis=0).sum()),scratch_errors=int(sim.read_across_shots(scratch).any(axis=0).sum()),phase_errors=int(sim.read_phase_flipped_across_shots().sum())))
    return dict(mask=mask,qubits=c.num_qubits,static=int(c.operation_statistics().num_toffoli_like),operations=len(c),reaction_depth=c.reaction_depth(),results=results)
out=[]
for k,(g,o) in W.items():
    p=H/f'scalar-{k}.kmx';p.write_text(emit(g,o));r=verify(k,p)
    assert r['static']==4 and r['qubits']==10 and all(not (x['value_errors']+x['scratch_errors']+x['phase_errors']) for x in r['results']),r
    km.Circuit.from_file(str(p)).to_file(str(p.with_suffix('.kmb')),format='kmb');out.append(r)
p=H/'negative.kmx';p.write_text(emit(*W[4],negative=True));bad=verify(4,p);assert sum(x['phase_errors']for x in bad['results'])>0
result=dict(candidates=out,negative=bad,total_shots=7*4*128)
(H/'scalar-receipt.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
