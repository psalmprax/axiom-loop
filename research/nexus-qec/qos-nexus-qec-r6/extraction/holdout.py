"""Independent fixed holdout: distance-five candidate(s) and artifact mutation refusal."""
import json
from pathlib import Path
from adapter import baseline_config,evaluate,verify,generate,schedule,noisy,sha
ROOT=Path(__file__).parent
def run():
 rows=[]
 for mode in ('baseline','fused','early','late','both'):
    cfg={'distance':5,'mode':mode};path=ROOT/'holdout'/mode
    r=evaluate(cfg,202701030799,path);assert verify(cfg,202701030799,r,path)
    rows.append(dict(config=cfg,result=r,verified=True));print(mode,r['empirical_error'],r['resources'],flush=True)
    (ROOT/'holdout.json').write_text(json.dumps(rows,indent=2)+'\n')
 cfg=rows[1]['config'];r=rows[1]['result'];path=ROOT/'holdout'/'fused'
 bad=json.loads(json.dumps(r));bad['empirical_error']['fails']+=1
 assert not verify(cfg,202701030799,bad,path)
 bad=json.loads(json.dumps(r));bad['resources']['ticks']-=1
 assert not verify(cfg,202701030799,bad,path)
 bad=json.loads(json.dumps(r));bad['artifacts']['x.stim']='0'*64
 assert not verify(cfg,202701030799,bad,path)
 (ROOT/'negative.json').write_text(json.dumps({'tampered_failures_refused':True,'tampered_resources_refused':True,'tampered_artifact_hash_refused':True},indent=2)+'\n')
if __name__=='__main__':run()
