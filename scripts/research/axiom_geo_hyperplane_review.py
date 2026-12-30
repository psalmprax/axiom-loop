"""Independent scalar field reference, literal native simulator, and phase proof."""
import argparse, dataclasses, hashlib, json, random
from collections import Counter
from pathlib import Path
import numpy as np
import kickmix as km
from axiom_loop.geometry.charts import Certificate
from axiom_loop.geometry.affine_chart import Chart,compile_chart,optimize,cost
from axiom_loop.geometry.reversible import compile_certificate

def mul(a,b):
    # Carryless multiplication and polynomial long division, independent of search.
    p=0
    for i in range(6):
        if b>>i&1:p^=a<<i
    while p>=64:p^=67<<(p.bit_length()-7)
    return p

def inverse(x):
    return next(y for y in range(1,64) if mul(x,y)==1) if x else 0

def check_literal(text,width):
    # Symbolic replay on all 64 possible six-bit inputs, with dirty output
    # bits treated separately by the native exhaustive replay. The XOR
    # coefficient of each distinct HMR branch bit must cancel for all inputs.
    one=(1<<64)-1
    v=[sum((x>>j&1)<<x for x in range(64)) for j in range(6)]+[0]*(width-6)
    phases={};measured=set()
    for line in text.splitlines():
        p=line.split();op=p[0]
        if op in ('APPEND_TO_REGISTER','REGISTER'):continue
        def q(i):return int(p[i][1:])
        if op=='X':v[q(1)]^=one
        elif op=='CX':v[q(2)]^=v[q(1)]
        elif op=='CCX':v[q(3)]^=v[q(1)]&v[q(2)]
        elif op=='HMR':
            b=p[2];assert b not in measured;measured.add(b);phases[b]=v[q(1)];v[q(1)]=0
        elif op=='CZ':
            assert p[3]=='if' and p[4] in measured
            phases[p[4]]^=v[q(1)]&v[q(2)]
        else:raise ValueError(op)
    assert all(x==0 for x in phases.values())
    assert v[:6]==[sum((x>>j&1)<<x for x in range(64)) for j in range(6)]
    assert v[6:12]==[sum((inverse(x)>>j&1)<<x for x in range(64)) for j in range(6)]
    assert all(x==0 for x in v[12:])
    return len(phases)

def native(text,meta,out,seed):
    c=km.Circuit(text)
    c.to_file(str(out),format='kmb')
    c=km.Circuit.from_file(str(out))
    assert c.num_qubits==meta['total_qubits']
    # Cartesian product: every input x and every dirty output y, repeated for
    # four independent HMR seeds; no sample-selection bias.
    v=np.arange(4096,dtype=np.uint16)
    x=v&63;y=v>>6
    bits=lambda a:np.array([(a>>i)&1 for i in range(6)],dtype=bool)
    expected=bits(y^np.array([inverse(int(k)) for k in x],dtype=np.uint16))
    def q(xs):return km.array([km.q(i) for i in xs])
    shots=0;active=[]
    for i in range(4):
        sim=km.Simulator(batch_size=len(v),seed=seed+i,counting_operations=True);sim.use_same_registers_as(c)
        sim.write_across_shots(q(range(6)),bits(x));sim.write_across_shots(q(range(6,12)),bits(y))
        sim.do(c)
        assert np.array_equal(sim.read_across_shots(q(range(6))),bits(x))
        assert np.array_equal(sim.read_across_shots(q(range(6,12))),expected)
        assert not np.any(sim.read_across_shots(q(range(12,c.num_qubits))))
        assert not np.any(sim.read_phase_flipped_across_shots())
        g=int(sim.operation_statistics().num_toffoli_like);assert g==len(v)*meta['toffoli_like'];active.append(g//len(v))
        shots+=len(v)
    return dict(**meta,shots=shots,value_errors=0,phase_errors=0,restoration_errors=0,
                active_toffoli=active,depth=c.reaction_depth(),sha256=hashlib.sha256(out.read_bytes()).hexdigest())

def parse(path):
    lines=path.read_text().splitlines();return Certificate(6,tuple(tuple(map(int,x.split())) for x in lines[1:-1]),tuple(map(int,lines[-1].split())))

def run(source,challenger,out):
    base=parse(source);d=json.loads(challenger.read_text())['final'];cand=Certificate(6,tuple(map(tuple,d['gates'])),tuple(d['output_masks']))
    results={}
    for label,cert in [('baseline20',base),('candidate19',cand)]:
        initial=Chart.from_certificate(cert);portfolio=[]
        for seed in range(83021,83029):
            chart,info=optimize(initial,seed=seed,sweeps=12,random_masks=64)
            portfolio.append((cost(chart),seed,chart,info))
        _,seed,chart,info=min(portfolio,key=lambda p:(p[0],p[1]))
        r={'chart':dataclasses.asdict(chart),'search':info,'seed':seed,'all_seeds':[{'seed':s,'cost':c} for c,s,_,_ in portfolio],'circuits':{}}
        for mode,h in [('unitary',False),('hmr',True)]:
            for kind,(text,meta) in [('naive',compile_certificate(cert,measurement_cleanup=h)),('rebased',compile_chart(chart,measurement_cleanup=h))]:
                name=f'{label}-{mode}-{kind}'
                (out/f'{name}.kmx').write_text(text)
                phases=check_literal(text,meta['total_qubits'])
                rr=native(text,meta,out/f'{name}.kmb',82931)
                rr['exact_branch_phase_coefficients']=phases;rr['literal_gate_counts']=dict(Counter(l.split()[0] for l in text.splitlines()))
                r['circuits'][f'{mode}-{kind}']=rr
        results[label]=r
    # Mutated output must fail independent literal proof.
    text,meta=compile_chart(chart,True)
    try:check_literal(text+'X q6\n',meta['total_qubits'])
    except AssertionError:negative=True
    else:raise AssertionError('mutant accepted')
    result={'results':results,'negative_control_rejected':negative,'kickmix_sha256':hashlib.sha256(Path(km.__file__).read_bytes()).hexdigest(),'scope':'local GF64 inverse; not integrated in full decoder'}
    (out/'native-review.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:{'cost':v['search']['final'],'circuits':{q:{a:b for a,b in c.items() if a in ('total_qubits','toffoli_like','shots','literal_gate_counts','depth')}for q,c in v['circuits'].items()}} for k,v in results.items()},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for arg in ('source','challenger','out'):p.add_argument(arg,type=Path)
    a=p.parse_args();run(a.source,a.challenger,a.out)
