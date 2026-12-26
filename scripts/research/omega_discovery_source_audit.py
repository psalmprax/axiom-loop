"""Re-verify selected R10 projective block candidates against actual R4 source."""
import argparse,hashlib,json,sys
from pathlib import Path
from axiom_gtc.omega_tensor_roadmap import alternate_tower_terms
from axiom_gtc.omega_dataflow_frames import compile_shared
from scientia_x.omega_field_isotopy import discover

def run(root,models,base,charts,r8,output):
    sys.path.insert(0,str(root/'r7'))
    from dqi_region_anf import extract
    from affine_bilinear import semantic
    data=json.loads(models.read_text());a=json.loads(base.read_text());b=json.loads(charts.read_text())
    old={x['id']:x for x in json.loads(r8.read_text())['full_rows']};selected={}
    for m,x,y in zip(data,a['rows'],b['rows'],strict=True):
        prev=old[m['start']];assert prev['tensor_key']==x['content']==y['content']
        assert prev['costs']['original']==sum(x['counts']['base_original'].values())+len(m['tail'])
        chart=min(y['counts'],key=lambda k:(sum(y['counts'][k].values()),k))
        new_len=sum(y['counts'][chart].values())+len(m['tail'])
        prev_len=min(prev['costs'].values())
        if new_len<prev_len:selected[m['start']]=(m,chart,prev_len,new_len,y['counts'][chart])
    rows=[]
    for start,end,_,gates in extract(root/'r2'/'dqi-optimized.kmb',[(m['start'],m['end']) for m,_,_,_,_ in selected.values()]):
        r,chart,prev,nops,counts=selected[start];m=r['model'];T=m['tensor'];n=len(T);terms=alternate_tower_terms(discover(T),chart=chart)
        gates2=compile_shared(n,n,terms,policy='original',seed=4813)
        qs=m['a']+m['b']+m['t'];replacement=[(33 if op=='CX' else 49,[qs[j] for j in q]) for op,*q in gates2]+r['tail']
        allq=sorted({q for _,v in gates for q in v}|{q for _,v in replacement for q in v})
        assert set(qs)<=set(allq) and len(replacement)==nops
        assert semantic(gates,allq)==semantic(replacement,allq)
        rows.append({'start':start,'end':end,'chart':chart,'degree':n,'historical_best_ops':prev,'candidate_ops':nops,'saved_ops':prev-nops,'ccx':counts['CCX'],'full_arbitrary_input_anf':True,'phase_free_gate_set':True,'replacement_sha256':hashlib.sha256(json.dumps(replacement,separators=(',',':')).encode()).hexdigest()})
        if len(rows)%20==0:print('actual source blocks',len(rows),flush=True)
    assert len(rows)==len(selected)
    output.write_text(json.dumps({'status':'EXACT_SOURCE_BLOCKS_NOT_SPLICE','regions':len(rows),'saved_ops_vs_r8_local_portfolio':sum(r['saved_ops'] for r in rows),'source_models_sha256':a['input_sha256'],'historical_receipt_sha256':hashlib.sha256(r8.read_bytes()).hexdigest(),'rows':rows},indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('root','models','base','charts','r8','output'):p.add_argument(name,type=Path)
    a=p.parse_args();run(a.root.resolve(),a.models,a.base,a.charts,a.r8,a.output)
