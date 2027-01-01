"""Independent exact Fraction and matrix oracle for actual no_std artifact."""
import argparse,hashlib,json,random,struct,subprocess
from fractions import Fraction as F
from pathlib import Path

def main():
    p=argparse.ArgumentParser()
    p.add_argument("driver",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    driver=a.driver.resolve();rng=random.Random(20270102);rows=[]
    def run(src):
        b=src.encode("ascii") if isinstance(src,str) else src
        r=subprocess.run([str(driver)],input=b,capture_output=True,check=True,timeout=5).stdout
        assert len(r)==276
        status,tag,rs,cs,n=struct.unpack_from("<iIIII",r)
        if status:
            assert r[4:]==bytes([0xa5])*272
            return None
        assert 1<=n<=16 and n==rs*cs
        nums=struct.unpack_from("<16q",r,20);dens=struct.unpack_from("<16Q",r,148)
        assert all(d>0 for d in dens[:n]) and not any(nums[n:]) and not any(dens[n:])
        vals=[F(x,y) for x,y in zip(nums[:n],dens[:n])]
        assert [(v.numerator,v.denominator) for v in vals]==list(zip(nums[:n],dens[:n]))
        return tag,rs,cs,vals
    def check(name,src,tag,rs,cs,truth):
        actual=run(src);expected=(tag,rs,cs,[F(x) for x in truth])
        assert actual==expected,(name,src,actual,expected)
        rows.append(dict(name=name,source=src,tag=tag,rows=rs,cols=cs,exact=[str(x) for x in expected[3]]))
    def f(ty,body):return f"classical fn f()->{ty}{{{body}}}"
    def rv(x):return f"rat({x.numerator},{x.denominator})"
    check("known-gcd",f("rat","return rat(36,-48);"),2,1,1,[F(-3,4)])
    check("integer-min",f("int","return -9223372036854775807-1;"),1,1,1,[-(1<<63)])
    check("short-circuit",f("bool","return false&&rat(1,0)==rat(0,1);"),3,1,1,[0])
    check("static-unused-overflow",f("int","if false {let a:int=9223372036854775807+1;} return 3;"),1,1,1,[3])
    check("nested-loops",f("int","let z:int=0;for i in 0..4{for j in 0..3{z=z+i*j;}}return z;"),1,1,1,[18])
    check("integer-exact-division",f("rat","return -5/7;"),2,1,1,[F(-5,7)])
    for i in range(64):
        x=rng.randrange(-10**6,10**6);y=rng.randrange(-10**6,10**6)
        o=rng.choice(["+","-","*"])
        truth={"+":x+y,"-":x-y,"*":x*y}[o]
        src=f("int",f"let x:int={x};let y:int={y};return x{o}y;")
        check(f"int-{i}",src,1,1,1,[truth])
        x=F(rng.randrange(-1000,1000),rng.randrange(1,40));y=F(rng.randrange(1,1000),rng.randrange(1,40))
        o=rng.choice(["+","-","*","/"]);truth={"+":x+y,"-":x-y,"*":x*y,"/":x/y}[o]
        check(f"rat-{i}",f("rat",f"let x:rat={rv(x)};let y:rat={rv(y)};return x{o}y;"),2,1,1,[truth])
    for i in range(48):
        n=rng.randrange(1,16);den=rng.randrange(1,12);threshold=rng.randrange(0,10)
        v=sum(F(j,den) for j in range(n));truth=v+1 if v>threshold else v-1
        src=f("rat",f"let a:rat=rat(0,1);for i in 0..{n}{{a=a+rat(i,{den});}}if a>rat({threshold},1){{a=a+rat(1,1);}}else{{a=a-rat(1,1);}}return a;")
        check(f"loop-{i}",src,2,1,1,[truth])
    for i in range(32):
        n=rng.randrange(1,5);x=[F(rng.randrange(-5,6),rng.randrange(1,5)) for _ in range(n)];y=[F(rng.randrange(-5,6),rng.randrange(1,5)) for _ in range(n)]
        sx="vec("+",".join(map(rv,x))+")";sy="vec("+",".join(map(rv,y))+")"
        check(f"dot-{i}",f("rat",f"let x:vec[{n}]={sx};let y:vec[{n}]={sy};return dot(x,y);"),2,1,1,[sum(a*b for a,b in zip(x,y))])
        k=F(rng.randrange(-5,6),rng.randrange(1,5))
        check(f"scale-{i}",f(f"vec[{n}]",f"let v:vec[{n}]={sx};return scale({rv(k)},v);"),4,1,n,[k*a for a in x])
    for i in range(36):
        rs,rk,cs=[rng.randrange(1,5) for _ in range(3)]
        x=[F(rng.randrange(-7,8),rng.randrange(1,5)) for _ in range(rs*rk)]
        y=[F(rng.randrange(-7,8),rng.randrange(1,5)) for _ in range(rk*cs)]
        sx=f"mat({rs},{rk},"+",".join(map(rv,x))+")";sy=f"mat({rk},{cs},"+",".join(map(rv,y))+")"
        # ≤128 AST nodes even in 4x4×4x4.
        truth=[sum(x[r*rk+k]*y[k*cs+c] for k in range(rk)) for r in range(rs) for c in range(cs)]
        src=f(f"mat[{rs},{cs}]",f"let a:mat[{rs},{rk}]={sx};let b:mat[{rk},{cs}]={sy};return matmul(a,b);")
        check(f"matmul-{i}",src,5,rs,cs,truth)
        check(f"transpose-{i}",f(f"mat[{rk},{rs}]",f"let a:mat[{rs},{rk}]={sx};return transpose(a);"),5,rk,rs,[x[r*rk+c] for c in range(rk) for r in range(rs)])
    invalid=[
      b"",b"\xff",b" "*4097,b"quantum fn f()->bits[1]{q=qubits[1]();return measure(q);}",
      f("int","return 9223372036854775807+1;"),
      f("int","return (-9223372036854775807-1)*-1;"),
      f("rat","return rat(1,0);"),f("rat","return rat(1,2)/rat(0,1);"),
      f("rat","return rat(1,9223372036854775807)+rat(1,9223372036854775806);"),
      f("rat","return rat(9223372036854775807,1)*rat(2,1);"),
      f("int","let x:int=true;return x;"),f("int","return rat(1,2);"),
      f("int","let x:int=1;x=rat(1,2);return x;"),
      f("int","if false {let x:int=true;}return 1;"),
      f("int","if 1 {let x:int=2;}return 1;"),
      f("int","let x:int=1;let x:int=2;return x;"),
      f("int","for i in 0..4 {i=1;} return 1;"),
      f("int","for i in 0..65 {let z:int=0;}return 1;"),
      f("int","for i in 1..1 {let z:int=0;}return 1;"),
      f("int","for i in 0..64{for j in 0..64{let z:int=i+j;}}return 1;"),
      f("int","if true {let z:int=1;}return z;"),
      f("mat[2,2]","return mat(2,2,1,2,3);"),
      f("mat[2,2]","let a:mat[2,2]=mat(2,2,1,2,3,4);let b:mat[3,1]=mat(3,1,1,2,3);return matmul(a,b);"),
      f("rat","return dot(vec(1,2),vec(1,2,3));"),
      f("vec[5]","return vec(1,2,3,4,5);"),
      f("int","return H(1);"),
      f("int","return 1_0_;"),f("int","return 1__0;"),
      f("int","return 1;")+" garbage",
      f("int","let x:int=1;"+"x=x+1;"*64+"return x;"),
      f("int","return "+"("*20+"1"+")"*20+";"),
    ]
    for s in invalid:assert run(s) is None,s
    out=dict(artifact_sha256=hashlib.sha256(driver.read_bytes()).hexdigest(),cases=len(rows),
             exact_scalar_entries=sum(len(x["exact"]) for x in rows),refused=len(invalid),
             scope="actual no_std evaluator host bridge; independent Python Fraction exact oracle",
             results=rows)
    a.output.write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items() if k!="results"})
if __name__=="__main__":main()
