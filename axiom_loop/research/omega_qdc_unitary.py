"""AXIOM-QDC R2: bounded exact unitary synthesis, native lowering and redesign."""
from apedp_dyn.omega_qdc_unitary import normalize,verify,replay,METRICS,MAX_WIDTH,MAX_GATES,graph
from scientia_x.omega_qdc_unitary import combine,compatible_blocks,clifford_frame
from axiom_gtc.omega_qdc_unitary import pauli_individual,pauli_blocks,qft,native,simplify
from omega.omega_qdc_native import route_native


def proposals(p):
    n=p['qubits'];m=p['mode']
    if m=='qft':
        w=n+int(n==3)
        yield 'textbook-qft',w,qft(n)
        yield 'relative-compute-qft',w,qft(n,True)
    elif m=='source':
        yield 'native-source',p['width'],native(p['gates'])
        yield 'relative-conjugation',p['width'],native(p['gates'],True)
        for title,g in [('exact',native(p['gates'])),('relative',native(p['gates'],True))]:
            try:r,frame,k=clifford_frame(p['width'],g)
            except ValueError:continue
            r=combine(r);suffix=frame+((('G'+str(k),),) if k else ())
            for pivot in ('last','first'):
                yield f'{title}-clifford-frame-{pivot}',p['width'],pauli_individual(r,pivot)+suffix
                yield f'{title}-parity-frame-{pivot}',p['width'],pauli_blocks(compatible_blocks(r),pivot,True)+suffix

    else:
        r=p['rotations']
        yield 'individual-paulis',n,pauli_individual(r)
        for label,rr in [('original',r),('commuted',combine(r))]:
            for pivot in ('last','first'):
                yield f'{label}-individual-{pivot}',n,pauli_individual(rr,pivot)
                for order in (False,True):yield f'{label}-parity-{pivot}-{order}',n,pauli_blocks(compatible_blocks(rr),pivot,order)

def compile_unitary(spec,*,objective=('t','cx','gates','depth','width'),topology=None,bounds=None):
    p=normalize(spec);graph(topology,p['qubits'])
    if not isinstance(objective,(tuple,list)) or not objective or any(x not in METRICS for x in objective) or len(set(objective))!=len(objective):raise ValueError('objective')
    caps={k:MAX_GATES for k in METRICS};caps['width']=MAX_WIDTH
    if bounds is not None:
        if not isinstance(bounds,dict) or any(k not in caps or type(v) is not int or not 0<=v<=caps[k] for k,v in bounds.items()):raise ValueError('bounds')
        caps.update(bounds)
    ledger=[];options=[];baseline=[];seen=set()
    for j,(label,w,g) in enumerate(proposals(p)):
        for variant,gg in [('raw',g),('simplified',simplify(g))]:
            if variant=='simplified':w=max(p['qubits'],max((i+1 for _,*q in gg for i in q),default=0))
            for retain,degree in ([(False,False)] if topology is None else [(False,False),(False,True),(True,False),(True,True)]):
                name=f'{label}-{variant}-{int(retain)}{int(degree)}'
                try:
                    lay=list(range(w));ops=gg
                    if topology is not None:lay,ops=route_native(w,gg,topology,retain=retain,degree_layout=degree)
                    if variant=='simplified':ops=simplify(ops)
                    if w>caps['width'] or len(ops)>MAX_GATES:ledger.append({'label':name,'status':'RESOURCE_BOUND'});continue
                    h=(w,tuple(lay),ops)
                    if h in seen:continue
                    seen.add(h)
                    cert=verify(p,w,ops,lay,topology);res=cert['resources']
                    if any(res[k]>v for k,v in caps.items()):ledger.append({'label':name,'status':'RESOURCE_BOUND','resources':res});continue
                    c={'label':name,'width':w,'gates':ops,'layout':lay,'certificate':cert};options.append(c)
                    if j==0 and variant=='raw':baseline.append(c)
                    ledger.append({'label':name,'status':'CERTIFIED','resources':res,'circuit_sha256':cert['circuit_sha256']})
                except ValueError as exc:ledger.append({'label':name,'status':'REJECTED','reason':str(exc)})
    key=lambda c:tuple(c['certificate']['resources'][m] for m in (*objective,*METRICS))+(c['label'],)
    result={'schema':'axiom.qdc.unitary-receipt/v1','problem':p,'topology':topology,'bounds':caps,'objective':list(objective),'ledger':ledger,'status':'CERTIFIED' if options else 'NO_CERTIFIED_FEASIBLE_CIRCUIT','baseline':min(baseline,key=key) if baseline else None}
    if options:
        result['selected']=min(options,key=key)
        result['pareto']=[{'label':a['label'],'resources':a['certificate']['resources'],'circuit_sha256':a['certificate']['circuit_sha256']} for a in options if not any(all(b['certificate']['resources'][m]<=a['certificate']['resources'][m] for m in METRICS) and any(b['certificate']['resources'][m]<a['certificate']['resources'][m] for m in METRICS) for b in options)]
    return result

def redesign_unitary(source,qubits,**options):
    if not isinstance(source,dict) or set(source)!={'width','gates'}:raise ValueError('source shape')
    return compile_unitary({'schema':'axiom.qdc.unitary/v1','mode':'source','qubits':qubits,**source},**options)

def openqasm3(receipt):
    replay(receipt);s=receipt['selected'];lines=['OPENQASM 3.0;','include "stdgates.inc";',f'qubit[{s["width"]}] q;']
    for op,*q in s['gates']:
        if op.startswith('G'):lines.append(f'gphase({int(op[1])}*pi/4);')
        else:lines.append(f'{op.lower()} '+', '.join(f'q[{i}]' for i in q)+';')
    return '\n'.join(lines)+'\n'

def main():
    import argparse,json
    from pathlib import Path
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('problem',type=Path);a.add_argument('receipt',type=Path);a.add_argument('--qasm',type=Path);a.add_argument('--topology',choices=['line','ring','grid']);a.add_argument('--objective',default='t,cx,gates,depth,width');a.add_argument('--bounds',default='{}');o=a.parse_args()
    r=compile_unitary(json.loads(o.problem.read_text()),topology=o.topology,objective=o.objective.split(','),bounds=json.loads(o.bounds));o.receipt.write_text(json.dumps(r,indent=2)+'\n')
    if r['status']!='CERTIFIED':raise SystemExit(2)
    if o.qasm:o.qasm.write_text(openqasm3(r))
if __name__=='__main__':main()
