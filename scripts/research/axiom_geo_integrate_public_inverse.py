"""Compare the actual Apache-2.0 public GF64 XOR and GF4096 reciprocal
components; opt-in replacement only for the zero_flag=None interface.
No production decoder or source archive is modified.
"""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
import kickmix as km
from axiom_geo_hyperplane_review import inverse

def install(text,qubits):
    from cubic_inverse130 import inverse_six_cubic as original
    def replacement(builder,source,target=None,zero_flag=None):
        if zero_flag is not None:return original(builder,source,target,zero_flag)
        if target is None:target=builder.alloc_qubits(6)
        assert len(source)==len(target)==6 and not set(source)&set(target)
        workspace=builder.alloc_qubits(qubits-12);w=list(source)+list(target)+list(workspace)
        bits={}
        for line in text.splitlines():
            p=line.split();op=p[0]
            if op in ('APPEND_TO_REGISTER','REGISTER'):continue
            def q(i):return w[int(p[i][1:])]
            if op=='X':builder.x(q(1))
            elif op=='CX':builder.cx(q(1),q(2))
            elif op=='CCX':builder.ccx(q(1),q(2),q(3))
            elif op=='HMR':
                m=builder.alloc_bits(1)[0];bits[p[2]]=m;builder.hmr(q(1),m)
            elif op=='CZ':
                assert p[3]=='if' and p[4] in bits
                builder.ccz(q(1),q(2),bits[p[4]])
            else:raise ValueError(op)
        if bits:builder.free(km.array(list(bits.values())))
        builder.free(workspace)
        return target
    return replacement

def verify(c,source,target,x,y,expected,seed,out):
    c.to_file(str(out),format='kmb');c=km.Circuit.from_file(str(out))
    n=len(source);shots=len(x);bits=lambda a:np.array([(a>>i)&1 for i in range(n)],dtype=bool)
    sim=km.Simulator(batch_size=shots,seed=seed,counting_operations=True);sim.use_same_registers_as(c)
    sim.write_across_shots(km.array(list(source)),bits(x));sim.write_across_shots(km.array(list(target)),bits(y));sim.do(c)
    assert np.array_equal(sim.read_across_shots(km.array(list(source))),bits(x))
    assert np.array_equal(sim.read_across_shots(km.array(list(target))),bits(expected))
    used=set(map(str,list(source)+list(target)))
    scratch=[km.q(i)for i in range(c.num_qubits)if str(km.q(i))not in used]
    if scratch:assert not np.any(sim.read_across_shots(km.array(scratch)))
    assert not np.any(sim.read_phase_flipped_across_shots())
    return dict(qubits=c.num_qubits,active_toffoli_per_shot=int(sim.operation_statistics().num_toffoli_like)/shots,
                shots=shots,value_errors=0,restoration_errors=0,phase_errors=0,depth=c.reaction_depth(),
                sha256=hashlib.sha256(out.read_bytes()).hexdigest())

def run(source,night,chart,out):
    sys.path[:0]=[str(source),str(night)]
    from cubic_inverse130 import inverse_six_cubic
    from compact_six130 import compact_inverse_six
    import compact_inverse22 as module
    text=chart.read_text()
    import re
    width=max(map(int,re.findall(r'\bq(\d+)\b',text)))+1
    replacement=install(text,width)
    results={}
    for label,fun in [('public-xor64',inverse_six_cubic),('R9-xor64',replacement)]:
        b=km.CircuitBuilder();x=b.create_quantum_register(6,'x');y=b.create_quantum_register(6,'y');fun(b,x,y)
        c=b.finish_circuit();z=np.arange(4096,dtype=np.uint16);xs=z&63;ys=z>>6
        expected=ys^np.array([inverse(int(k))for k in xs],dtype=np.uint16)
        results[label]=verify(c,x,y,xs,ys,expected,97132,out/(label+'.kmb'))
    # Stronger allocated-output external reference: different contract.
    b=km.CircuitBuilder();x=b.create_quantum_register(6,'x');y=compact_inverse_six(b,x)
    c=b.finish_circuit();xs=np.arange(4096,dtype=np.uint16)&63;ys=np.zeros_like(xs)
    expected=np.array([inverse(int(k))for k in xs],dtype=np.uint16)
    results['public-allocated64']=verify(c,x,y,xs,ys,expected,97132,out/'public-allocated64.kmb')
    # Actual public compact reciprocal parent; change only the child function.
    # Return contract is clean allocated output (zero_flag None); source
    # untouched. Verify every GF4096 value against official GF2Field.
    field=km.GF2Field(12);xx=np.arange(4096,dtype=np.uint16);yy=np.zeros_like(xx)
    want=np.array([field.invert(int(k))if k else 0 for k in xx],dtype=np.uint16)
    for name,fun in [('public-reciprocal4096',inverse_six_cubic),('R9-reciprocal4096',replacement)]:
        module.inverse_six_cubic=fun
        b=km.CircuitBuilder();x=b.create_quantum_register(12,'x');y=module.compact_inverse_twelve(b,x)
        c=b.finish_circuit()
        results[name]=verify(c,x,y,xx,yy,want,97132,out/(name+'.kmb'))
    (out/'integration.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('source','night','chart','out'):p.add_argument(x,type=Path)
    a=p.parse_args();run(a.source.resolve(),a.night.resolve(),a.chart.resolve(),a.out.resolve())
