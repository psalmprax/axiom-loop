"""Translate the credited R51 GF64 inverse scaffold to generic geometry input.
The independent verifier checks all input values against modular exponentiation.
"""
from pathlib import Path
import argparse,json
from axiom_loop.geometry.charts import Certificate, tables, verify, truth, combine
from axiom_r51_reassembly import power,tt
def seed(path):
    d=json.loads(Path(path).read_text());g=[];n=6
    for a,b in d['quadratics']:g.append((a<<1,b<<1))
    for a,b in d['norm_gates']:g.append((a<<1,b))
    # norm_outputs use masks over [one, inputs, quadratics, raw norm gates].
    out=[0]*6
    for a,b,m in d['reassembly']:
        t=0
        for j in range(2):
            if b>>j&1:t^=d['norm_outputs'][j]
        g.append((a<<1,t));idx=1+n+len(g)-1
        for j in range(6):
            if m>>j&1:out[j]^=1<<idx
    tgt=[tt(lambda x,j=j:power(x,62,d['modulus'])>>j&1)for j in range(6)]
    cert=Certificate(n,tuple(g),tuple(out));assert verify(cert,tgt)
    return cert,tgt
def write_input(path,cert,target):
    Path(path).write_text(f'{cert.input_bits} {len(cert.gates)} {len(target)}\n'+''.join(f'{a} {b}\n'for a,b in cert.gates)+' '.join(map(str,target))+'\n')
def read_result(path,expected):
    a=Path(path).read_text().split();n,ng,no=map(int,a[:3]);g=tuple((int(a[3+2*i]),int(a[4+2*i]))for i in range(ng));outs=tuple(map(int,a[3+2*ng:]))
    if len(outs)!=no:raise ValueError("output count")
    c=Certificate(n,g,outs)
    if not verify(c,expected):raise ValueError("independent scalar verification failed")
    return c
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('scaffold');p.add_argument('input');p.add_argument('--result');a=p.parse_args()
    cert,tgt=seed(a.scaffold);write_input(a.input,cert,tgt)
    if a.result:print(json.dumps(read_result(a.result,tgt).to_dict()))
