"""Fresh model inference after atomic variable-length causal token splices.
Exact numeric comparison against complete fresh prior NumPy model; frozen weights.
"""
import numpy as np
import sys,zipfile,io,gzip,json,hashlib,time,random
from pathlib import Path
P=Path(__file__).parent
sys.path.insert(0,str(P.parents[1]/'bridge100000000/integration'))
from model_inference import Model,runpartition,sha,PREFIX
ZP=P.parents[1]/'restore100b/AXIOM-HYBRID-COMPILER-LLM-R11-verified-checkpoint.zip'
def need(x,msg):
 if not x:raise ValueError(msg)
def splice_tokens(old,edits):
 """Edits use original sequence positions; no overlapping/dependent edits."""
 B,T=old.shape;need(type(edits)is list and len(edits)>0,'empty edit batch')
 need(all(type(z)is dict and set(z)=={'start','delete','insert'} and type(z['start'])is int and type(z['delete'])is int for z in edits),'malformed edit schema')
 need(np.issubdtype(old.dtype,np.integer) and np.all((0<=old)&(old<27)),'invalid baseline tokens');old=old.astype(np.int64,copy=False)
 e=sorted(edits,key=lambda r:r['start']);parts=[];cur=0;laststart=-1
 for z in e:
  need(type(z)is dict and set(z)=={'start','delete','insert'},'invalid edit')
  f,d,a=z['start'],z['delete'],z['insert'];need(type(f)is int and type(d)is int and 0<=f<=T and 0<=d<=T-f and f>=cur and f!=laststart,'invalid/dependent overlap')
  need(isinstance(a,np.ndarray)and a.ndim==2 and a.shape[0]==B and np.issubdtype(a.dtype,np.integer)and np.all((0<=a)&(a<27)),'invalid insertion')
  need(d>0 or a.shape[1]>0,'empty individual edit')
  parts.append(old[:,cur:f]);parts.append(a.astype(np.int64,copy=False));cur=f+d;laststart=f
 parts.append(old[:,cur:]);new=np.concatenate(parts,axis=1)
 need(1<=new.shape[1]<=24,'context capacity or empty result')
 need(old.shape!=new.shape or not np.array_equal(old,new),'no semantic change')
 return new
class Structural(Model):
 @property
 def mode(self):return self._mode
 @mode.setter
 def mode(self,v):
  need(not hasattr(self,'_mode') and v in ('hybrid','classical'),'frozen execution mode');self._mode=v
 def cache_hash(self,c):return sha(('sparse-causal-8q-v1:'+self.mode+':'+super().cache_hash(c)).encode())
 def atomic_splice(self,c,edits,expected):
  need(c.get('binding')==expected and self.cache_hash(c)==expected,'stale/corrupted cache')
  new=splice_tokens(c['tokens'],edits);old=c['tokens'];B,T=new.shape
  n=min(T,old.shape[1]);same=np.all(old[:,:n]==new[:,:n],axis=0);m=np.flatnonzero(~same);f=int(m[0])if len(m)else n
  return self.evaluate_splice(new,c,f)
 def evaluate_splice(self,tok,old,f):
  B,T=tok.shape;need(0<=f<=min(T,old['tokens'].shape[1]) and B==old['tokens'].shape[0] and np.array_equal(tok[:,:f],old['tokens'][:,:f]),'prefix mismatch')
  if f==T:
   # Pure truncation or deletion resulting in identical shortened prefix; no suffix work.
   arr=[(k[:,:,:T,:].copy(),v[:,:,:T,:].copy(),h[:,:T].copy(),None if q is None else q[:,:(T+3)//4].copy())for k,v,h,q in old['layers']]
   out={'tokens':tok.copy(),'logits':old['logits'][:,:T].copy(),'layers':arr,'qcount':0,'prefix':f}
  else:
   x=self.w['token.weight'][tok[:,f:]]+self.w['position.weight'][np.arange(f,T)]
   layers=[];qcount=0
   for i,l in enumerate(('block1','block2')):
    q,k,v=self.qkv(x,l);kk,vv,prev,oldq=old['layers'][i]
    k=np.concatenate((kk[:,:,:f,:],k),2);v=np.concatenate((vv[:,:,:f,:],v),2)
    x=x+self.att(q,k,v,f,l)
    ff,qs,ct=self.mlp(self.norm(x,l+'.norm2'),l,f,None if oldq is None else oldq[:,:(f+3)//4,:]);qcount+=ct*B
    x=x+ff;whole=np.concatenate((prev[:,:f],x),1);layers.append((k,v,whole,qs))
   logits=np.concatenate((old['logits'][:,:f],self.lin(self.norm(x,'norm'),'head')),1)
   out={'tokens':tok.copy(),'logits':logits,'layers':layers,'qcount':qcount,'prefix':f}
  out['binding']=self.cache_hash(out);return out
def one_case(model,base,edits):
 old=model.evaluate(base);expected=splice_tokens(base,edits);t=time.perf_counter();a=model.atomic_splice(old,edits,old['binding']);ta=time.perf_counter()-t
 t=time.perf_counter();b=model.evaluate(expected);tb=time.perf_counter()-t
 assert np.array_equal(a['tokens'],expected)and np.array_equal(a['logits'].argmax(-1),b['logits'].argmax(-1));delta=float(np.max(abs(a['logits']-b['logits'])));assert delta<2e-12
 err=max(float(np.max(abs(x-y)))for aa,bb in zip(a['layers'],b['layers'])for x,y in zip(aa,bb)if x is not None);assert err<2e-12
 assert np.array_equal(a['logits'][:,:a['prefix']],old['logits'][:,:a['prefix']]);assert model.cache_hash(old)==old['binding']
 return a,b,delta,err,ta,tb
def main():
 t=time.time();arms=[];rng=np.random.default_rng(3012301155)
 with zipfile.ZipFile(ZP)as z:
  corpus_raw=z.read(PREFIX+'benchmarks/data/qtoken_alice_normalized.txt.gz');corpus=gzip.decompress(corpus_raw);alph=' abcdefghijklmnopqrstuvwxyz';toks=np.array([alph.index(c)for c in corpus.decode()],int)
  for seed,sub,recname in ((261226,'qtransformer-sparse','sparse-causal-qtransformer-receipt.json'),(261227,'qtransformer-sparse-second','sparse-causal-qtransformer-second-seed.json')):
   rec=json.loads(z.read(PREFIX+'benchmarks/'+recname));assert sha(corpus)==rec['data']['normalized_sha256'];bounds=rec['data']['boundaries'];test=toks[bounds[2]:bounds[3]]
   for mode in ('hybrid','classical'):
    raw=z.read(PREFIX+f'benchmarks/data/{sub}/{mode}-matched-seed{seed}.npz');target=rec[mode]['matched'];assert sha(raw)==target['checkpoint']['sha256']
    with np.load(io.BytesIO(raw),allow_pickle=False)as data:w={k:data[k]for k in data.files}
    model=Structural(w,mode);m=runpartition(model,test);prev=target['test'];assert m['targets']==prev['targets']and abs(m['nll']-prev['nll'])<2e-5 and abs(m['accuracy']-prev['accuracy'])<0.0002
    checks=[];maxerr=maxlayer=0;comp=seqs=saved=full=att_saved=att_full=0;elapsed=[0.,0.];neg=0
    for j in range(32):
     B=8;L=14+j%6;starts=rng.integers(0,len(test)-L,B);base=np.array([test[s:s+L]for s in starts])
     pos=(j*7)%(L-2);empty=np.empty((B,0),int)
     if j%4==0:kind='insert';edits=[{'start':pos,'delete':0,'insert':rng.integers(0,27,(B,2))}]
     elif j%4==1:kind='delete';edits=[{'start':pos,'delete':2,'insert':empty}]
     elif j%4==2:kind='append_or_truncate';edits=[{'start':L,'delete':0,'insert':rng.integers(0,27,(B,3))}]if j%8==2 else [{'start':L-3,'delete':3,'insert':empty}]
     else:kind='two_splices';a=min(pos,L-4);edits=[{'start':a,'delete':1,'insert':rng.integers(0,27,(B,2))},{'start':L-2,'delete':2,'insert':rng.integers(0,27,(B,1))}]
     a,b,d,e,ta,tb=one_case(model,base,edits);f=a['prefix'];n=a['tokens'].shape[1];seqs+=B;comp+=B*n*27;maxerr=max(maxerr,d);maxlayer=max(maxlayer,e);saved+=b['qcount']-a['qcount'];full+=b['qcount'];att_saved+=B*8*f*n;att_full+=B*8*n*n;elapsed[0]+=tb;elapsed[1]+=ta
     checks.append({'kind':kind,'old_length':L,'new_length':n,'prefix':f,'batch':B,'logit_max_error':d,'layer_max_error':e})
     if j==0:
      old=model.evaluate(base);invalid=[(edits,'x'),([{'start':0,'delete':L,'insert':empty}],old['binding']),([{'start':0,'delete':2,'insert':empty},{'start':1,'delete':1,'insert':empty}],old['binding'])]
      for zz,bind in invalid:
       try:model.atomic_splice(old,zz,bind);raise AssertionError('bad splice accepted')
       except ValueError:neg+=1
        # Explicit adversarial schema/dtype and frozen mode controls.
    base=np.array([test[:14]],dtype=np.int64);old=model.evaluate(base);good=[{'start':3,'delete':1,'insert':np.array([[2]],dtype=np.uint64)}]
    if base[0,3]==2:good[0]['insert'][0,0]=3
    got=model.atomic_splice(old,good,old['binding']);assert got['tokens'].dtype==np.int64;assert np.max(abs(got['logits']-model.evaluate(got['tokens'])['logits']))<2e-12
    try:model.atomic_splice(old,[{'delete':1}],old['binding']);raise AssertionError('malformed accepted')
    except ValueError:neg+=1
    try:model.mode='classical' if mode=='hybrid' else 'hybrid';raise AssertionError('mode mutation accepted')
    except ValueError:neg+=1
    arm={'seed':seed,'mode':mode,'weights_sha256':sha(raw),'fresh_frozen_test':m,'archive_test':prev,'structural_splice_sequences':seqs,'logits_compared':comp,'max_logit_error':maxerr,'max_cached_layer_error':maxlayer,'quantum_anchor_evaluations_saved':saved,'quantum_anchor_evaluations_full':full,'attention_dot_products_saved':att_saved,'attention_dot_products_full':att_full,'fresh_and_incremental_seconds':elapsed,'negative_controls':neg,'rows':checks};arms.append(arm)
    print(seed,mode,seqs,comp,maxerr,saved,full,flush=True)
 out={'scope':'actual archived older sparse 8-qubit hybrid causal language model and two matched classical arms; fresh frozen inference plus atomic variable-length insertion/deletion/splice reuse; no training/general QPU speed/accuracy improvement','archive_sha256':sha(ZP.read_bytes()),'corpus_sha256':sha(corpus),'arms':arms,'seconds':time.time()-t}
 (P/'structural-model-receipt.json').write_text(json.dumps(out,indent=2));print('DONE',flush=True)
if __name__=='__main__':main()
