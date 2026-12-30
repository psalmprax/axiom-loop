"""Generate exact six-bit inverse-norm truth chart from GF(8) arithmetic."""
import json,argparse
from pathlib import Path
from axiom_loop.geometry.charts import Certificate,tables,verify,Basis,truth,combine
from axiom_loop.geometry.affine_chart import Chart
def mul(a,b):
    v=0
    while b:
        if b&1:v^=a
        b>>=1;a<<=1
        if a&8:a^=11
    return v
def inv(x):return next(y for y in range(1,8)if mul(x,y)==1)if x else 0
def norm(x,delta=5):
    a=x&7;b=x>>3
    return mul(a,a)^mul(a,b)^mul(delta,mul(b,b))
def target(delta=5):
    return [sum((inv(norm(x,delta))>>j&1)<<x for x in range(64))for j in range(3)]
def make(delta=5):
    prod=((1,7),(2,5),(4,1),(3,2),(5,4),(6,3));gates=[]
    forms=[0]*3
    for i,(a,w) in enumerate(prod):
        gates.append((a<<1,a<<4))
        for j in range(3):
            if w>>j&1:forms[j]^=1<<(7+i)
    for i in range(3):
        a,b=mul(1<<i,1<<i),mul(delta,mul(1<<i,1<<i))
        for j in range(3):
            if a>>j&1:forms[j]^=1<<(1+i)
            if b>>j&1:forms[j]^=1<<(4+i)
    outs=[0]*3
    anf=[inv(x)for x in range(8)]
    for j in range(3):
        for i in range(8):
            if i>>j&1:anf[i]^=anf[i^(1<<j)]
    for m,w in enumerate(anf):
        if not w:continue
        pos=[j for j in range(3)if m>>j&1]
        if len(pos)==1:x=forms[pos[0]]
        elif len(pos)==2:
            x=1<<(7+len(gates));gates.append((forms[pos[0]],forms[pos[1]]))
        else:raise ValueError('degree')
        for j in range(3):
            if w>>j&1:outs[j]^=x
    c=Certificate(6,tuple(gates),tuple(outs));assert verify(c,target(delta))
    assert len(Basis(tables(c)[0]))==7+len(gates)
    return c,forms
def write(c,p):
    p.write_text(f'{len(c.gates)} {len(c.outputs)}\n'+''.join(f'{a} {b}\n'for a,b in c.gates)+' '.join(map(str,c.outputs))+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--delta',type=int,default=5)
    a=p.parse_args();c,f=make(a.delta);write(c,a.out);print(c)
