"""Replay R4 mathematical evidence from published receipts, not timings.
Optional --dqi-source/--lifetimes replays exact actual KMB local transformations.
"""
import argparse,gzip,json
from pathlib import Path
from axiom_loop.research.omega_qdc_r4 import replay_symbolic,replay_portfolio
from apedp_dyn.omega_qdc_trace import mixed_trace_equal
from apedp_dyn.omega_qdc_angle import verify_rz,verify_pauli_rotations
from apedp_dyn.omega_qdc_symbolic import verify_symbolic
from apedp_dyn.omega_qdc_decode import verify_decoder
from apedp_dyn.omega_qdc_fault_execution import scalar,fault_ambiguity
from apedp_dyn.omega_qdc_virtual import verify_virtual
from apedp_dyn.omega_qdc_projection import verify_dependencies
from apedp_dyn.omega_qdc_certificate import digest
from omega_qdc_dirty_lifetime import window
from omega_r9_prune_clean import sha
from omega_qdc4_dqi_virtual import profile

def same(a,b):
    if digest(json.loads(json.dumps(a)))!=digest(json.loads(json.dumps(b))):raise ValueError('replay mismatch')
def read(root,name):
    with gzip.open(root/('qdc-r4-'+name+'.json.gz'),'rt') as f:return json.load(f)
def replay(root):
    count={}
    for x in read(root,'symbolic'):replay_symbolic(x['receipt'])
    count['symbolic']=len(read(root,'symbolic'))
    for x in read(root,'portfolio'):replay_portfolio(x['receipt'])
    count['portfolio']=len(read(root,'portfolio'))
    for x in read(root,'trace'):same(mixed_trace_equal(x['width'],x['source'],x['candidate']),x['certificate'])
    count['trace']=len(read(root,'trace'))
    a=read(root,'angles')
    for x in a['single']:
        s=x['selected'];same(verify_rz(*x['angle'],s['gates']),s['certificate'])
    m=a['multi']
    if m['status']=='CERTIFIED':same(verify_pauli_rotations(m['qubits'],m['rotations'],m['blocks'],m['epsilon_ppb']),m['selected'])
    h=a['multi_high_precision'];same(verify_pauli_rotations(h['qubits'],h['rotations'],h['blocks'],h['epsilon_ppb']),h['selected'])
    count['angles']=len(a['single'])+(len(m['rotations']) if m['status']=='CERTIFIED' else 0)+len(h['rotations'])
    codes=read(root,'codes');c=0
    for x in codes['rows']:
        for a in x['baseline_rows']+x['graph_rows']:
            same(verify_decoder(x['n'],a['checks'],a['lx'],a['lz'],codes['channel_IXZY']),a['certificate']);c+=1
        for arm in ('baseline','graph'):
            a=x[arm];same(verify_decoder(x['n'],a['checks'],a['lx'],a['lz'],codes['channel_IXZY'],exhaustive=True),a['certificate'])
            for ch,cert in zip(codes['controls'],a['controls']):same(verify_decoder(x['n'],a['checks'],a['lx'],a['lz'],ch),cert)
    count['code_orientations']=c
    count['code_selected_exhaustive']=6
    h=read(root,'hardware');faults=0
    for row in h['rows']:
        n=row['n'];g=row['gates'];a=next(x for x in codes['rows'] if x['n']==n)[row['arm']]
        loc=[(j,q,k) for j,(op,*qs) in enumerate(g) if op!='MEASURE' for q in qs for k in (1,2,3)];r=[scalar(n,g,*l) for l in loc];same(r,row['exact_fault_rows']);faults+=len(r)
        same(fault_ambiguity(n,a['checks'],a['lx'],a['lz'],r,True),row['with_ideal_final_syndrome']);same(fault_ambiguity(n,a['checks'],a['lx'],a['lz'],r,False),row['observed_only'])
    count['fault_patterns']=faults
    b=read(root,'rsi');k=0
    for seed in b['rows']:
        for arm in seed['arms'].values():
            for r in arm['rows']+arm['training']:
                s=r['selected'];same(verify_symbolic(r['problem'],s['width'],s['gates']),s['certificate']);k+=1
    count['rsi_selected']=k
    return count
def replay_dqi(root,path,life):
    rows=[(int(q),int(l),int(h),t) for q,l,h,t in map(str.split,life.read_text().splitlines())]
    counts={}
    for name in ('virtual','projection'):
        d=read(root,name)
        if sha(path)!=d['source_sha256'] or sha(life)!=d['lifetimes_sha256']:raise ValueError('DQI source binding')
        for r in d.get('windows',d.get('rows')):
            if r.get('status')=='REJECTED':continue
            lo,hi=r['window'];ev,depth=window(path,lo,hi);w=r['witness'];clean={}
            for q,a,b,t in rows:
                if lo<=a<hi:clean.setdefault(a-lo,[]).append(q)
            if name=='virtual':
                s=r['selected'];starts={int(i):q for i,q in s['starts'].items()}
                if any(q not in clean.get(i,()) for i,qs in starts.items() for q in qs):raise ValueError('unbound clean start')
                proof=verify_virtual(ev,starts,s['proposal'],initial_depth=depth[0]);proof.pop('output');same(proof,s['certificate'])
                same(profile(rows,lo,hi,s['ranges'],w),s['profile'])
            else:
                if r['status']!='EXACT_LOCAL_PROJECTION_REWRITE':continue
                pro={i:{int(q):cs for q,cs in rel.items()} for i,b,e,rel in r['insertions']}
                same(verify_dependencies(ev,clean,pro,depth[0]),r['dependency_proof'])
                aug=[];orig=[];starts={}
                prefix=set(r['prefix_wires']);peak=[v for v,a,b,t in rows if a<=w<b]
                for i,e in enumerate(ev):
                    if i in pro:
                        rel=pro[i]
                        if any(not cs or set(cs)&set(rel) for cs in rel.values()):raise ValueError('dependent controls')
                        first=[(33,(x,q),None,None) for q,cs in rel.items() for x in cs]
                        aug+=first
                        for q,cs in reversed(list(rel.items())):
                            starts.setdefault(len(aug),[]).append(q);aug.extend((33,(x,q),None,None) for x in reversed(cs))
                    orig.append(len(aug))
                    for q in clean.get(i,()):
                        if q in prefix and q in peak and any(v==q and a==i+lo and a<=w<b for v,a,b,t in rows):starts.setdefault(len(aug),[]).append(q)
                    aug.append(e)
                same(starts,{int(i):q for i,q in r['starts'].items()})
                proof=verify_virtual(aug,starts,r['proposal'],initial_depth=depth[0]);proof.pop('output');same(proof,r['relation_certificate'])
                augrows=[]
                for q,a,b,t in rows:
                    if a>=hi or b<=lo:continue
                    l=0 if a<lo else orig[a-lo];h=len(aug) if b>hi else orig[b-lo-1]+1;augrows.append((q,l,h,t))
                for q,a,b in r['proposal']['ranges']:
                    if not any(v==q and l<=a<=b<=h for v,l,h,t in augrows):raise ValueError('projection range escaped')
                same(profile(augrows,0,len(aug),r['proposal']['ranges'],orig[w-lo]),r['projected'])
            counts[name]=counts.get(name,0)+1
    return counts
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('evidence',type=Path);p.add_argument('--dqi-source',type=Path);p.add_argument('--lifetimes',type=Path);a=p.parse_args()
    res=replay(a.evidence)
    if a.dqi_source and a.lifetimes:res['dqi']=replay_dqi(a.evidence,a.dqi_source,a.lifetimes)
    print(json.dumps(res,indent=2))
