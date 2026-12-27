"""Optional real Qiskit/TKET/PyZX adapters, experimental.
All outputs normalized to same exact native gate basis. External compiler
output never self-certifies; exact APEDP replay is required, including phase.
"""
from fractions import Fraction
import math,time
from apedp_dyn.omega_qdc_scalable import validate,CLIFFORD,MONOMIAL,tableau,clifford_zero_amplitude,inverse,clifford_equal,monomial_equal,monomial_signature,resources,mixed_equal
from apedp_dyn.omega_qdc_unitary import evolve,equal,shift,verify
from axiom_gtc.omega_qdc_unitary import native,phase,simplify


def _quarter(v,tol=1e-8):
    n=round(float(v))
    if not math.isfinite(float(v)) or abs(float(v)-n)>tol:raise ValueError('non-discrete external angle')
    return n

def check(n,source,candidate):
    a=tuple(native(validate(n,source)));b=tuple(native(validate(n,candidate)));both=a+b;k=0
    if all(op in CLIFFORD for op,*_ in both):
        if tableau(n,a)!=tableau(n,b):raise ValueError('external signed tableau mismatch')
        amp=clifford_zero_amplitude(n,a+inverse(b))
        if amp is None or amp[0]!=0:raise ValueError('external global scalar')
        k=amp[1];b+=((('G'+str(k),),) if k else ());proof=clifford_equal(n,a,b)
    elif all(op in MONOMIAL for op,*_ in both):
        av,ap=monomial_signature(n,a);bv,bp=monomial_signature(n,b);ap=dict(ap);bp=dict(bp);k=(ap.pop(0,0)-bp.pop(0,0))%8
        if av!=bv or ap!=bp:raise ValueError('external phase polynomial mismatch')
        b+=((('G'+str(k),),) if k else ());proof=monomial_equal(n,a,b)
    elif n<=6 and len(a)<=2048 and len(b)<=2047:
        left=evolve(n,a,0);d,e=evolve(n,b,0);ks=[i for i in range(8) if equal(left,({j:shift(v,i) for j,v in d.items()},e))]
        if not ks:raise ValueError('external first-column mismatch')
        k=ks[0];b+=((('G'+str(k),),) if k else ());proof=verify({'schema':'axiom.qdc.unitary/v1','mode':'source','qubits':n,'width':n,'gates':a},n,b)
    else:
        # Try exact pullback; recover only discrete global phase, never ignore it.
        proof=None;reason=None
        for k in range(8):
            c=b+((('G'+str(k),),) if k else ())
            try:proof=mixed_equal(n,a,c);b=c;break
            except ValueError as e:
                reason=str(e)
                if 'global phase' not in reason:break
        if proof is None:
            from apedp_dyn.omega_qdc_trace import mixed_trace_equal
            for k in range(8):
                c=b+((('G'+str(k),),) if k else ())
                try:proof=mixed_trace_equal(n,a,c);b=c;break
                except ValueError as e:
                    reason=str(e)
                    if 'budget' in reason or 'bound' in reason:break
        if proof is None:raise ValueError('large mixed external equality not proved: '+str(reason))
    return b,{'method':proof.get('method',proof.get('status')),'global_phase_repair':k,'certificate':proof}

def qiskit_candidate(n,g,level=2):
    from qiskit import QuantumCircuit
    from qiskit.transpiler import generate_preset_clifford_t_pass_manager
    qc=QuantumCircuit(n)
    for op,*q in native(g):
        if op.startswith('G'):qc.global_phase+=int(op[1])*math.pi/4
        else:getattr(qc,op.lower())(*q)
    pm=generate_preset_clifford_t_pass_manager(optimization_level=level,basis_gates=['h','x','z','s','sdg','t','tdg','cx'],seed_transpiler=0,qubits_initially_zero=False)
    c=pm.run(qc);out=[]
    if c.num_qubits!=n or c.layout is not None:raise ValueError('unrequested layout or enlarged width')
    for ins in c.data:
        op=ins.operation.name.upper()
        if op not in ('H','X','Z','S','SDG','T','TDG','CX'):raise ValueError('non-native Qiskit gate')
        out.append((op,*(c.find_bit(q).index for q in ins.qubits)))
    k=_quarter(c.global_phase/(math.pi/4))%8
    if k:out.append(('G'+str(k),))
    return tuple(out)

def tket_candidate(n,g,mode='clifford'):
    from pytket import Circuit,OpType
    from pytket.passes import FullPeepholeOptimise,CliffordSimp,RemoveRedundancies,PauliSimp
    c=Circuit(n)
    for op,*q in native(g):
        if op.startswith('G'):c.add_phase(int(op[1])/4)
        else:c.add_gate(getattr(OpType,{'SDG':'Sdg','TDG':'Tdg'}.get(op,op)),q)
    (FullPeepholeOptimise(allow_swaps=False) if mode=='full' else PauliSimp() if mode=='pauli' else CliffordSimp(allow_swaps=False)).apply(c);RemoveRedundancies().apply(c)
    if c.n_qubits!=n or any(x!=y for x,y in c.implicit_qubit_permutation().items()):raise ValueError('unrequested TKET permutation')
    out=[];global16=_quarter(float(c.phase)*8)
    def rotation(axis,param,q):
        nonlocal global16
        k=_quarter(float(param)*4);global16-=k
        if axis=='X':out.append(('H',q))
        elif axis=='Y':out.extend((('SDG',q),('H',q)))
        out.extend(phase(k,q))
        if axis=='X':out.append(('H',q))
        elif axis=='Y':out.extend((('H',q),('S',q)))
    for cmd in c.get_commands():
        op=cmd.op.type.name;q=[int(x.index[0]) for x in cmd.qubits];params=cmd.op.params
        if op in ('H','X','Y','Z','S','Sdg','T','Tdg','CX','CZ','SWAP'):out.append(({'Sdg':'SDG','Tdg':'TDG'}.get(op,op),*q))
        elif op in ('Rz','Rx','Ry'):rotation(op[-1].upper(),params[0],q[0])
        elif op=='TK1':
            a,b,d=params;rotation('Z',d,q[0]);rotation('X',b,q[0]);rotation('Z',a,q[0])
        elif op=='U1':out.extend(phase(_quarter(float(params[0])*4),q[0]))
        else:raise ValueError('unsupported TKET gate '+op)
    if global16%2:raise ValueError('global phase not eighth-root representable')
    k=(global16//2)%8
    if k:out.append(('G'+str(k),))
    return tuple(native(out))

def pyzx_candidate(n,g,mode='full'):
    import pyzx as zx
    c=zx.Circuit(n);powers={'T':1,'TDG':7,'S':2,'SDG':6,'Z':4}
    for op,*q in native(g):
        if op.startswith('G'):continue # exact checker restores scalar
        if op in powers:c.add_gate('ZPhase',q[0],phase=Fraction(powers[op],4))
        elif op=='H':c.add_gate('HAD',q[0])
        elif op=='X':c.add_gate('NOT',q[0])
        elif op=='CX':c.add_gate('CNOT',*q)
        else:raise ValueError('unsupported PyZX input')
    graph=c.to_graph()
    if mode=='full':zx.simplify.full_reduce(graph);out=zx.extract.extract_circuit(graph).to_basic_gates()
    elif mode=='teleport':out=zx.Circuit.from_graph(zx.simplify.teleport_reduce(graph)).to_basic_gates()
    elif mode=='phase-block':out=zx.optimize.phase_block_optimize(c,pre_optimize=True,quiet=True).to_basic_gates()
    else:raise ValueError('PyZX mode')
    if out.qubits!=n:raise ValueError('PyZX width')
    gates=[]
    for gate in out.gates:
        name=type(gate).__name__
        if name in ('HAD','NOT','Z'):gates.append(({'HAD':'H','NOT':'X','Z':'Z'}[name],gate.target))
        elif name in ('CNOT','CZ','SWAP'):gates.append(('CX' if name=='CNOT' else name,gate.control,gate.target))
        elif name in ('ZPhase','XPhase','S','T'):
            angle=gate.phase*4
            if angle.denominator!=1:raise ValueError('non-Clifford+T PyZX phase')
            if name=='XPhase':gates.append(('H',gate.target))
            gates.extend(phase(int(angle),gate.target))
            if name=='XPhase':gates.append(('H',gate.target))
        else:raise ValueError('unsupported PyZX output '+name)
    return tuple(native(gates))

def run_backend(n,g,backend,objective=('t','cx','gates','depth')):
    options={'qiskit':(('level2',lambda:qiskit_candidate(n,g,2)),('level3',lambda:qiskit_candidate(n,g,3))), 'tket':(('clifford',lambda:tket_candidate(n,g,'clifford')),('full',lambda:tket_candidate(n,g,'full')),('pauli',lambda:tket_candidate(n,g,'pauli'))), 'pyzx':(('full',lambda:pyzx_candidate(n,g,'full')),('teleport',lambda:pyzx_candidate(n,g,'teleport')),('phase-block',lambda:pyzx_candidate(n,g,'phase-block')))}
    if backend not in options:raise ValueError('backend')
    results=[]
    for name,run in options[backend]:
        start=time.process_time_ns()
        try:
            c=run();elapsed=time.process_time_ns()-start;checked,proof=check(n,g,simplify(c));results.append({'name':name,'status':'CERTIFIED','gates':checked,'resources':resources(n,checked),'certificate':proof,'compile_cpu_ns':elapsed})
        except Exception as e:results.append({'name':name,'status':'NOT_CERTIFIED','reason':f'{type(e).__name__}: {e}','compile_cpu_ns':time.process_time_ns()-start})
    valid=[r for r in results if r['status']=='CERTIFIED'];best=min(valid,key=lambda r:tuple(r['resources'][m] for m in (*objective,'t','cx','gates','depth'))) if valid else None
    return {'backend':backend,'selected':best,'attempts':results}
