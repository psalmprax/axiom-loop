"""Independent actual fresh correlated joint candidate and baseline replay."""
from geometry_check import *
def main():
 d=ROOT/'qos-nexus-qec-r6/optimizer/work/joint';p=d/'receipt.json';r=json.loads(p.read_bytes());req(r['state']=='admitted','joint admission')
 rows=[]
 for j in r['jobs']:
    if j['seed']!=202701039901:continue
    z=json.loads(j['result']);f=d/j['output']/'joint.json';req(sha(f)==z['artifacts']['joint.json'],'source artifact');a=json.loads(f.read_text());cfg=a['config'];req(cfg['decoder']=='correlated','actual admitted correlated')
    result=[];g=Geometry(10,1,3)if cfg['geometry']=='twisted'else None;blocks=1 if g else 2
    if g:verify_geometry(g.certificate())
    for i,row in enumerate(a['rows']):
      b=row['basis'];prob=float(row['p']);src=g.circuit(b,8)if g else native(stim.Circuit.generated('surface_code:rotated_memory_'+b,distance=3,rounds=8).flattened(),8)
      c,counts=noisify(src,prob);req(hashlib.sha256(str(c).encode()).hexdigest()==row['circuit_sha256'],'source circuit')
      dem=c.detector_error_model(decompose_errors=True);req(len(dem.shortest_graphlike_error(ignore_ungraphlike_errors=False))==row['graphlike_distance'],'distance')
      m=pymatching.Matching.from_detector_error_model(dem,enable_correlations=True);pred=np.zeros(row['shots'],np.uint8);obs=np.zeros(row['shots'],np.uint8)
      for k,t in enumerate(row['transcripts']):
        s,o=c.compile_detector_sampler(seed=t['seed']).sample(row['shots'],separate_observables=True,bit_packed=True)
        pr=m.decode_batch(s,bit_packed_shots=True,bit_packed_predictions=True,enable_correlations=True)[:,0]
        he=lambda x:hashlib.sha256(x.tobytes()).hexdigest()
        req(he(s)==t['syndromes_sha256']and he(o)==t['observables_sha256'],'actual sample raw')
        pred|=pr<<k;obs|=o[:,0]<<k
      req(len(row['transcripts'])==blocks,'block count')
      fail=int(np.count_nonzero(pred^obs));req(fail==row['errors']['correlated']and hashlib.sha256(pred.tobytes()).hexdigest()==row['prediction_sha256']['correlated'],'actual joint prediction')
      result.append(dict(basis=b,p=row['p'],shots=row['shots'],failures=fail,actual_block_samples=blocks*row['shots']))
    req(z['empirical_error']=={'fails':sum(x['failures']for x in result),'shots':sum(x['shots']for x in result)},'aggregate counts')
    rows.append(dict(config=cfg,seed=j['seed'],artifact_sha256=sha(f),rows=result,actual_block_samples=sum(x['actual_block_samples']for x in result)))
 req(len(rows)==2,'fresh holdout pair')
 out=dict(passed=True,producer_checkpoint_receipt_sha256=sha(p),rows=rows,actual_block_samples_replayed=sum(x['actual_block_samples']for x in rows),scope='Actual fresh baseline and admitted correlated geometry joint optimizer; independent source reconstruction and same-seed correlated decoder software samples. Order3 posterior alternatives not independently replayed in this receipt.')
 (HERE/'joint-replay-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':main()
