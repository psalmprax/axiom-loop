"""Joint circuit, graph routing, factory-count, and model-distance comparison.
All routed variants checked independently on actual restored logical layout.
Abstract surface-code model only; no hardware execution claim.
"""
import argparse,json
from pathlib import Path
from axiom_loop.research.omega_qdc_scalable import compile_scalable,hardware_plan
from apedp_dyn.omega_qdc_scalable import monomial_equal,resources
from axiom_gtc.omega_qdc_scalable import gadget_windows
from scientia_x.omega_qdc_scalable import reed_muller_reduce
from omega.omega_qdc_native import route_native

def study():
    n=8;g=[]
    for i in range(1,16):
        q=[j for j in range(4) if i>>j&1];t=q[-1];walk=[('CX',j,t) for j in q[:-1]];g+=walk+[('T',t)]+walk[::-1]
    for i in range(n-1):g.extend([('CX',i,i+1),('T',i+1)])
    p={'schema':'axiom.qdc.scalable/v1','mode':'source','qubits':n,'gates':g};designs=[('source',tuple(g))]
    for obj in [('t','cx','gates','depth'),('cx','t','depth','gates'),('depth','t','cx','gates')]:
        r=compile_scalable(p,objective=obj,steps=128);designs.append(('-'.join(obj),r['selected']['gates']))
    local=gadget_windows(n,g,lambda t:reed_muller_reduce(t,n,policy='coordinate',steps=128)[0]);designs.append(('local-parity-window',local));proof=monomial_equal(n,g,local)
    results=[]
    for kind in ('line','ring'):
        edges=[(i,i+1) for i in range(n-1)]+([(0,n-1)] if kind=='ring' else [])
        routed=[]
        for label,gg in designs:
            for retain in (False,True):
                for degree in (False,True):
                    layout,ops=route_native(n,gg,kind,retain=retain,degree_layout=degree);inv={v:u for u,v in enumerate(layout)};logical=[(op,*(inv[q] for q in qq)) for op,*qq in ops];cert=monomial_equal(n,g,logical);routed.append({'design':label,'layout':layout,'retain':retain,'degree':degree,'gates':ops,'logical_proof':cert,'resources':resources(n,ops)})
        for f in (1,2,4):
            profile={'edges':edges,'durations':{'H':1,'S':1,'SDG':1,'X':1,'Z':1,'CX':2,'T':3,'TDG':3},'factories':f,'factory_period':4,'factory_location_cost':20,'factory_patches':10,'physical_error_ppm':1000,'threshold_ppm':10000,'risk_ppb':100000,'max_distance':31}
            choices=[]
            for candidate in routed:
                h=hardware_plan(n,candidate['gates'],profile);choices.append({**candidate,'plan':h})
            key=lambda r:r['plan']['certificate']['model'].get('space_time_proxy',float('inf'))
            baseline=min([r for r in choices if r['design']=='source'],key=key);selected=min(choices,key=key)
            print(kind,f,baseline['plan']['certificate']['model']['space_time_proxy'],selected['plan']['certificate']['model']['space_time_proxy'],selected['design'],flush=True)
            results.append({'graph':kind,'factories':f,'baseline':baseline,'selected':selected,'ledger':[{'design':r['design'],'retain':r['retain'],'degree':r['degree'],'resources':r['resources'],'model':r['plan']['certificate']['model']} for r in choices]})
    return {'source':g,'width':n,'local_gadget_proof':proof,'designs':[{'label':k,'gates':v,'resources':resources(n,v)} for k,v in designs],'pairs':results}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();a.out.write_text(json.dumps(study(),separators=(',',':'))+'\n')
