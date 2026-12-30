import argparse,json,random
from pathlib import Path
import numpy as np
from axiom_loop.geometry.field_geometry import field_grid,verify_terms,combine
from axiom_loop.geometry.bilinear_native import gate_list,adaptive_gate_list,circuit_text,verify_gate_list
def native_test(ops,table,n,m,k,seed,shots):
    import kickmix as km
    rng=random.Random(seed)
    # Complete bilinear basis grid plus random dense input/dirty outputs.
    vectors=[(1<<i,1<<j)for i in range(n)for j in range(m)]
    vectors += [(rng.randrange(1<<n),rng.randrange(1<<m))for _ in range(shots-len(vectors))]
    while len(vectors)<shots:vectors.append((0,0))
    assert len(vectors)==shots
    a=np.array([[(v>>i)&1 for v,w in vectors]for i in range(n)],bool)
    b=np.array([[(w>>i)&1 for v,w in vectors]for i in range(m)],bool)
    dirty=[rng.randrange(1<<k)for i in range(shots)]
    c=np.array([[(w>>i)&1 for w in dirty]for i in range(k)],bool)
    wanted=[t^combine([combine(r,w)for r in table],v)for (v,w),t in zip(vectors,dirty)]
    expect=np.array([[(w>>i)&1 for w in wanted]for i in range(k)],bool)
    C=km.Circuit(circuit_text(ops,n,m,k));sim=km.Simulator(batch_size=shots,seed=seed,counting_operations=True);sim.use_same_registers_as(C);q=lambda a,b:km.array([km.q(i)for i in range(a,b)])
    sim.write_across_shots(q(0,n),a);sim.write_across_shots(q(n,n+m),b);sim.write_across_shots(q(n+m,n+m+k),c);sim.do(C)
    assert np.array_equal(sim.read_across_shots(q(0,n)),a)
    assert np.array_equal(sim.read_across_shots(q(n,n+m)),b)
    assert np.array_equal(sim.read_across_shots(q(n+m,n+m+k)),expect)
    assert not np.any(sim.read_phase_flipped_across_shots())
    return dict(shots=shots,active_t=int(sim.operation_statistics().num_toffoli_like)//shots,value_errors=0,phase_errors=0,restoration_errors=0)
def main(inp,out):
    data=json.loads(Path(inp).read_text());rows=[]
    # Fresh scrambled coordinates, one held-out representative per field size.
    chosen=[]
    for n in (6,8,12,16,24):
        r=next(x for x in data['fields']if x['n']==n and x['case']==4)
        chosen.append((r['hidden_input'],r['terms'],f'hidden_GF{n}'))
    chosen.append((field_grid(0x1053),data['actual42']['terms'],'actual_public_GF12'))
    for i,(table,terms,label) in enumerate(chosen):
        n=len(table);assert verify_terms(table,terms)
        a,base=gate_list(terms,n,n,n,optimized=False);b,opt=gate_list(terms,n,n,n,optimized=True,restarts=16)
        c,ad=adaptive_gate_list(terms,n,n,n,restarts=3)
        assert verify_gate_list(a,table,n,n,n) and verify_gate_list(b,table,n,n,n) and verify_gate_list(c,table,n,n,n)
        shots=1<<(max(8,(n*n-1).bit_length()))
        na=native_test(a,table,n,n,n,532400+i,shots);nb=native_test(b,table,n,n,n,532400+i,shots)
        nc=native_test(c,table,n,n,n,532400+i,shots)
        assert na['active_t']==nb['active_t']==nc['active_t']==len(terms)
        rows.append(dict(label=label,baseline=base,scheduled=opt,adaptive=ad,baseline_simulator=na,scheduled_simulator=nb,adaptive_simulator=nc))
        print(label,base,opt,ad,flush=True)
    Path(out).write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');a=p.parse_args();main(a.input,a.output)
