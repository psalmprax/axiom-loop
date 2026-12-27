"""Experimental deeper SU(2) search, optional Qiskit SK proposals and certified
multi-qubit Pauli product synthesis. Accuracy is always APEDP's rational bound.
"""
import math
from scientia_x.omega_qdc_angle import propose_rz
from apedp_dyn.omega_qdc_angle import verify_rz,verify_pauli_rotations
from axiom_gtc.omega_qdc_unitary import simplify

def sk_candidates(num,den,depth=12):
    import numpy as np
    from qiskit.synthesis import SolovayKitaevDecomposition
    from functools import lru_cache
    return _sk(num,den,depth)
from functools import lru_cache
@lru_cache(maxsize=2)
def _sk_engine(depth):
    from qiskit.synthesis import SolovayKitaevDecomposition
    return SolovayKitaevDecomposition(basis_gates=['h','t','tdg'],depth=depth)
def _sk(num,den,depth):
    import numpy as np
    a=math.pi*num/(2*den);target=np.diag([np.exp(-1j*a),np.exp(1j*a)])
    for k in (0,1,2,3):
        qc=_sk_engine(depth).run(target,recursion_degree=k)
        g=[(x.operation.name.upper(),0) for x in qc.data]
        if any(op not in ('H','T','TDG','S','SDG','X','Z') for op,_ in g):continue
        # Try exact eighth-root corrections. Rational verifier chooses; never
        # treat a numerical global-phase estimate as a proof.
        for phase in range(8):
            yield f'sk-{k}-phase-{phase}',tuple(g)+((('G'+str(phase),),) if phase else ())

def synthesize_rz(num,den,*,depths=(8,9,10),epsilon_ppb=None,external=False,refinement=True):
    options=[];ledger=[]
    def add(label,g):
        g=simplify(g)
        try:
            cert=verify_rz(num,den,g);options.append({'label':label,'gates':g,'certificate':cert})
        except ValueError as ex:ledger.append({'label':label,'status':'NOT_CERTIFIED','reason':str(ex)})
    for d in depths:
        try:
            rr=propose_rz(num,den,d)
            for _,g in rr['proposals']:add(f'mitm-{d}',g)
        except ValueError as ex:ledger.append({'label':str(d),'status':'BOUNDED_STOP','reason':str(ex)})
    if refinement:
        from scientia_x.omega_qdc_precision import propose_precision
        for d in (8,9,10):
            for level in (1,2):
                try:add(f'commutator-{d}-{level}',propose_precision(num,den,d,level))
                except (ValueError,TypeError) as ex:ledger.append({'label':f'refine-{d}-{level}','status':'BOUNDED_STOP','reason':str(ex)})
    if external:
        try:
            for label,g in sk_candidates(num,den):add(label,g)
        except (ValueError,ImportError,RuntimeError) as ex:ledger.append({'label':'sk','status':'UNAVAILABLE','reason':str(ex)})
    eligible=[c for c in options if epsilon_ppb is None or c['certificate']['error_upper_ppb']<=epsilon_ppb]
    # Minimize error without tolerance; minimize T count if tolerance provided.
    key=(lambda c:(c['certificate']['error_upper_ppb'],c['certificate']['t_count'])) if epsilon_ppb is None else (lambda c:(c['certificate']['t_count'],c['certificate']['error_upper_ppb']))
    best=min(eligible,key=key) if eligible else None
    return {'status':'CERTIFIED' if best else 'TOLERANCE_NOT_MET','angle':[num,den],'selected':best,'attempts':len(options),'ledger':ledger,'best_error':min((c['certificate']['error_upper_ppb'] for c in options),default=None)}
def synthesize_pauli(n,rotations,*,epsilon_ppb=None,depths=(8,9,10),external=False):
    budget=None if epsilon_ppb is None else epsilon_ppb//len(rotations)
    rows=[synthesize_rz(a,b,depths=depths,epsilon_ppb=budget,external=external) for w,a,b in rotations]
    if any(r['selected'] is None for r in rows):return {'status':'TOLERANCE_NOT_MET','rotations':rows}
    blocks=[r['selected']['gates'] for r in rows];proof=verify_pauli_rotations(n,rotations,blocks,epsilon_ppb)
    return {'status':'CERTIFIED','rotations':rotations,'blocks':blocks,'selected':proof,'epsilon_ppb':epsilon_ppb,'qubits':n}
