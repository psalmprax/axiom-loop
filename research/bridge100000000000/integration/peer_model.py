import structural_model as S
import numpy as np, json, zipfile, gzip, io, hashlib, time
from pathlib import Path
rng=np.random.default_rng(998233871)
def oracle(base,edits):
    # Independent edit semantics: rows converted to Python list and applied descending.
    out=[]
    for b,row in enumerate(base):
        x=list(map(int,row))
        for e in sorted(edits,key=lambda r:r['start'],reverse=True):
            i=e['start'];x[i:i+e['delete']]=list(map(int,e['insert'][b]))
        out.append(x)
    return np.array(out,dtype=np.int64)
def edits_for(base,kind):
    B,L=base.shape; empty=np.empty((B,0),int)
    ins=lambda n:rng.integers(0,27,(B,n))
    # deliberate boundary and repeated-token structural cases
    if kind==0:return [{'start':0,'delete':0,'insert':ins(1)}]
    if kind==1:return [{'start':L,'delete':0,'insert':ins(1)}]
    if kind==2:return [{'start':L-1,'delete':1,'insert':empty}]
    if kind==3:return [{'start':0,'delete':1,'insert':empty}]
    if kind==4:return [{'start':4,'delete':1,'insert':ins(3)}]
    if kind==5:return [{'start':3,'delete':2,'insert':ins(1)}]
    if kind==6:return [{'start':L-1,'delete':1,'insert':ins(2)},{'start':0,'delete':1,'insert':empty}]
    if kind==7:return [{'start':0,'delete':1,'insert':base[:,:1].copy()},{'start':L,'delete':0,'insert':ins(1)}]
    if kind==8:return [{'start':1,'delete':1,'insert':base[:,1:2].copy()},{'start':8,'delete':1,'insert':(base[:,8:9]+1)%27}]
    if kind==9:return [{'start':4,'delete':0,'insert':base[:,4:5].copy()}]
    if kind==10:return [{'start':0,'delete':L-1,'insert':empty}]
    if kind==11:return [{'start':1,'delete':L-1,'insert':empty}]
    if kind==12:return [{'start':0,'delete':L,'insert':ins(1)}]
    if kind==13:return [{'start':L-2,'delete':2,'insert':empty},{'start':L,'delete':0,'insert':ins(1)}]
    if kind==14:return [{'start':L-1,'delete':1,'insert':(base[:,-1:]+1)%27}]
    if kind==15:return [{'start':5,'delete':3,'insert':ins(2)},{'start':2,'delete':2,'insert':ins(3)}]
t=time.perf_counter(); arms=[]
with zipfile.ZipFile(S.ZP) as z:
    text=gzip.decompress(z.read(S.PREFIX+'benchmarks/data/qtoken_alice_normalized.txt.gz'))
    tok=np.array([' abcdefghijklmnopqrstuvwxyz'.index(c) for c in text.decode()],int)
    for seed,sub,recname in ((261226,'qtransformer-sparse','sparse-causal-qtransformer-receipt.json'),(261227,'qtransformer-sparse-second','sparse-causal-qtransformer-second-seed.json')):
        rec=json.loads(z.read(S.PREFIX+'benchmarks/'+recname)); assert S.sha(text)==rec['data']['normalized_sha256']; bound=rec['data']['boundaries']; test=tok[bound[2]:bound[3]]
        for mode in ('hybrid','classical'):
            raw=z.read(S.PREFIX+f'benchmarks/data/{sub}/{mode}-matched-seed{seed}.npz'); assert S.sha(raw)==rec[mode]['matched']['checkpoint']['sha256']
            with np.load(io.BytesIO(raw),allow_pickle=False) as data:w={k:data[k] for k in data.files}
            m=S.Structural(w,mode)
            n=nl=0; mx=ml=0.; negatives=0; valid=0; kinds=[]; stale=[]
            for j in range(64):
                B=1+j%4;L=11+j%12;kind=j%16
                starts=rng.integers(0,len(test)-L,B);base=np.array([test[s:s+L] for s in starts])
                ee=edits_for(base,kind); want=oracle(base,ee);old=m.evaluate(base)
                if (want.shape==base.shape and np.array_equal(want,base)) or want.shape[1]>24:continue
                got=m.atomic_splice(old,ee,old['binding']);fresh=m.evaluate(want)
                assert np.array_equal(got['tokens'],want)
                pref=next((k for k in range(min(L,want.shape[1])) if not np.array_equal(base[:,k],want[:,k])),min(L,want.shape[1]))
                assert pref==got['prefix']
                er=float(np.max(abs(got['logits']-fresh['logits'])));assert er<2e-12
                assert np.array_equal(got['logits'].argmax(-1),fresh['logits'].argmax(-1))
                for a,b in zip(got['layers'],fresh['layers']):
                    for aa,bb in zip(a,b):
                        assert (aa is None)==(bb is None)
                        if aa is not None:
                            assert aa.shape==bb.shape
                            p=float(np.max(abs(aa-bb)));ml=max(ml,p);assert p<2e-12
                assert got['qcount']==(B*((want.shape[1]+3)//4-(pref+3)//4) if mode=='hybrid' else 0)
                assert m.cache_hash(old)==old['binding']; assert m.cache_hash(got)==got['binding']
                valid+=1;n+=B;nl+=want.size*27;mx=max(mx,er);kinds.append(kind)
                # independent subsequent chained splice via returned binding
                if j%8==0 and want.shape[1]>1:
                    ff=[{'start':want.shape[1]-1,'delete':1,'insert':np.empty((B,0),int)}]
                    want2=oracle(want,ff);got2=m.atomic_splice(got,ff,got['binding']);fresh2=m.evaluate(want2)
                    assert np.max(abs(got2['logits']-fresh2['logits']))<2e-12
                    valid+=1;n+=B;nl+=want2.size*27
                if j==0:
                    bad=[('stale_binding',old,ee,'0'*64),('tokens',dict(old,tokens=(base+1)%27),ee,old['binding']),('logits',dict(old,logits=old['logits']+1),ee,old['binding'])]
                    layers=list(old['layers']);k,v,h,q=layers[0];layers[0]=(k+1,v,h,q);bad.append(('KV',dict(old,layers=layers),ee,old['binding']))
                    if mode=='hybrid':
                        layers=list(old['layers']);k,v,h,q=layers[1]; layers[1]=(k,v,h,q+1);bad.append(('quantum_anchor',dict(old,layers=layers),ee,old['binding']))
                    bad.extend([('overlap',old,[{'start':0,'delete':2,'insert':np.empty((B,0),int)},{'start':1,'delete':1,'insert':np.empty((B,0),int)}],old['binding']),('capacity',old,[{'start':0,'delete':0,'insert':np.zeros((B,25),int)}],old['binding']),('no_op',old,[{'start':0,'delete':1,'insert':base[:,:1]}],old['binding'])])
                    for name,cc,ed,bi in bad:
                        try:m.atomic_splice(cc,ed,bi);raise AssertionError(name)
                        except ValueError:negatives+=1;stale.append(name)
                    # Document malformed edit API exception and uint64 promotion issue.
                    defects=[]
                    for label,ed in [('malformed_dict',[{}]),('mixed_uint64',[{'start':L,'delete':0,'insert':np.ones((B,1),dtype=np.uint64)}])]:
                        try:m.atomic_splice(old,ed,old['binding']);result='admitted'
                        except Exception as exc:result=type(exc).__name__+': '+str(exc)
                        defects.append([label,result])
                    # Cache binding does not include execution mode; changing a model mode must not be trusted.
                    oldmode=m.mode;m.mode='classical' if mode=='hybrid' else 'hybrid';same_binding=(m.cache_hash(old)==old['binding']);m.mode=oldmode
                    defects.append(['mode_not_bound',same_binding])
            arms.append(dict(seed=seed,mode=mode,weights_sha256=S.sha(raw),batches=valid,sequences=n,logit_entries=nl,max_logit_error=mx,max_cache_layer_error=ml,distinct_kinds=len(set(kinds)),negative_controls=negatives,negative_names=stale,api_defects=defects))
            print(arms[-1],flush=True)
Path('PEER_MODEL.json').write_text(json.dumps(dict(arms=arms,elapsed=time.perf_counter()-t),indent=2))
