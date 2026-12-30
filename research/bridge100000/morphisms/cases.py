"""16000 deterministic mathematical inputs; independent Newton oracle on every one."""
from engine import *
from oracle import validate
from pathlib import Path
from collections import Counter
import time, hashlib
H=Path(__file__).parent
def tuned(c,r):
    if r==1:return (c,b2(c),b3(c))
    if r==2:return (c,b2(c)+2,b3(c)+(c-2))
    return (c,b2(c)+3,b3(c)-2)
def single():
    for r in range(5):
      for c in range(-10,10):
        for off in range(-2,3):
          d=b2(c)+off;ec=((c-2)*d-b3(c))//2 if r==2 else b3(c)
          for eo in range(-5,5):yield inp([1]*r,{1:(c,d,ec+eo)},max(1,r))
def coupled():
    for ra in range(1,4):
      for rb in range(1,5):
        for a in range(-5,5):
          for b in range(-5,5):
            for m in range(-2,3):
              x=tuned(a,ra);y=tuned(b,rb)
              yield inp([2]*ra+[-2]*rb,{2:(x[0],x[1],x[2]+m),-2:y})
def determinant():
    for r in range(1,4):
      for kind in ('gl','su'):
        for a in range(-5,5):
          for b in range(-5,5):
            for m in range(-2,3):
              x=tuned(a,r);y=tuned(b,r)
              # Positive controls: all m=0 with local admission, SU a+b=0.
              yield inp([3]*r+[-3]*r,{3:(x[0],x[1],x[2]+m),-3:y},kind=kind)
def tensors():
    for r in range(1,5):
      for s in range(1,6):
        for a in range(-5,5):
          for b in range(-5,5):
            x=tuned(a,r);y=tuned(b,s)
            # Stress malformed factors whose product may nevertheless acquire enough multiplicity.
            if a%3==1:x=(x[0],x[1],x[2]+1)
            if b%3==2:y=(y[0],y[1]+1,y[2])
            yield inp([4]*r,{4:x}),inp([-4]*s,{-4:y})
def main():
    start=time.monotonic();counts=Counter();families={};seen=set();i=16000;stats=Counter()
    p=H/'cases.json';f=p.open('w');f.write('[\n')
    def put(x,c,st,extra):
      nonlocal i
      key=json.dumps(c,sort_keys=True,separators=(',',':'));assert key not in seen,(i,c);seen.add(key)
      rec={'id':i,'input':c,'family':x,'status':st,**extra}
      if i>16000:f.write(',\n')
      f.write(json.dumps(rec,separators=(',',':')));counts[st]+=1;families.setdefault(x,Counter())[st]+=1;i+=1
    for family,gen,expected in [('single',single,5000),('coupled',coupled,6000),('determinant',determinant,3000)]:
      n0=i
      for c in gen():
        a,why=classify(c);b,why2,w,terms=validate(c);assert a==b,(i,c,a,why,b,why2,w)
        obs,ns=notes(c);stats['newton_nonzero_terms']+=terms;stats['characters']+=1
        stats['forced_half_integer_third_order']+=bool(obs);stats['admitted_nonsplit_rank2']+=bool(a and ns)
        st='pass' if a else 'counterexample' if obs else 'refused'
        put(family,c,st,{'criterion':why,'oracle':why2,'witness_or_digest':w,'forced_e_half':obs,'nonsplit_discriminants':ns if a else []})
      assert i-n0==expected,(family,i-n0)
      print(family,i,n0,round(time.monotonic()-start,2),dict(families[family]),flush=True)
    for a,b in tensors():
      A=classify(a)[0];B=classify(b)[0];aa=validate(a);bb=validate(b)
      t=tensor(a,b);C=classify(t)[0];cc=validate(t)
      assert (A,B,C)==(aa[0],bb[0],cc[0]) and (not(A and B) or C)
      stats['characters']+=3;stats['newton_nonzero_terms']+=aa[3]+bb[3]+cc[3]
      put('tensor',{'first':a,'second':b},'pass' if A and B else 'counterexample' if C else 'refused',
          {'factor_admission':[A,B],'product_admission':C,'product':t,'product_witness_or_digest':cc[2]})
    assert i==32000 and len(seen)==16000
    f.write('\n]\n');f.close()
    out={'ids':[16000,31999],'unique_mathematical_inputs':len(seen),'counts':dict(counts),'families':{k:dict(v) for k,v in families.items()},**stats,
         'seconds':time.monotonic()-start,'cases_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    (H/'summary.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2),flush=True)
if __name__=='__main__':main()
