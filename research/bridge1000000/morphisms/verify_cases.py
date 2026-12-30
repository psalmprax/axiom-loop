"""Independent serialized replay via literal Newton oracle, no import of primary engine.
Rechecks all witnesses, extension integrality, determinants, factor/product statuses and unique IDs."""
import gzip,json,hashlib,time,collections
from pathlib import Path
from fractions import Fraction as F
from oracle import literal
H=Path(__file__).parent
def readchar(c):
    return int(c[0]),[int(x)if isinstance(x,int) else F(x)for x in c[1]]
def prod(a,b):
    d=len(a);out=[0]*d
    for j,x in enumerate(a):
        for k,y in enumerate(b[:d-j]):out[j+k]+=x*y
    return out
def main():
    start=time.monotonic();seen=set();cnt=collections.Counter();i=160000;sha=hashlib.sha256();chars=terms=0
    def audit(c):
        nonlocal chars,terms
        r,x=readchar(c);a,w,k,t=literal(x,r);chars+=1;terms+=k
        return a,w,t
    with gzip.open(H/'cases.jsonl.gz','rb')as f:
      for row in f:
        sha.update(row);z=json.loads(row);assert z['id']==i;i+=1
        c=z['input'];key=json.dumps(c,sort_keys=True,separators=(',',':'));assert key not in seen;seen.add(key)
        d=c['depth'];family=z['family'];assert d in (4,5,6,7)
        if family=='local':
            assert len(c['char'][1])==d;a,w,_=audit(c['char']);assert w==z['newton_witness'];expected='pass'if a else'refused'
        elif family=='extension':
            r=c['rank'];q=[F(x)for x in z['forced']];assert len(q)==d and q[:r]==c['lower']
            a,w,_=audit([r,z['forced']]);assert a and w is None
            b=next(([j+1,str(x)]for j,x in enumerate(q)if x.denominator!=1),None);assert b==z['first_nonintegral'];expected='counterexample'if b else'pass'
        elif family=='determinant':
            (u,r,x),(v,s,y)=c['coords'];a,w,h=audit([r,x]);b,ww,k=audit([s,y]);assert [a,b]==z['local_admission']and[w,ww]==z['newton_witness']
            ex=u*r+v*s;assert ex==z['determinant_exponent']
            good=a and b and r+s==c['rank'] and (c['kind']!='su'or(ex==0 and prod(h,k)==[1]+[0]*d))
            expected='pass'if good else'refused'
        elif family=='tensor':
            r,x=readchar(c['first']);s,y=readchar(c['second']);a,w,_=audit(c['first']);b,ww,_=audit(c['second'])
            q=prod([r]+x,[s]+y);assert q==[z['product'][0]]+z['product'][1];cc,www,_=audit(z['product'])
            assert [a,b]==z['factor_admission'] and cc==z['product_admission'] and www==z['newton_witness']
            expected='pass'if a and b else'counterexample'if cc else'refused'
            assert not(a and b)or cc
        else:raise ValueError(family)
        assert expected==z['status'];cnt[expected]+=1
    assert i==320000 and len(seen)==160000
    orig=json.loads((H/'summary.json').read_text());assert sha.hexdigest()==orig['uncompressed_sha256'] and cnt==orig['counts'] and chars==orig['character_evaluations'] and terms==orig['nonzero_exterior_terms']
    out={'ids':[160000,319999],'unique_inputs':len(seen),'counts':dict(cnt),'character_evaluations':chars,'nonzero_exterior_terms':terms,
         'uncompressed_sha256':sha.hexdigest(),'errors':0,'seconds':time.monotonic()-start}
    (H/'verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
