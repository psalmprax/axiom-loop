"""160000 genuine mathematical inputs. Streaming deterministic compressed receipts."""
import gzip,json,hashlib,time,random,collections,os
from pathlib import Path
from engine import *
from oracle import literal
H=Path(__file__).parent
def char(r,c):return [r,[enc(x)for x in c]]
def root_chars(r,d,rng,wide=False):
    return split([rng.randrange(-20000,20001) if r==1 else rng.randrange(-100,101)for _ in range(r)],d)
def local_input(d,i,rng):
    ranks=[0,1,2,d-1,d,d+1];r=rng.choice(ranks[1:] if i%4==0 else ranks)
    mode=i%4
    if mode==0:c=root_chars(r,d,rng)
    elif mode==1:
        c=root_chars(r,d,rng)
        k=rng.randrange(min(r,d-1),d)
        c[k]+=rng.choice([x for x in range(-9,10)if x])
    elif mode==2:c=[rng.randrange(-10000,10001)for _ in range(d)]
    else:
        if 0<r<d:
            c0=[rng.randrange(-200,201)for _ in range(r)];C=complete(c0,d);c=[x.numerator//x.denominator for x in C]
        else:c=[rng.randrange(-100,101)for _ in range(d)]
    return {'depth':d,'char':char(r,c)},(r,c)
def extension_input(d,i,rng):
    r=rng.randrange(1,d);c=[rng.randrange(-20000,20001) for _ in range(r)]
    if i%3==0:c=root_chars(r,r,rng)
    return {'depth':d,'rank':r,'lower':c},(r,c)
def det_input(d,i,rng):
    r=rng.randrange(1,d+1);s=rng.randrange(1,d+1);a=rng.randrange(1,8);b=-a if i%2==0 else rng.randrange(-7,0)
    x=root_chars(r,d,rng);y=root_chars(s,d,rng)
    kind='su' if i%3 else 'gl'
    if i%5==0:
        # Force determinant slope cancellation via moving a single true line.
        roots=[rng.randrange(-100,101)for _ in range(s-1)];roots.append(-x[0]-sum(roots));y=split(roots,d)
    if i%5==1:x[-1]+=rng.choice([-2,-1,1,2])
    if i%5==2:y[-1]+=rng.choice([-2,-1,1,2])
    n=r+s+(1 if i%17==0 else 0)
    return {'depth':d,'coords':[[b,*char(r,x)],[a,*char(s,y)]],'kind':kind,'rank':n},(a,b,r,s,x,y,n,kind)
def tensor_input(d,i,rng):
    r=rng.randrange(1,4);s=rng.randrange(1,4);x=root_chars(r,d,rng);y=root_chars(s,d,rng)
    if i%5 in (1,3):x[-1]+=rng.choice([-2,-1,1,2])
    if i%5 in (2,3):y[-2]+=rng.choice([-2,-1,1,2])
    if i%5==4:
        x=[rng.randrange(-30,31)for _ in range(d)]
    return {'depth':d,'first':char(r,x),'second':char(s,y)},(r,s,x,y)
def main():
    start=time.monotonic();rng=random.Random(310050173009);seen=set();count=collections.Counter();fam={};stat=collections.Counter();i=160000;sha=hashlib.sha256()
    final=H/'cases.jsonl.gz';tmp=H/'cases.jsonl.gz.tmp'
    raw=tmp.open('wb');f=gzip.GzipFile(filename='',fileobj=raw,mode='wb',compresslevel=5,mtime=0)
    def put(c,kind,status,extra):
        nonlocal i
        key=json.dumps(c,separators=(',',':'),sort_keys=True)
        assert key not in seen;seen.add(key)
        rec={'id':i,'input':c,'family':kind,'status':status,**extra}
        row=(json.dumps(rec,separators=(',',':'))+'\n').encode();f.write(row);sha.update(row)
        count[status]+=1;fam.setdefault(kind,collections.Counter())[status]+=1;i+=1
    def audit(c,r):
        a,E=local(c,r);b,w,k,top=literal(c,r);assert a==b,(c,r,E,b,w)
        stat['character_evaluations']+=1;stat['nonzero_exterior_terms']+=k
        return a,E,w,top
    for d in (4,5,6,7):
        for family,n,gen in [('local',16000,local_input),('extension',8000,extension_input),('determinant',8000,det_input),('tensor',8000,tensor_input)]:
            for j in range(n):
                while True:
                    c,v=gen(d,j,rng);k=json.dumps(c,separators=(',',':'),sort_keys=True)
                    if k not in seen:break
                if family=='local':
                    r,x=v;a,E,w,_=audit(x,r);put(c,family,'pass'if a else'refused',{'first_nonzero_moment_exterior':next(([k,enc(z)]for k,z in enumerate(E)if k>r and z),None),'newton_witness':w})
                elif family=='extension':
                    r,x=v;Q=complete(x,d);a,E,w,_=audit(Q,r);assert a and w is None
                    bad=next(([k+1,str(y)]for k,y in enumerate(Q)if y.denominator!=1),None)
                    stat['integral_extension_obstructions']+=bool(bad)
                    put(c,family,'counterexample'if bad else'pass',{'forced':[enc(y)for y in Q], 'first_nonintegral':bad})
                elif family=='determinant':
                    a,b,r,s,x,y,n,kind=v;A,Ex,wx,tx=audit(x,r);B,Ey,wy,ty=audit(y,s)
                    z=A and B and n==r+s and (kind!='su' or (r*b+s*a==0 and x[0]+y[0]==0))
                    zz=A and B and n==r+s and (kind!='su' or (r*b+s*a==0 and conv(tx,ty,d)==[1]+[0]*d))
                    assert z==zz;put(c,family,'pass'if z else'refused',{'local_admission':[A,B],'newton_witness':[wx,wy],'determinant_exponent':r*b+s*a})
                else:
                    r,s,x,y=v;A,Ex,wx,_=audit(x,r);B,Ey,wy,_=audit(y,s)
                    z=conv([r]+x,[s]+y,d)[1:];C,Ez,wz,_=audit(z,r*s)
                    assert not(A and B) or C
                    if C and not(A and B):stat['tensor_converse_counterexamples']+=1
                    put(c,family,'pass'if A and B else'counterexample'if C else'refused',{'factor_admission':[A,B],'product_admission':C,'product':char(r*s,z),'newton_witness':wz})
            f.flush();print('progress',d,family,i,round(time.monotonic()-start,2),dict(count),flush=True)
    f.close();raw.close();assert i==320000 and len(seen)==160000
    os.replace(tmp,final)
    out={'ids':[160000,319999],'unique_mathematical_inputs':len(seen),'counts':dict(count),'families':{k:dict(v)for k,v in fam.items()},**stat,
        'seconds':time.monotonic()-start,'uncompressed_sha256':sha.hexdigest(),'compressed_sha256':hashlib.sha256(final.read_bytes()).hexdigest()}
    (H/'summary.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2),flush=True)
if __name__=='__main__':main()
