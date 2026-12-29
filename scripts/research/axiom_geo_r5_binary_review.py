"""Fresh independently decoded binary replay for R4 -> R5 admission."""
import argparse,json,hashlib,subprocess
from pathlib import Path
from axiom_geo_r52_binary_review import decode
from axiom_geo_chart_schedule import independent_poly
from axiom_geo_r52_refeed import count,full_native_test
def run(source,candidate,row,receipt,depth_tool,seed):
    a=decode(source);b=decode(candidate)
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(source)==row['new_sha256']==receipt['source_sha']
    assert sha(candidate)==receipt['candidate_sha']
    assert independent_poly(a,288)==independent_poly(b,288)
    assert independent_poly(a,288)!=independent_poly(b+[(17,216)],288)
    da,db=(json.loads(subprocess.check_output([str(depth_tool),str(p)],text=True))for p in (source,candidate))
    assert da['reaction_depth']==receipt['source_depth']>=db['reaction_depth']==receipt['candidate_depth']
    A=count(a);B=count(b)
    assert A['ccx']==B['ccx']==594 and B['operations']<A['operations']
    A['cx_equivalent']=A['cx']+3*A['swap'];B['cx_equivalent']=B['cx']+3*B['swap']
    args=(row['normalizer'],row['offset'],row['pairs'],row['node'],seed,1024)
    va=full_native_test(a,*args,binary=source);vb=full_native_test(b,*args,binary=candidate)
    return dict(label=row['label'],source_sha=sha(source),candidate_sha=sha(candidate),before=A,after=B,depth_source=da,depth_candidate=db,native_source=va,native_candidate=vb,exact=True,seed=seed)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('source','candidate','summary','receipt','depth_tool','output'):p.add_argument(x,type=Path)
    p.add_argument('--label',required=True);p.add_argument('--seed',type=int,required=True);a=p.parse_args()
    row=next(x for x in json.loads(a.summary.read_text())['cases']if x['label']==a.label)
    res=run(a.source,a.candidate,row,json.loads(a.receipt.read_text()),a.depth_tool,a.seed)
    a.output.write_text(json.dumps(res,indent=2)+'\n');print({k:v for k,v in res.items()if k not in('depth_source','depth_candidate')})
