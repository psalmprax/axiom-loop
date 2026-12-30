"""Fresh inference on actual archived older sparse causal hybrid and classical checkpoints.
Native NumPy reimplementation from pinned architecture; no re-training.
Atomic two-token edits, preserving causal prefix and rebuilding invalidated suffix.
"""
import numpy as np
from scipy.special import erf
import gzip,zipfile,io,json,hashlib,time,itertools
from types import MappingProxyType
from pathlib import Path
P=Path(__file__).parent
ZP=P.parent/'model-inputs/AXIOM-HYBRID-COMPILER-LLM-R11-verified-checkpoint.zip'
PREFIX='AXIOM-HYBRID-R11/axiom-ir-gtc/'
def sha(b):return hashlib.sha256(b).hexdigest()
def gelu(x):return x*.5*(1+erf(x/np.sqrt(2.)))
def soft(x):
 z=x-x.max(axis=-1,keepdims=True);q=np.exp(z);return q/q.sum(axis=-1,keepdims=True)
def nll(x,y):
 m=x.max(axis=-1);return m+np.log(np.exp(x-m[...,None]).sum(axis=-1))-np.take_along_axis(x,y[...,None],-1)[...,0]
idx=np.arange(256)
Z=1-2*((idx[:,None]>>np.arange(7,-1,-1))&1)
diag=np.concatenate((Z,Z[:,:-1]*Z[:,1:]),1)
cnots=[idx^(((idx>>(7-q))&1)*(1<<(6-q)))for q in range(7)]
flips=[idx^(1<<(7-q))for q in range(8)]
def qfeat(x,t):
 shape=x.shape;x=x.reshape(-1,8)
 a=(np.pi*x/2+t[:8])/2;u=np.stack((np.cos(a),np.sin(a)),axis=-1);s=np.ones((len(x),1))
 for q in range(8):s=(s[:,:,None]*u[:,q,None,:]).reshape(len(x),-1)
 for q in (0,2,4,6,1,3,5):s=s[:,cnots[q]]
 for q in range(8):
  v=s.reshape(len(x),1<<q,2,-1);a,b=v[:,:,0,:],v[:,:,1,:];c,z=np.cos(t[8+q]/2),np.sin(t[8+q]/2)
  s=np.stack((c*a-z*b,z*a+c*b),2).reshape(len(x),-1)
 for q in (1,3,5,0,2,4,6):s=s[:,cnots[q]]
 return np.concatenate(((s*s)@diag,np.stack([np.sum(s*s[:,f],1)for f in flips],1)),1).reshape(*shape[:-1],23)
def qfeat_ref(x,t):
 # Independent scalar basis-index gate-pair oracle for physical amplitude order.
 s=np.zeros(256);s[0]=1.
 def ry(s,q,a):
  out=s.copy();j=1<<(7-q);c,z=np.cos(a/2),np.sin(a/2)
  for k in range(256):
   if k&j==0:out[k]=c*s[k]-z*s[k|j];out[k|j]=z*s[k]+c*s[k|j]
  return out
 def cx(s,q):
  out=np.zeros(256)
  for k,v in enumerate(s):out[k^(1<<(6-q)) if k&(1<<(7-q)) else k]=v
  return out
 for q in range(8):s=ry(s,q,np.pi*x[q]/2);s=ry(s,q,t[q])
 for q in (0,2,4,6,1,3,5):s=cx(s,q)
 for q in range(8):s=ry(s,q,t[8+q])
 for q in (1,3,5,0,2,4,6):s=cx(s,q)
 a=[sum(v*v*(1-2*((i>>(7-q))&1))for i,v in enumerate(s))for q in range(8)]
 a+=[sum(v*v*(1-2*((i>>(7-q))&1))*(1-2*((i>>(6-q))&1))for i,v in enumerate(s))for q in range(7)]
 a+=[sum(v*s[i^(1<<(7-q))]for i,v in enumerate(s))for q in range(8)]
 return np.array(a)
class Model:
 def __init__(self,w,mode):
  weights={k:np.array(v,dtype=np.float64,copy=True)for k,v in w.items()};self.mode=mode
  for v in weights.values():v.flags.writeable=False
  self.w=MappingProxyType(weights)
  self.weight_binding=sha(b''.join(k.encode()+v.tobytes()for k,v in sorted(self.w.items())))
 def cache_hash(self,c):
  h=hashlib.sha256(self.weight_binding.encode())
  for a in [c['tokens'],c['logits']]+[x for l in c['layers']for x in l if x is not None]:
   h.update(str(a.shape).encode());h.update(str(a.dtype).encode());h.update(a.tobytes())
  return h.hexdigest()
 def atomic_edit(self,old,new,expected_binding):
  if old.get('binding')!=expected_binding or self.cache_hash(old)!=expected_binding:raise ValueError('stale or corrupted trusted cache')
  if old['tokens'].shape!=new.shape or not np.issubdtype(new.dtype,np.integer) or np.any(new<0) or np.any(new>=27):raise ValueError('invalid shape/token')
  changed=np.any(old['tokens']!=new,axis=0);ids=np.flatnonzero(changed)
  if len(ids)!=2:raise ValueError('requires exactly two changed token positions')
  return self.evaluate(new,old,int(ids[0]))
 def lin(self,x,k):return x@self.w[k+'.weight'].T+self.w[k+'.bias']
 def norm(self,x,k):return (x-x.mean(-1,keepdims=True))/np.sqrt(x.var(-1,keepdims=True)+1e-5)*self.w[k+'.weight']+self.w[k+'.bias']
 def qkv(self,x,k):
  return self.lin(self.norm(x,k+'.norm1'),k+'.attn.qkv').reshape(x.shape[0],x.shape[1],3,4,8).transpose(2,0,3,1,4)
 def att(self,q,k,v,offset,layer):
  T=k.shape[2];n=q.shape[2]
  raw=(q@k.swapaxes(-1,-2))/np.sqrt(8)
  mask=np.arange(T)[None,:] > (offset+np.arange(n))[:,None]
  weights=soft(np.where(mask,-np.inf,raw));return self.lin((weights@v).transpose(0,2,1,3).reshape(q.shape[0],n,32),layer+'.attn.out')
 def mlp(self,z,l,offset=0,oldq=None):
  if l=='block1' or self.mode=='classical':return self.lin(gelu(self.lin(z,l+'.ffn.0')),l+'.ffn.2'),None,0
  raw=self.lin(z,l+'.ffn.input');a0=(-offset)%4
  sel=raw[:,a0::4,:]
  if sel.shape[1]:qv=self.lin(qfeat(np.tanh(sel),self.w[l+'.ffn.circuit.theta']),l+'.ffn.qout')
  else:qv=np.empty((raw.shape[0],0,8))
  allq=np.concatenate((oldq,qv),1)if oldq is not None else qv
  rec=(np.arange(raw.shape[1])+offset)//4
  return self.lin(gelu(raw)+allq[:,rec,:],l+'.ffn.output'),allq,sel.shape[1]
 def evaluate(self,tokens,old=None,earliest=0):
  B,T=tokens.shape;assert 1<=T<=24 and 0<=earliest<T
  f=earliest
  if old is not None and (old['tokens'].shape!=tokens.shape or not np.array_equal(tokens[:,:f],old['tokens'][:,:f])):raise ValueError('invalid prior prefix')
  x=self.w['token.weight'][tokens[:,f:]]+self.w['position.weight'][np.arange(f,T)]
  caches=[];qcount=0
  for i,l in enumerate(('block1','block2')):
   q,k,v=self.qkv(x,l)
   if old is not None:
    kk,vv,prev,oldq=old['layers'][i]
    k=np.concatenate((kk[:,:,:f,:],k),2);v=np.concatenate((vv[:,:,:f,:],v),2)
   else:oldq=None
   x=x+self.att(q,k,v,f,l)
   keepq=(f+3)//4
   ff,qs,ct=self.mlp(self.norm(x,l+'.norm2'),l,f,None if oldq is None else oldq[:,:keepq,:]);qcount+=ct*B
   x=x+ff
   whole=x if old is None else np.concatenate((prev[:,:f],x),1)
   caches.append((k,v,whole,qs))
  logits=self.lin(self.norm(x,'norm'),'head')
  if old is not None:logits=np.concatenate((old['logits'][:,:f],logits),1)
  out={'logits':logits,'layers':caches,'qcount':qcount,'tokens':tokens.copy()};out['binding']=self.cache_hash(out);return out
def runpartition(model,tok):
 total=len(tok)-1;N=0;hits=0;loss=0.;t=time.perf_counter()
 xx=[];yy=[];lens=[]
 for j in range(0,total,24):
  n=min(24,total-j);x=np.zeros(24,int);y=x.copy();x[:n]=tok[j:j+n];y[:n]=tok[j+1:j+n+1];xx.append(x);yy.append(y);lens.append(n)
 xx=np.array(xx);yy=np.array(yy);lens=np.array(lens)
 for j in range(0,len(xx),32):
  a,b,n=xx[j:j+32],yy[j:j+32],lens[j:j+32]
  z=model.evaluate(a)['logits'];mask=np.arange(24)[None,:]<n[:,None]
  hits+=int(((z.argmax(-1)==b)&mask).sum());loss+=float(nll(z,b)[mask].sum());N+=int(mask.sum())
 return {'targets':N,'hits':hits,'accuracy':hits/N,'nll':loss/N,'seconds':time.perf_counter()-t}
def replay_edits(model,tokens,seed):
 rng=np.random.default_rng(seed);batch=16;rows=[];maxerr=0;changed=0;qsave=qfull=0;savepairs=fullpairs=0;baseline_time=incremental_time=0.;ref_err=0.
 if model.mode=='hybrid':
  theta=model.w['block2.ffn.circuit.theta']
  points=rng.uniform(-1,1,(32,8));fast=qfeat(points,theta);reference=np.array([qfeat_ref(x,theta)for x in points]);ref_err=float(np.max(abs(fast-reference)));assert ref_err<5e-14
 for j in range(16):
  # Paired edit locations fixed across batch; source starts sampled from held-out partition only.
  starts=rng.integers(0,len(tokens)-24,batch);base=np.array([tokens[s:s+24]for s in starts]);old=model.evaluate(base);new=base.copy()
  f=1+(j*7)%21;other=min(23,f+1+j%4)
  for a in (f,other):new[:,a]=(new[:,a]+rng.integers(1,27,batch))%27
  t=time.perf_counter();delta=model.atomic_edit(old,new,old['binding']);incremental_time+=time.perf_counter()-t
  t=time.perf_counter();fresh=model.evaluate(new);baseline_time+=time.perf_counter()-t
  err=float(np.max(abs(delta['logits']-fresh['logits'])));maxerr=max(maxerr,err)
  assert err<2e-12 and np.array_equal(delta['logits'].argmax(-1),fresh['logits'].argmax(-1))
  assert np.array_equal(delta['logits'][:,:f],old['logits'][:,:f]);assert np.max(abs(fresh['logits'][:,:f]-old['logits'][:,:f]))<2e-12
  changed+=int(np.sum(delta['logits'].argmax(-1)!=old['logits'].argmax(-1)))
  qfull+=fresh['qcount'];qsave+=fresh['qcount']-delta['qcount']
  # Actual attention implementation computes rectangular query-key products including future masks.
  fullpairs+=batch*2*4*24*24;savepairs+=batch*2*4*f*24
  # Fail closed on changed baseline version, accidental cache corruption, wrong prefix,
  # and malformed edit. Not a cryptographic proof against someone who can replace the trusted binding.
  if j==0:
   for bad,new0,bind in [(old,new,'0'*64),(dict(old,logits=old['logits']+1),new,old['binding']),(old,base,old['binding'])]:
    try:model.atomic_edit(bad,new0,bind);raise AssertionError('bad cache/edit admitted')
    except ValueError:pass
  rows.append({'edits':[f,other],'batch':batch,'max_error':err,'reused_token_positions':f*batch,'saved_quantum_feature_calls':fresh['qcount']-delta['qcount']})
 return {'three_negative_cache_controls_rejected':True,'two_edit_sequences':16*batch,'logits_compared':16*batch*24*27,'max_logit_error':maxerr,'independent_scalar_quantum_feature_error':ref_err,'changed_predictions':changed,'full_quantum_anchor_evaluations':qfull,'saved_quantum_anchor_evaluations':qsave,'full_attention_dot_products_per_head_sum':fullpairs,'saved_attention_dot_products_per_head_sum':savepairs,'baseline_seconds':baseline_time,'incremental_seconds':incremental_time,'rows':rows}
def main():
 t=time.time();arms=[]
 with zipfile.ZipFile(ZP)as z:
  corpus_raw=z.read(PREFIX+'benchmarks/data/qtoken_alice_normalized.txt.gz');corpus=gzip.decompress(corpus_raw)
  alph=' abcdefghijklmnopqrstuvwxyz';toks=np.array([alph.index(c)for c in corpus.decode()],int)
  for seed,sub,recname in ((261226,'qtransformer-sparse','sparse-causal-qtransformer-receipt.json'),(261227,'qtransformer-sparse-second','sparse-causal-qtransformer-second-seed.json')):
   rec=json.loads(z.read(PREFIX+'benchmarks/'+recname));assert sha(corpus)==rec['data']['normalized_sha256'] and sha(corpus_raw)==rec['data']['gzip_sha256']
   bounds=rec['data']['boundaries'];test=toks[bounds[2]:bounds[3]]
   for mode in ('hybrid','classical'):
    raw=z.read(PREFIX+f'benchmarks/data/{sub}/{mode}-matched-seed{seed}.npz');target=rec[mode]['matched'];assert sha(raw)==target['checkpoint']['sha256']
    with np.load(io.BytesIO(raw),allow_pickle=False)as data:w={k:data[k]for k in data.files}
    model=Model(w,mode);m=runpartition(model,test);prev=target['test'];assert m['targets']==prev['targets']
    # Numerical reproduction against archived Torch FP32 receipt. No new training.
    assert abs(m['nll']-prev['nll'])<2e-5 and abs(m['accuracy']-prev['accuracy'])<0.0002,(m,prev)
    edits=replay_edits(model,test,301232+seed);arms.append({'seed':seed,'mode':mode,'weights_sha256':sha(raw),'archived_test':prev,'fresh_inference':m,'batch_edit_replay':edits})
    print(seed,mode,m,'edit',edits['max_logit_error'],edits['saved_quantum_anchor_evaluations'],flush=True)
 out={'scope':'actual archived older sparse 8-qubit hybrid causal language model and parameter-matched classical checkpoints, independent NumPy FP64 forward, full frozen test and fresh held-out atomic two-token edits; no training or claim on R40/R46 model performance','source_zip_sha256':sha(ZP.read_bytes()),'corpus_sha256':sha(corpus),'arms':arms,'seconds':time.time()-t}
 (P/'model-inference-receipt.json').write_text(json.dumps(out,indent=2));print('DONE',len(arms),flush=True)
if __name__=='__main__':main()
