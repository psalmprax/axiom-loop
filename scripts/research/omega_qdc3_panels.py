"""R3 coordinated exploratory panel, no referee/holdout changes."""
import argparse,json,random,time,math
from pathlib import Path
from statistics import median
from collections import Counter
from axiom_loop.research.omega_qdc_scalable import compile_scalable,replay,discover_code,hardware_plan
from apedp_dyn.omega_qdc_scalable import clifford_equal,monomial_equal,inverse,resources
from apedp_dyn.omega_qdc_angle import verify_rz
from scientia_x.omega_qdc_angle import propose_rz
from scientia_x.omega_qdc_scalable import rank,xor_space
from axiom_gtc.omega_qdc_unitary import simplify,native
from omega.omega_qdc_native import route_native

def p(m,**kw):return {'schema':'axiom.qdc.scalable/v1','mode':m,**kw}

def source_cases():
    rng=random.Random(30122026);out=[]
    for i in range(8):
        n=3+i%3;g=[]
        for j in range(24):
            op=rng.choice(['H','S','SDG','T','TDG','X','Z','CX']);q=rng.sample(range(n),2 if op=='CX' else 1);g.append((op,*q))
        out.append(('mixed-native',n,g))
    for i in range(6):
        n=(4,6,12,16,24,32)[i];g=[]
        # Construct active parity groups with disjoint rank-four zero identities,
        # but retain 7 unrelated nonzero terms and a random reversible map.
        for j in range(0,n-3,4):
            for m in range(1,16):
                qs=[j+k for k in range(4) if m>>k&1];t=qs[-1];walk=[('CX',q,t) for q in qs[:-1]];g+=walk+[('T',t)]+walk[::-1]
        for j in range(7):a,b=rng.sample(range(n),2);g += [('CX',a,b),('T',b)]
        out.append(('parity-structured',n,g))
    for n in (4,6,12,16,24,32):
        g=[]
        for _ in range(5*n):
            op=rng.choice(['S','SDG','T','TDG','X','Z','CX','CX','CX']);q=rng.sample(range(n),2 if op=='CX' else 1);g.append((op,*q))
        out.append(('mixed-monomial',n,g))
    for n in (4,6,12,16,24,32):
        g=[]
        for _ in range(3*n):
            op=rng.choice(['H','S','SDG','X','Z','CX']);q=rng.sample(range(n),2 if op=='CX' else 1);g.append((op,*q))
        # A structured color-change motif appended to a genuinely random prefix.
        g += [('H',0),('H',1),('CX',0,1),('H',0),('H',1)]
        out.append(('clifford',n,g))
    return out

def totals(rows,field):return {m:sum(r[field][m] for r in rows) for m in ('t','cx','gates','depth','width')}

def scalable_panel():
    rng=random.Random(72517);rows=[];proofs=[]
    for n in (8,16,32,64,128,256):
        g=[('H',i) for i in range(n)]+[('CX',i,i+1) for i in range(n-1)]+[('S',i) for i in range(0,n,3)]
        target=[('H',n-1),('X',0)];source=g+list(inverse(g))+target;start=time.process_time_ns();proof=clifford_equal(n,source,target);elapsed=time.process_time_ns()-start
        proofs.append({'width':n,'source':source,'target':target,'certificate':proof,'cpu_ns':elapsed})
    for i,(family,n,g) in enumerate(source_cases()):
        r=compile_scalable(p('source',qubits=n,gates=g),steps=96,seed=i);replay(json.loads(json.dumps(r)));b=r['baseline']['resources'];s=r['selected']['resources'];rows.append({'family':family,'case':i,'baseline':b,'selected':s,'receipt':r});print('source',i,n,b['t'],s['t'],b['cx'],s['cx'],flush=True)
    specs=[]
    for n in (8,16,32,64,128):
        for typ in ('sparse','shared'):
            mat=[1<<i for i in range(n)];ph=[]
            # Invertible sparse map assembled from elementary row operations.
            for j in range(n):mat[(j+1)%n]^=mat[j]
            for j in range(0,n-3,4):
                if typ=='shared':ph.extend([[m<<j,1] for m in range(1,16)])
                else:ph.extend([[((1<<j)|(1<<(j+1+k))),rng.choice([1,3,7])] for k in range(3)])
            ph.extend([[1<<i,1] for i in range(0,n,5)])
            r=compile_scalable(p('affine_phase',qubits=n,rows=mat,offset=1,phases=ph,global_phase=3),steps=128,seed=n);replay(json.loads(json.dumps(r)));depth_r=compile_scalable(r['problem'],steps=128,seed=n,bounds={'depth':r['baseline']['resources']['depth']});replay(depth_r);specs.append({'family':typ,'baseline':r['baseline']['resources'],'selected':r['selected']['resources'],'receipt':r,'depth_capped':depth_r['selected']['resources'],'depth_receipt':depth_r});print('affine',typ,n,r['baseline']['resources']['t'],r['selected']['resources']['t'],flush=True)
    for n in (8,16,32,64):
        mat=[1<<i for i in range(n)]
        for j in range(3*n):a,b=rng.sample(range(n),2);mat[b]^=mat[a]
        ph=[[rng.randrange(1,1<<n),rng.choice((1,2,3,7))] for j in range(n)]
        r=compile_scalable(p('affine_phase',qubits=n,rows=mat,offset=1,phases=ph,global_phase=3),steps=128,seed=n);replay(r);depth_r=compile_scalable(r['problem'],steps=128,seed=n,bounds={'depth':r['baseline']['resources']['depth']});replay(depth_r);specs.append({'family':'unstructured','baseline':r['baseline']['resources'],'selected':r['selected']['resources'],'receipt':r,'depth_capped':depth_r['selected']['resources'],'depth_receipt':depth_r})
    def summarize(rs):return {'cases':len(rs),'baseline':totals(rs,'baseline'),'selected':totals(rs,'selected'),'t_improved':sum(r['selected']['t']<r['baseline']['t'] for r in rs),'cx_improved':sum(r['selected']['cx']<r['baseline']['cx'] for r in rs),'cx_regressed':sum(r['selected']['cx']>r['baseline']['cx'] for r in rs)}
    return {'scalable_certificates':proofs,'source':rows,'affine':specs,'summary':{'source':summarize(rows),'affine':summarize(specs),'source_family':{f:summarize([r for r in rows if r['family']==f]) for f in sorted(set(r['family'] for r in rows))},'affine_family':{f:summarize([r for r in specs if r['family']==f]) for f in ('sparse','shared','unstructured')},'affine_depth_capped':totals(specs,'depth_capped')}}

def other_panel():
    angle=[]
    for num,den in [(1,7),(2,9),(-3,11),(1,3),(5,13),(-4,17),(7,19),(11,23)]:
        arms=[]
        for depth in (5,7,8):
            rr=propose_rz(num,den,depth);candidates=[]
            for _,g in rr['proposals']:
                g=simplify(g);proof=verify_rz(num,den,g);candidates.append({'gates':g,'certificate':proof})
            s=min(candidates,key=lambda x:(x['certificate']['error_upper_ppb'],x['certificate']['t_count']));arms.append({'depth':depth,'library_size':rr['library_size'],'selected':s})
        angle.append({'angle':[num,den],'arms':arms});print('angle',num,den,arms[-1]['selected']['certificate']['error_upper_ppb'],flush=True)
    codes=[]
    for n in (5,6,7):
        c=discover_code(n,seed=182+n,budget=4096);codes.append(c);print('code',n,c['certified'],c['selected']['certificate']['distance'] if c['selected'] else None,flush=True)
    inst=[]
    for i in range(12):
        data=4+i%4;count=1+i%3;g=[]
        for j in range(count):
            a=j%data;b=(j+1)%data;t=data+j;k=100+j;g.extend([('CCX',a,b,t),('CX',(b+1)%data,t),('HMR',t,k),('IF',k,'Z',(b+1)%data),('IF',k,'CZ',a,b)])
        r=compile_scalable(p('instrument',data=data,width=data+count,gates=g,random_capability=True));replay(json.loads(json.dumps(r)));inst.append(r)
    n=8;g=[]
    for i in range(1,16):
        q=[j for j in range(4) if i>>j&1];t=q[-1];walk=[('CX',j,t) for j in q[:-1]];g+=walk+[('T',t)]+walk[::-1]
    for i in range(n-1):g.extend([('CX',i,i+1),('T',i+1)])
    r=compile_scalable(p('source',qubits=n,gates=g),steps=128);replay(r);hardware=[]
    for kind in ('line','ring'):
        edges=[(i,i+1) for i in range(n-1)]+([(0,n-1)] if kind=='ring' else [])
        for factories in (1,2,4):
            profile={'edges':edges,'durations':{'H':1,'S':1,'SDG':1,'X':1,'Z':1,'CX':2,'T':3,'TDG':3},'factories':factories,'factory_period':4,'factory_location_cost':20,'factory_patches':10,'physical_error_ppm':1000,'threshold_ppm':10000,'risk_ppb':100000,'max_distance':31}
            pair={}
            for label,gg in [('baseline',g),('optimized',r['selected']['gates'])]:
                lay,ops=route_native(n,native(gg),kind,retain=False,degree_layout=False);assert lay==list(range(n));proof=monomial_equal(n,g,ops);h=hardware_plan(n,ops,profile);pair[label]={'equivalence':proof,'plan':h}
            hardware.append({'graph':kind,'factories':factories,'pair':pair})
    return {'angles':angle,'codes':codes,'instruments':inst,'hardware':hardware,'summary':{'angles':len(angle),'angle_errors_ppb':[r['arms'][-1]['selected']['certificate']['error_upper_ppb'] for r in angle],'codes':[{k:c[k] for k in ('status','trials','distinct','certified','rejected')}|{'n':n,'best':c['selected']['certificate'] if c['selected'] else None} for n,c in zip((5,6,7),codes)],'instrument_cases':len(inst),'instrument_widths':[sum(x['baseline']['width'] for x in inst),sum(x['selected']['width'] for x in inst)],'hardware_pairs':len(hardware)}}

def external_panel():
    import qiskit,pytket,pyzx
    from axiom_loop.research.omega_qdc_external import run_backend
    rows=[]
    for i,(family,n,g) in enumerate(source_cases()):
        # Same exact source, width, discrete native basis, objective. Whole ZX
        # compared separately and also usable as an optional admitted proposer.
        start=time.process_time_ns();r=compile_scalable(p('source',qubits=n,gates=g),steps=96,seed=i);elapsed=time.process_time_ns()-start;replay(r)
        backends={k:run_backend(n,g,k) for k in ('qiskit','tket','pyzx')}
        local=simplify(native(g));from axiom_loop.research.omega_qdc_external import check
        local,local_proof=check(n,g,local)
        row={'case':i,'family':family,'width':n,'source':g,'local':resources(n,local),'local_proof':local_proof,'internal':r,'internal_cpu_ns':elapsed,'backends':backends};rows.append(row)
        print('external',i,family,n,'internal',r['selected']['resources']['t'],r['selected']['resources']['cx'],[(k,(v['selected']['resources']['t'],v['selected']['resources']['cx']) if v['selected'] else 'unverified') for k,v in backends.items()],flush=True)
    def result(k):
        rs=[x for x in rows if x['backends'][k]['selected']];a=[x['internal']['selected']['resources'] for x in rs];b=[x['backends'][k]['selected']['resources'] for x in rs]
        key=lambda r:tuple(r[v] for v in ('t','cx','gates','depth'))
        return {'paired':len(rs),'unverified':len(rows)-len(rs),'internal':{m:sum(r[m] for r in a) for m in ('t','cx','gates','depth')},'external':{m:sum(r[m] for r in b) for m in ('t','cx','gates','depth')},'internal_wins':sum(key(x)<key(y) for x,y in zip(a,b)),'internal_losses':sum(key(x)>key(y) for x,y in zip(a,b)),'ties':sum(key(x)==key(y) for x,y in zip(a,b)),'attempt_status':dict(Counter(a['status'] for r in rows for a in r['backends'][k]['attempts']))}
    common=[r for r in rows if all(v['selected'] for v in r['backends'].values())]
    return {'versions':{'qiskit':qiskit.__version__,'tket':pytket.__version__,'pyzx':pyzx.__version__},'rows':rows,'summary':{'cases':len(rows),'paired':{k:result(k) for k in ('qiskit','tket','pyzx')},'common_count':len(common),'common_totals':{k:{m:sum((r['internal']['selected'] if k=='internal' else r['backends'][k]['selected'])['resources'][m] for r in common) for m in ('t','cx','gates','depth')} for k in ('internal','qiskit','tket','pyzx')}}}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('mode',choices=['scalable','other','external']);a.add_argument('out',type=Path);o=a.parse_args();r={'scalable':scalable_panel,'other':other_panel,'external':external_panel}[o.mode]();o.out.write_text(json.dumps(r,separators=(',',':'))+'\n');print(json.dumps(r['summary'],indent=2))
