"""Follow-up to null rank-pair result: projective charts on all actual tensors."""
import argparse,hashlib,json,time
from pathlib import Path
from axiom_gtc.omega_tensor_roadmap import alternate_tower_terms
from axiom_gtc.omega_dataflow_frames import compile_shared
from scientia_x.omega_field_isotopy import discover
from apedp_dyn.omega_field_isotopy_certificate import verify_terms
from apedp_dyn.omega_trace_certificate import verify_compiled
from axiom_loop.research.omega_roadmap_controller import policy_replay

def run(models,prior,output):
    raw=models.read_bytes();data=json.loads(raw);old=json.loads(prior.read_text());assert hashlib.sha256(raw).hexdigest()==old['input_sha256'];cache={};out=[];start=time.monotonic()
    for i,(r,p) in enumerate(zip(data,old['rows'],strict=True)):
        T=r['model']['tensor'];n=len(T);h=p['content'];assert r['start']==p['start'] and hashlib.sha256(json.dumps(T,separators=(',',':')).encode()).hexdigest()==h
        if h not in cache:
            c=discover(T);counts={}
            for chart in ('infinity','shifted_infinity'):
                terms=alternate_tower_terms(c,chart=chart);verify_terms(T,terms)
                gates=compile_shared(n,n,terms,policy='original',seed=4813)
                counts[chart]=verify_compiled(T,[1<<i for i in range(n)],gates)['counts']
            extra={k:v['CCX']*100000+v['CX'] for k,v in counts.items()}
            cache[h]={'counts':counts,'costs':{**p['costs'],**extra},'content':h,'group':str(n)}
        out.append({**cache[h],'start':r['start'],'end':r['end']})
        if (i+1)%40==0:print('chart regions',i+1,flush=True)
    train=[r for r in cache.values() if int(r['content'][:8],16)%4!=0];evaluation=[r for r in cache.values() if int(r['content'][:8],16)%4==0]
    output.write_text(json.dumps({'scope':'exact local chart exploration; post-hoc follow-up, not a held-out comparison to prior study','input_sha256':old['input_sha256'],'rows':out,'policy_replay':policy_replay(train,evaluation),'runtime_seconds':time.monotonic()-start},indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('models',type=Path);p.add_argument('prior',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.models,a.prior,a.output)
