"""AXIOM-QDC experimental proof-producing, problem-first compiler.

An external verifier decides correctness; only certified circuits participate
in resource selection. No existing runtime or competition route is changed.
"""
from pathlib import Path
import json
from apedp_dyn.omega_qdc_certificate import (digest,verify_boolean,verify_bilinear,
    verify_topology,resources,extract_boolean,verify_receipt)
from apedp_dyn.omega_xag_certificate import verify as verify_network
from axiom_gtc.omega_qdc_lower import lower_anf,lower_quadratic,lower_xag,lower_dirty_anf
from axiom_gtc.omega_dataflow_frames import compile_shared,compile_bilinear_phase
from axiom_gtc.omega_tensor_roadmap import alternate_tower_terms
from axiom_gtc.omega_actual_tower import recover_terms
from scientia_x.omega_qdc_discover import propose,algebraic_network,sparse_output_frame,anf_from_table
from scientia_x.omega_field_isotopy import discover
from omega.omega_qdc_topology import edges_for,placements,route

SCHEMA='axiom.qdc.problem/v1'
METRICS=('toffoli_like','width','depth','gates','two_wire','swap','toffoli_depth')

def _int(v,name,lo,hi):
    if type(v) is not int or not lo<=v<=hi:raise ValueError(name)
    return v

def normalize(spec):
    if not isinstance(spec,dict) or spec.get('schema')!=SCHEMA:raise ValueError('problem schema')
    mode=spec.get('mode')
    if mode in ('xor','phase'):
        if set(spec)!={'schema','mode','inputs','tables'}:raise ValueError('Boolean contract fields')
        n=_int(spec['inputs'],'inputs',1,12);ts=spec['tables']
        if not isinstance(ts,(list,tuple)) or not 1<=len(ts)<=16 or mode=='phase' and len(ts)!=1:raise ValueError('table count')
        tables=[]
        for t in ts:
            if isinstance(t,str):
                if not t.startswith('0x') or len(t)>2+((1<<n)+3)//4:raise ValueError('table hex')
                t=int(t,16)
            tables.append(_int(t,'table',0,(1<<(1<<n))-1))
        return {'schema':SCHEMA,'mode':mode,'inputs':n,'tables':tables}
    if mode in ('bilinear','bilinear_phase'):
        if set(spec)!={'schema','mode','tensor','rows'}:raise ValueError('bilinear contract fields')
        T=spec['tensor']
        if not isinstance(T,(list,tuple)):raise ValueError('tensor')
        n=_int(len(T),'degree',1,24)
        if any(not isinstance(r,(list,tuple)) or len(r)!=n for r in T):raise ValueError('tensor shape')
        T=[[_int(x,'tensor entry',0,(1<<n)-1) for x in r] for r in T]
        rows=spec['rows']
        if not isinstance(rows,(list,tuple)) or not 1<=len(rows)<=n or mode=='bilinear_phase' and len(rows)!=1:raise ValueError('rows')
        return {'schema':SCHEMA,'mode':mode,'tensor':T,'rows':[_int(x,'projection',1,(1<<n)-1) for x in rows]}
    raise ValueError('mode')

def _boolean_proposals(p,orders,seed):
    n=p['inputs'];ts=p['tables'];phase=p['mode']=='phase';polys=tuple(anf_from_table(n,t) for t in ts)
    for label,shared in [('direct-anf',False),('shared-anf',True)]:
        try:yield label,lower_anf(n,polys,phase=phase,shared=shared)
        except ValueError as e:yield label,{'error':str(e)}
    d=propose(ts,n,orders=orders,seed=seed)
    try:yield 'borrowed-bit-anf',lower_dirty_anf(n,polys,phase=phase)
    except ValueError as e:yield 'borrowed-bit-anf',{'error':str(e)}
    if d['max_degree']<=2:
        for pivot in range(2):
            for joint in (False,True):
                label=f'quadratic-{"joint" if joint else "rank"}-{pivot}'
                try:yield label,lower_quadratic(n,polys,phase=phase,joint=joint,pivot=pivot)
                except (ValueError,ArithmeticError) as e:yield label,{'error':str(e)}
    nets=list(enumerate(d['networks']))
    for policy in ('frequency','balanced'):
        try:nets.append((policy,algebraic_network(n,polys,prefer=policy)))
        except ValueError as e:yield 'factor-'+policy,{'error':str(e)}
    for j,c in nets:
        try:verify_network(n,ts,c)
        except ValueError as e:yield f'xag-{j}',{'error':str(e)};continue
        for group in sorted({1,len(ts),min(2,len(ts))}):
            label=f'xag-{j}-group-{group}'
            try:yield label,lower_xag(n,c,phase=phase,group_size=group)
            except ValueError as e:yield label,{'error':str(e)}
    if not phase and len(ts)>1:
        f=sparse_output_frame(n,ts)
        if f['steps']:
            frame=tuple(('CX',n+i,n+j) for i,j in f['steps'])
            d2=propose(f['tables'],n,orders=min(2,orders),seed=seed)
            options=[('anf',lower_anf(n,d2['polynomials']))]
            if d2['max_degree']<=2:
                options.append(('quadratic',lower_quadratic(n,d2['polynomials'])))
            for policy in ('frequency','balanced'):
                c=algebraic_network(n,d2['polynomials'],prefer=policy)
                verify_network(n,f['tables'],c)
                options.append((policy,lower_xag(n,c,group_size=len(ts))))
            for name,c in options:
                yield 'output-frame-'+name,{**c,'gates':frame+c['gates']+frame[::-1]}

def _project(z,rows):return sum(((z&r).bit_count()&1)<<i for i,r in enumerate(rows))
def _bilinear_proposals(p,seed):
    T=p['tensor'];n=len(T);rows=p['rows'];phase=p['mode']=='bilinear_phase';k=len(rows);w=2*n+(0 if phase else k)
    direct=[]
    for i,r in enumerate(T):
        for j,z in enumerate(r):
            v=_project(z,rows)
            if phase:
                if v:direct.append(('CZ',i,n+j))
            else:
                direct.extend(('CCX',i,n+j,2*n+h) for h in range(k) if v>>h&1)
    yield 'direct-bilinear',{'width':w,'scratch':0,'gates':tuple(direct)}
    if phase:
        try:yield 'bilinear-phase-frame',{'width':w,'scratch':0,'gates':compile_bilinear_phase(T,rows[0])}
        except ValueError as e:yield 'bilinear-phase-frame',{'error':str(e)}
        return
    terms=[(1<<i,1<<j,_project(z,rows)) for i,r in enumerate(T) for j,z in enumerate(r) if _project(z,rows)]
    if terms:
        for policy in ('original','greedy'):
            yield 'basis-frame-'+policy,{'width':w,'scratch':0,'gates':compile_shared(n,k,terms,policy=policy,seed=seed)}
    if n not in (12,24):return
    try:c=discover(T)
    except (ValueError,ArithmeticError) as e:yield 'field-isotopy',{'error':str(e)};return
    for chart in ('incumbent','infinity','shifted_infinity'):
        try:
            t=recover_terms(c) if chart=='incumbent' else alternate_tower_terms(c,chart=chart)
            t=[(a,b,_project(z,rows)) for a,b,z in t if _project(z,rows)]
            if not t:raise ValueError('empty field projection')
            for policy in ('original','greedy','near','reverse'):
                label=f'field-{chart}-{policy}'
                yield label,{'width':w,'scratch':0,'gates':compile_shared(n,k,t,policy=policy,seed=seed)}
        except (ValueError,ArithmeticError) as e:yield 'field-'+chart,{'error':str(e)}

def compile_problem(spec,*,objective=('toffoli_like','width','gates','depth'),
                    max_width=128,max_toffoli=200000,max_depth=200000,
                    topology=None,orders=6,seed=0,source=None):
    """Compile without a source circuit. Optional source is reverified, never trusted.
    All candidates use the same requested contract; graph routing is explicit.
    """
    p=normalize(spec);phase=p['mode'] in ('phase','bilinear_phase')
    for v,l,h in ((max_width,1,128),(max_toffoli,0,200000),(max_depth,0,200000),(orders,1,32)):
        _int(v,'compile bound',l,h)
    _int(seed,'seed',0,2**32-1)
    if not isinstance(objective,(tuple,list)) or not objective or any(x not in METRICS for x in objective) or len(set(objective))!=len(objective):raise ValueError('objective')
    if topology not in (None,'line','ring','grid'):raise ValueError('topology')
    boolean=p['mode'] in ('xor','phase')
    def check(width,gates):
        return verify_boolean(p['inputs'],p['tables'],phase,width,gates) if boolean else verify_bilinear(p['tensor'],p['rows'],phase,width,gates)
    candidates=[];ledger=[];seen=set();baseline=None;baseline_options=[]
    def add(label,c):
        nonlocal baseline
        if 'error' in c:
            ledger.append({'label':label,'status':'UNSUPPORTED','reason':c['error']});return
        w=c['width'];g=c['gates']
        if w>128:
            ledger.append({'label':label,'status':'RESOURCE_BOUND','reason':'width exceeds verifier bound','width':w});return
        try:cert=check(w,g)
        except (ValueError,ArithmeticError) as e:
            ledger.append({'label':label,'status':'REJECTED_EXACT','reason':str(e)});return
        logical={'label':label,'width':w,'gates':g,'layout':list(range(w)),'certificate':cert,'resources':cert['resources']}
        if baseline is None:baseline=logical
        if w>max_width:
            ledger.append({'label':label,'status':'RESOURCE_BOUND','resources':cert['resources']});return
        layouts=[(None,False)] if topology is None else [(l,retain) for l in placements(w,g,edges_for(topology,w)) for retain in (False,True)]
        for j,(layout,retain) in enumerate(layouts):
            try:
                if layout is None:result=logical
                else:
                    edges=edges_for(topology,w);r=route(w,g,edges,layout,retain=retain)
                    unrouted=verify_topology(w,r,edges,layout);proof=check(w,unrouted)
                    result={'label':label+f'-layout-{j}', 'routing':'retained-layout' if retain else 'swap-back','width':w,'gates':r,'layout':list(layout),
                            'certificate':proof,'resources':resources(w,r),'graph_edges':edges,'logical_resources':cert['resources']}
                res=result['resources']
                if res['toffoli_like']>max_toffoli or res['depth']>max_depth:
                    ledger.append({'label':result['label'],'status':'RESOURCE_BOUND','resources':res});continue
                if logical['label']==baseline['label']:baseline_options.append(result)
                h=digest([w,result['layout'],result['gates']])
                if h in seen:
                    ledger.append({'label':result['label'],'status':'EXACT_DUPLICATE','resources':res,'circuit_sha256':h});continue
                seen.add(h);result['circuit_sha256']=h;candidates.append(result)
                ledger.append({'label':result['label'],'status':'CERTIFIED','resources':res,'circuit_sha256':h,'routing':result.get('routing')})
            except (ValueError,ArithmeticError) as e:ledger.append({'label':label,'status':'ROUTE_REJECTED','reason':str(e)})
    if source is not None:
        if not isinstance(source,dict) or set(source)!={'width','gates'}:raise ValueError('source circuit contract')
        check(source['width'],source['gates']);add('source-incumbent',source)
    try:
        for label,c in (_boolean_proposals(p,orders,seed) if boolean else _bilinear_proposals(p,seed)):add(label,c)
    except (ValueError,ArithmeticError,RecursionError) as e:
        ledger.append({'label':'remaining-portfolio','status':'SEARCH_TRUNCATED','reason':str(e)})
    key=lambda c:tuple(c['resources'][m] for m in objective)+tuple(c['resources'][m] for m in METRICS)+(c['label'],)
    result={'schema':'axiom.qdc.receipt/v1','problem_sha256':digest(p),'problem':p,'objective':list(objective),
            'bounds':{'width':max_width,'toffoli_like':max_toffoli,'depth':max_depth},'topology':topology,
            'status':'CERTIFIED' if candidates else 'NO_CERTIFIED_FEASIBLE_CIRCUIT','ledger':ledger,'baseline':baseline,
            'feasible_baseline':min(baseline_options,key=key) if baseline_options else None}
    if candidates:
        pf=[]
        for a in candidates:
            vals=tuple(a['resources'][m] for m in METRICS)
            if not any(all(b['resources'][m]<=v for m,v in zip(METRICS,vals)) and any(b['resources'][m]<v for m,v in zip(METRICS,vals)) for b in candidates):
                pf.append({'label':a['label'],'resources':a['resources'],'circuit_sha256':a['circuit_sha256']})
        result['selected']=min(candidates,key=key);result['pareto']=pf
    return result

def redesign_circuit(source,*,inputs,outputs=1,phase=False,**options):
    if not isinstance(source,dict) or set(source)!={'width','gates'}:raise ValueError('source circuit contract')
    tables=extract_boolean(inputs,outputs,phase,source['width'],source['gates'])
    return compile_problem({'schema':SCHEMA,'mode':'phase' if phase else 'xor','inputs':inputs,'tables':tables},source=source,**options)

def openqasm3(c):
    """Export signed monomial gates; CCZ uses H/CCX/H and NEG is global phase.
    Layout and clean-scratch preconditions remain in the companion receipt.
    """
    from apedp_dyn.omega_qdc_certificate import validate_gates
    w=c['width'];g=validate_gates(w,c['gates']);lines=['OPENQASM 3.0;','include "stdgates.inc";',f'qubit[{w}] q;']
    for op,*q in g:
        s=', '.join(f'q[{i}]' for i in q)
        if op=='NEG':lines.append('gphase(pi);')
        elif op=='CCZ':lines.extend([f'h q[{q[2]}];',f'ccx {s};',f'h q[{q[2]}];'])
        else:lines.append(f'{op.lower()} {s};')
    return '\n'.join(lines)+'\n'

def main():
    import argparse
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('problem',type=Path);a.add_argument('receipt',type=Path)
    a.add_argument('--qasm',type=Path);a.add_argument('--topology',choices=['line','ring','grid']);a.add_argument('--max-width',type=int,default=128)
    a.add_argument('--max-toffoli',type=int,default=200000);a.add_argument('--max-depth',type=int,default=200000);a.add_argument('--objective',default='toffoli_like,width,gates,depth');a.add_argument('--source',type=Path);a.add_argument('--orders',type=int,default=6)
    p=a.parse_args();r=compile_problem(json.loads(p.problem.read_text()),objective=p.objective.split(','),topology=p.topology,max_width=p.max_width,max_toffoli=p.max_toffoli,max_depth=p.max_depth,orders=p.orders,source=json.loads(p.source.read_text()) if p.source else None)
    if r['status']=='CERTIFIED':r['replay']=verify_receipt(r)
    p.receipt.write_text(json.dumps(r,indent=2)+'\n')
    if r['status']!='CERTIFIED':raise SystemExit(2)
    if p.qasm:p.qasm.write_text(openqasm3(r['selected']))
if __name__=='__main__':main()


def compile_architecture(spec,**options):
    """Versioned dispatch; the original reversible compiler remains unchanged."""
    if not isinstance(spec,dict):raise ValueError('problem specification')
    if spec.get('schema')=='axiom.qdc.unitary/v1':
        from .omega_qdc_unitary import compile_unitary
        return compile_unitary(spec,**options)
    if spec.get('schema')=='axiom.qdc.symbolic/v1':
        from .omega_qdc_r4 import symbolic_compile
        return symbolic_compile(spec,**options)
    if spec.get('schema')=='axiom.qdc.scalable/v1' and options.pop('portfolio',False):
        from .omega_qdc_r4 import compile_portfolio
        return compile_portfolio(spec,**options)
    if spec.get('schema')=='axiom.qdc.scalable/v1':
        from .omega_qdc_scalable import compile_scalable
        return compile_scalable(spec,**options)
    if spec.get('schema')==SCHEMA:return compile_problem(spec,**options)
    raise ValueError('unknown architecture schema')


def export_architecture(receipt):
    if receipt.get('schema') in ('axiom.qdc.symbolic-receipt/v1','axiom.qdc.portfolio/v1'):
        from .omega_qdc_r4 import replay_symbolic,replay_portfolio
        s=receipt['selected']
        if receipt['schema']=='axiom.qdc.symbolic-receipt/v1':replay_symbolic(receipt);w=s['width']
        else:replay_portfolio(receipt);w=receipt['problem']['qubits']
        lines=['OPENQASM 3.0;','include "stdgates.inc";',f'qubit[{w}] q;']
        for op,*qq in s['gates']:
            if op.startswith('G'):lines.append(f'gphase({int(op[1])}*pi/4);')
            else:lines.append(f'{op.lower()} '+', '.join(f'q[{i}]' for i in qq)+';')
        return '\n'.join(lines)+'\n'
    if receipt.get('schema')=='axiom.qdc.unitary-receipt/v1':
        from .omega_qdc_unitary import openqasm3 as export_unitary
        return export_unitary(receipt)
    if receipt.get('schema')=='axiom.qdc.scalable-receipt/v1':
        from .omega_qdc_scalable import export_qasm
        return export_qasm(receipt)
    verify_receipt(receipt)
    return openqasm3(receipt['selected'])
