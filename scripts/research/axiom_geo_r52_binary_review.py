"""Read back both local KMBs independently and replay exact equivalence."""
from pathlib import Path
import argparse,json,struct,hashlib
from omega_r9_prune_clean import parse
from axiom_geo_chart_schedule import independent_poly
from axiom_geo_r52_refeed import full_native_test

def decode(p):
    h,counts,regend,secs,nq=parse(p)
    if nq!=288:raise ValueError("unexpected width")
    with p.open('rb')as f:
        def col(c):
            f.seek(secs[c][0]);return f.read(secs[c][1])
        op=col(1);buf={i:col(i)for i in range(2,8)}
    idx={i:0 for i in buf};g=[]
    for o in op:
        if o not in(17,33,34,49):raise ValueError("non-native gate")
        size=(o&48)//16;start={1:7,2:5,3:2}[size];qs=[]
        for i in range(start,start+size):
            q=struct.unpack_from('<I',buf[i],idx[i])[0];idx[i]+=4
            if q>=nq:raise ValueError("wire range")
            qs.append(q)
        if len(set(qs))!=len(qs):raise ValueError("alias")
        g.append((o,*qs))
    if any(idx[i]!=len(buf[i])for i in buf):raise ValueError("operand mismatch")
    return g

def run(old,new,receipt):
    a=decode(old);b=decode(new);D=json.loads(receipt.read_text())
    assert len(a)==D['old_full']['operations'] and len(b)==D['new_full']['operations']
    assert independent_poly(a,288)==independent_poly(b,288)
    assert sum(x[0]==49 for x in a)==sum(x[0]==49 for x in b)==594
    seed=D['seed']+337;args=(D['normalizer'],D['offset'],D['pairs'],D['node'],seed,1024)
    native_a=full_native_test(a,*args,binary=old);native_b=full_native_test(b,*args,binary=new)
    return dict(old_sha256=hashlib.sha256(old.read_bytes()).hexdigest(),new_sha256=hashlib.sha256(new.read_bytes()).hexdigest(),exact_polynomial=True,seed=seed,old=native_a,new=native_b)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('old','new','receipt','output'):p.add_argument(n,type=Path)
    a=p.parse_args();d=run(a.old,a.new,a.receipt);a.output.write_text(json.dumps(d,indent=2)+'\n');print(d)
