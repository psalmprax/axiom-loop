"""Cross-check exact no_std compiler artifact against Python NEXUS-Q and V4.

Full columns in Q(sqrt(2),i) distinguish global phase, unlike Z probabilities.
Sparse execution checks use the separately linked actual user image.
"""
import argparse
from fractions import Fraction as F
import hashlib,json,random,struct,subprocess,sys
from pathlib import Path

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('driver',type=Path)
    parser.add_argument('repo',type=Path)
    parser.add_argument('gtc',type=Path)
    parser.add_argument('elf',type=Path)
    parser.add_argument('binary',type=Path)
    parser.add_argument('output',type=Path)
    a=parser.parse_args()
    sys.path[:0]=[str(a.repo),str(a.gtc/'src'),str(a.repo/'research/nexus-os/v02/tools')]
    from sparse_reference import OPS, ZERO, ONE, column, add, mul, exact_dense, NativeImage, verify_case
    from axiom_loop.nexusq.language import compile_source,CompileError,ARITY
    from axiom_loop.nexusq.optimizer import optimize
    from axiom_loop.vqc.hybrid import compile_hybrid
    from axiom_gtc.exact_frame_simulator import Cyclo,CZERO
    driver=a.driver.resolve()
    def emit(source,opt):
        raw=source.encode('ascii') if isinstance(source,str) else source
        p=subprocess.run([str(driver),str(opt)],input=raw,check=True,capture_output=True,timeout=5)
        assert len(p.stdout)==284
        status,width,n,old,rewrites,copies=struct.unpack_from('<iIIIIQ',p.stdout)
        if status:
            assert p.stdout[4:]==bytes([0xa5])*280,'refusal modified output'
            return None
        assert n<=64
        gates=[]
        for i in range(64):
            o,x,y,z=struct.unpack_from('4B',p.stdout,28+4*i)
            if i>=n:assert (o,x,y,z)==(0,0,0,0)
            else:
                op=OPS[o-1];gates.append((op,*[x,y,z][:ARITY[op]]))
        return width,tuple(gates),copies,old,rewrites
    def source(width,gates,*,copies=None):
        body=''.join(op+'('+','.join(f'q[{i}]' for i in qs)+');' for op,*qs in gates)
        return ('quantum fn trial()'+(f'->bits[{width}]' if copies is None else '')+'{ q=qubits['+str(width)+']();'+body+
                ('return measure(q);' if copies is None else f'ens=repeat_independent(q,copies={copies});execute_stream(ens);')+'}')
    def unitary(gates,wires):
        # Same exact dense gate columns as independent sparse oracle, but
        # start from every basis vector and retain signed complex amplitudes.
        idx={q:i for i,q in enumerate(wires)}
        dim=1<<len(wires)
        cols=[]
        for initial in range(dim):
            state=[ZERO]*dim;state[initial]=ONE
            for op,*qs in gates:
                masks=[1<<idx[q] for q in qs]
                outside=~sum(masks);out=[ZERO]*dim
                for word,amp in enumerate(state):
                    if amp==ZERO:continue
                    local=sum(int(bool(word&m))<<i for i,m in enumerate(masks))
                    for target,coefficient in column(op,local):
                        dst=(word&outside)|sum(m for i,m in enumerate(masks) if target>>i&1)
                        out[dst]=add(out[dst],mul(coefficient,amp))
                state=out
            cols.append(state)
        return cols
    def cyclo_pair(p):
        x,y=p
        exp=max(x.denominator.bit_length()-1,y.denominator.bit_length()-1)
        return Cyclo((int(x*(1<<exp)),int(y*(1<<exp)),0,-int(y*(1<<exp))),exp)
    def cost(gs):return (len(gs),sum(op in ('CCX','CCZ') for op,*_ in gs),sum(op in ('H','T','TDG') for op,*_ in gs))
    rng=random.Random(20270101)
    fixtures=[]
    # Fresh grammar fixtures with loop variables, nesting, comments, number separators, streams.
    fixtures.extend([
        ('nested', 'quantum fn b()->bits[4]{//comment\nreg=qubits[4]();for i in 0..2{for j in 2..4{CX(reg[i],reg[j]);}}return measure(reg);}'),
        ('stream','quantum fn c(){r=qubits[6_4]();H(r[0]);CX(r[0],r[63]);e=repeat_independent(r,copies=10_000);execute_stream(e);}'),
        ('empty','quantum fn f()->bits[1]{q=qubits[1]();return measure(q);}'),
        ('explicit',source(4,[('T',0),('X',1),('T',0),('CCX',0,1,2),('S',3),('CCX',1,0,2)])),
        ('phase',source(4,[('S',0),('S',0),('SDG',1),('SDG',1),('T',2),('T',2),('TDG',3),('TDG',3)])),
        ('phase_sign',source(1,[('X',0),('Z',0),('X',0)])),
        ('max_gates',source(2,[('X',0)]*64)),
    ])
    for i in range(96):
        width=rng.choice([2,3,4,8,64])
        wires=rng.sample(range(width),min(width,4))
        gs=[]
        for j in range(rng.randint(6,15)):
            op=rng.choice([o for o in OPS if ARITY[o]<=len(wires)])
            q=rng.sample(wires,ARITY[op]);gs.append((op,*q))
            if rng.random()<.30:
                unused=[x for x in wires if x not in q]
                if unused:gs.append(('Z',rng.choice(unused)))
                inv={'S':'SDG','SDG':'S','T':'TDG','TDG':'T'}.get(op,op)
                gs.append((inv,*q))
        if cost(gs)[2]<=20:fixtures.append((f'random-{i}',source(width,gs,copies=97 if i%7==0 else None)))
    # Untuned fresh holdout: no planted inverse or phase pair. Report
    # separately from rewrite-enriched fixtures; no universal speed claim.
    for i in range(64):
        width=rng.choice([2,3,4,8,64]);wires=rng.sample(range(width),min(width,4))
        gs=[]
        for j in range(rng.randint(8,24)):
            o=rng.choice([o for o in OPS if ARITY[o]<=len(wires)])
            gs.append((o,*rng.sample(wires,ARITY[o])))
        fixtures.append((f'holdout-{i}',source(width,gs)))
    native=NativeImage(a.elf,a.binary)
    results=[];cols=entries=shots=v4cases=0
    try:
        for i,(name,src) in enumerate(fixtures):
            program=compile_source(src)
            raw=emit(src,0);new=emit(src,1)
            assert raw is not None and new is not None
            assert raw[:4]==(program.width,program.gates,program.copies or 0,len(program.gates))
            assert raw[4]==0 and new[0]==program.width and new[2:4]==raw[2:4]
            incumbent,_=optimize(program)
            costs=[cost(program.gates),cost(incumbent.gates),cost(new[1])]
            assert all(x<=y for x,y in zip(costs[2],costs[1])),(name,costs)
            wires=sorted({q for _,*qs in raw[1] for q in qs})
            assert len(wires)<=4
            before=unitary(raw[1],wires);after=unitary(new[1],wires)
            assert before==after,('full unitary including phase',name)
            cols+=len(before);entries+=len(before)**2
            # Verify actual linked ring-3 user code for native-supported jobs.
            # Full semantics checked above even when runtime admission refuses.
            count=min(program.copies or 97,97)
            if costs[2][2]<=20:
                r=verify_case(native,new[0],new[1],count,1234567+i);shots+=r['shots']
            else:r=None
            if program.width<=8:
                exact,_=exact_dense(program.gates)
                m,d=compile_hybrid(program.width,program.gates).exact_probabilities()
                mn,dn=compile_hybrid(program.width,new[1]).exact_probabilities()
                for j,(b,c) in enumerate(zip(m,mn)):
                    oracle=cyclo_pair(exact.get(j,(F(0),F(0))))
                    assert b==oracle*d and c==oracle*dn
                v4cases+=1
            results.append(dict(name=name,width=raw[0],costs=costs,rewrites=new[4],native_shots=0 if r is None else r['shots']))
    finally:native.close()
    invalid=[
      b'',b'\xff',b' '*4097,
      'quantum fn b()->bits[2]{ q=qubits[2](); H(q[2]);return measure(q);}',
      'quantum fn b()->bits[2]{ q=qubits[2](); CX(q[0],q[0]);return measure(q);}',
      'quantum fn b()->bits[1]{ q=qubits[2]();return measure(q);}',
      'quantum fn b()->bits[1]{ q=qubits[1]();for q in 0..1{X(q[0]);}return measure(q);}',
      'quantum fn b()->bits[1]{ q=qubits[1]();for i in 0..1{}return measure(q);}',
      'quantum fn b()->bits[1]{ q=qubits[1]();for i in 1..1{H(q[0]);}return measure(q);}',
      'quantum fn b()->bits[1]{ q=qubits[1]();H(q[0_]);return measure(q);}',
      'quantum fn b()->bits[1]{ q=qubits[1]();H(q[0__0]);return measure(q);}',
      'quantum fn b()->bits[1]{ q=qubits[1]();H(q[18446744073709551616]);return measure(q);}',
      'quantum fn b()->bits[1]{ q=qubits[1]();RZ(q[0]);return measure(q);}',
      source(65,[]),source(2,[('X',0)]*65),source(64,[],copies=15_625_001),
      'quantum fn b()->bits[1]{q=qubits[1]();return measure(q);} quantum fn c(){}',
      'quantum fn H()->bits[1]{q=qubits[1]();return measure(q);}',
      'quantum fn d()->bits[1]{q=qubits[1]();for a in 0..1{for b in 0..1{for c in 0..1{for d in 0..1{for e in 0..1{H(q[0]);}}}}}return measure(q);}',
    ]
    for s in invalid:
        assert emit(s,0) is None and emit(s,1) is None,s
    assert emit(source(1,[]),2) is None
    strict=sum(x['costs'][2]!=x['costs'][1] for x in results)
    hold=[x for x in results if x['name'].startswith('holdout-')]
    holdout=dict(cases=len(hold),strict_wins=sum(x['costs'][2]!=x['costs'][1] for x in hold),python_gates=sum(x['costs'][1][0] for x in hold),new_gates=sum(x['costs'][2][0] for x in hold),python_ccx=sum(x['costs'][1][1] for x in hold),new_ccx=sum(x['costs'][2][1] for x in hold))
    out=dict(accepted_programs=len(results),full_unitary_columns=cols,exact_matrix_entries=entries,
             v4_exact_probability_cases=v4cases,actual_native_sparse_matched_shots=shots,
             invalid_refusals=len(invalid)*2+1,strict_pareto_wins=strict,untuned_holdout=holdout,
             raw_gate_total=sum(x['costs'][0][0] for x in results),
             python_incumbent_gate_total=sum(x['costs'][1][0] for x in results),
             new_gate_total=sum(x['costs'][2][0] for x in results),
             python_incumbent_ccx_total=sum(x['costs'][1][1] for x in results),
             new_ccx_total=sum(x['costs'][2][1] for x in results),
             native_sparse_image_sha256=hashlib.sha256(a.binary.read_bytes()).hexdigest(),
             compiler_driver_sha256=hashlib.sha256(driver.read_bytes()).hexdigest(),cases=results)
    a.output.write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items() if k!='cases'})
if __name__=='__main__':main()
