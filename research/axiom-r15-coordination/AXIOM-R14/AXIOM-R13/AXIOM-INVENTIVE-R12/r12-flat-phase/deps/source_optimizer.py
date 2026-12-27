"""Incumbent-aware exact optimization of supplied diagonal gate circuits."""
from phase_portfolio import compile_phase,verify_table,_key,dominates,METRICS
from constants_phase import evaluate,cost
from scientia_x.quantum_phase_synthesis import SynthesisLimit

def optimize_source(n,gates,*,global_phase=0,objective='native',guard_all=False,max_ancilla=128,**limits):
    """Expose source phase and retain supplied gate circuit as a fallback.

    Only diagonal, clean-ancilla input on computational basis is admitted.
    With guard_all, require a candidate strictly improve at least one
    metric without worsening any of the five declared resource metrics.
    """
    if type(n)!=int or not 1<=n<=8:raise ValueError('source width 1..8')
    gates=tuple(tuple(g) for g in gates)
    if type(global_phase)!=int or not 0<=global_phase<8:raise ValueError('source global phase')
    # A source gate must be physically well-formed before basis replay.
    for op,*v in gates:
        arity={'X':1,'CX':2,'CCX':3,'CZ':2,'CCZ':3,'P8':2}
        if op not in arity or len(v)!=arity[op]:raise ValueError('malformed source gate')
        wires=v[:1] if op=='P8' else v
        if len(set(wires))!=len(wires) or any(type(j)!=int or not 0<=j<n+128 for j in wires):raise ValueError('malformed source wires')
        if op=='P8' and (type(v[1])!=int or not 0<=v[1]<8):raise ValueError('malformed source phase')
    table=[]
    for x in range(1<<n):
        y,p=evaluate(gates,x,global_phase)
        if y!=x:raise SynthesisLimit('source is not a diagonal clean-ancilla phase action')
        table.append(p)
    old={'method':'supplied_source','gates':gates,'global_phase':global_phase,'cost':cost(n,gates),
         'certificate':verify_table(n,table,gates,global_phase)}
    old_allowed=old['cost']['ancilla']<=max_ancilla and old['cost']['native_gates']<=limits.get('gate_budget',2000000)
    try:q=compile_phase(n,table=table,objective=objective,max_ancilla=max_ancilla,**limits)
    except SynthesisLimit as e:
        if not old_allowed:raise
        return {**old,'source_cost':old['cost'],'source_certificate':old['certificate'],
                'blind_cost':None,'blind_method':None,'blind_rejection':str(e),'guard_all':guard_all,
                'objective':objective,'source_preserved':True,'verified_candidates':1}
    eligible=q['pareto_frontier']
    if guard_all:eligible=[v for v in eligible if dominates(v['cost'],old['cost'])]
    best=min(eligible,key=lambda v:_key(v['cost'],objective),default=None)
    if best is None or old_allowed and _key(old['cost'],objective)<=_key(best['cost'],objective):
        if not old_allowed:raise SynthesisLimit('no source-dominating candidate within cap')
        selected=old
    else:selected=best
    return {**selected,'source_cost':old['cost'],'source_certificate':old['certificate'],
            'blind_cost':q['cost'],'blind_method':q['method'],'guard_all':guard_all,'objective':objective,
            'source_preserved':selected['method']=='supplied_source','verified_candidates':q['verified_candidates']+1}
