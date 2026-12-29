"""Insert independently certified clear/restore affine circuits at untouched gaps."""
import argparse,json,struct
from collections import defaultdict
from pathlib import Path
from axiom_ir_r4_hmr import Columns,chunks
from omega_r9_prune_clean import parse,sha
PIN="85580d99b0d71753e4a07f346e532c00eee9e886ff7943755fc2df0b12872af7"

def read_plan(plan):
    p=json.loads(plan.read_text());last=-1
    for v,id,q,a,b,aa,bb,method in p:
        if not (v>0 and 0<=q<900 and last<=a<b and method in ("row","symbolic")):raise ValueError("gap overlap or framing")
        for r in (aa,bb):
            if len(set(r))!=len(r) or any(not 0<=w<=900 or w==q for w in r):raise ValueError("invalid affine support")
        last=b
    return p

def read_proofs(row_input,row_check,exact_input,exact_check):
    r={};sy={}
    proofs={}
    for line in row_input.read_text().splitlines():
        p,q,n,*support=map(int,line.split())
        if len(support)!=n or len(set(support))!=n or q not in support or (p,q) in proofs:raise ValueError("invalid row equation")
        proofs[p,q]=frozenset(support)
    for line in row_check.read_text().splitlines():
        p,q,ok,n=map(int,line.split())
        if ok!=1 or (p,q) not in proofs or len(proofs[p,q])!=n or (p,q) in r:raise ValueError("failed/repeated row proof")
        r[p,q]=proofs[p,q]
    if set(r)!=set(proofs):raise ValueError("incomplete row proof")
    proofs={}
    for line in exact_input.read_text().splitlines():
        p,a,q,constant,n,*support=map(int,line.split())
        if len(support)!=n or len(set(support))!=n or q not in support or constant not in (0,1) or (p,q) in proofs:raise ValueError("invalid symbolic equation")
        proofs[p,q]=(a,frozenset(support+([900] if constant else [])))
    for line in exact_check.read_text().splitlines():
        if line.startswith("P "):
            _,a,p,q,ok,guard=line.split();a,p,q=map(int,(a,p,q))
            if ok!="1" or guard!="1" or (p,q) not in proofs or proofs[p,q][0]!=a or (p,q) in sy:raise ValueError("failed/repeated symbolic proof")
            sy[p,q]=proofs[p,q][1]
    if set(sy)!=set(proofs):raise ValueError("incomplete symbolic proof")
    return {"row":r,"symbolic":sy}

def emit(source,plan,row_input,row_proof,exact_input,exact_proof,out):
    if sha(source)!=PIN:raise ValueError("unrecognized frozen R39")
    if out.exists():raise ValueError("fresh output")
    c=Columns(source);p=read_plan(plan);passed=read_proofs(row_input,row_proof,exact_input,exact_proof)
    edits={k:(defaultdict(list),set()) for k in (1,5,6,7)};nx=ncx=0
    for v,id,q,a,b,aa,bb,m in p:
        if passed[m].get((a,q))!=frozenset(aa+[q]) or passed[m].get((b,q))!=frozenset(bb+[q]):raise ValueError("missing/mismatched independent equation replay")
        l,r=c.offsets(a),c.offsets(b)
        if l[-1] or r[-1]:raise ValueError("guard envelope")
        for cols,axis in (((7,),0),((5,6),1),((2,3,4),2)):
            if any((c.array[k][l[axis]:r[axis]]==q).any() for k in cols):raise ValueError("intervening target touch")
        for pos,off,support in ((a,l,aa),(b,r,bb)):
            for idx,w in enumerate(support):
                if w==900:
                    edits[1][0][pos].append((pos,idx,17));edits[7][0][off[0]].append((pos,idx,q));nx+=1
                else:
                    edits[1][0][pos].append((pos,idx,33))
                    edits[5][0][off[1]].append((pos,idx,w));edits[6][0][off[1]].append((pos,idx,q));ncx+=1
    counts=c.counts[:];counts[0]+=nx+ncx;counts[2]+=ncx;counts[3]+=nx;header=bytearray(c.header);struct.pack_into("<9Q",header,32,*counts)
    def stream(k):
        pos,size=c.sections[k]
        if k in edits:yield from chunks(c.array[k],*edits[k])
        else:
            with source.open("rb") as f:
                f.seek(pos)
                for j in range(0,size,1<<22):yield f.read(min(1<<22,size-j))
    with source.open("rb") as f,out.open("xb") as g:
        g.write(header);f.seek(104);g.write(f.read(c.endreg-104))
        for k,(pos,n) in sorted(c.sections.items(),key=lambda x:x[1][0]):
            if k in edits:n+=sum(map(len,edits[k][0].values()))*(1 if k==1 else 4)
            g.write(struct.pack("<QQ",k,n));written=0
            for bs in stream(k):g.write(bs);written+=len(bs)
            if written!=n:raise ValueError("column size")
    h,nc,er,sections,width=parse(out)
    if h!=header or nc!=counts or er!=c.endreg or width!=c.width:raise ValueError("header mismatch")
    with source.open("rb") as f,out.open("rb") as g:
        f.seek(104);g.seek(104)
        if f.read(er-104)!=g.read(er-104):raise ValueError("register mismatch")
        for k,(pos,size) in sorted(sections.items(),key=lambda x:x[1][0]):
            g.seek(pos);compared=0
            for bs in stream(k):
                if g.read(len(bs))!=bs:raise ValueError("column mismatch")
                compared+=len(bs)
            if compared!=size:raise ValueError("incomplete column")
    return {"source_sha256":PIN,"candidate_sha256":sha(out),"source_ops":c.counts[0],"candidate_ops":counts[0],"gaps":len(p),"added_cx":ncx,"added_x":nx,"critical_source_coords":sum(r[0] for r in p),"source_width":width,"readback":True}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("source","plan","row_input","row_proof","exact_input","exact_proof","out","receipt"):p.add_argument(name,type=Path)
    a=p.parse_args();d=emit(a.source,a.plan,a.row_input,a.row_proof,a.exact_input,a.exact_proof,a.out);a.receipt.write_text(json.dumps(d,indent=2)+"\n");print(json.dumps(d))
