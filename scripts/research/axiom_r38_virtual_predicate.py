"""Verify and emit stable-predicate elimination with exact dirty-target fanout.

Only a clean-start predicate with an unchanged defining support is admitted.
The measured branch is preserved, not sampled: HMR on zero followed by a
conditional predicate phase recreates the original signed Kraus operator.
"""
import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
from functools import lru_cache
import gzip
import json
from pathlib import Path
import struct
import numpy as np
from axiom_ir_r4_hmr import Columns, chunks
from omega_r9_prune_clean import parse, sha

PIN = "70be9a990ea9fb886132df460b72ab9a4803a5fd35a7ef3b50b6066fef5673ae"
ACOLS = {1:(7,),2:(5,6),3:(2,3,4),0:()}
PHASES={16,32,48}
TOGGLES={17,33,49}
SWAPS={34,50}

def event(op,qs=(),bit=None,guard=None,depth=0):
    return int(op),tuple(qs),bit,guard,depth

def events(columns, a, b):
    offs=list(columns.offsets(a)); out=[]
    for i in range(a,b):
        o=int(columns.array[1][i]); k=(o&48)//16
        q=tuple(int(columns.array[j][offs[k-1]]) for j in ACOLS[k])
        if k:offs[k-1]+=1
        bit=int(columns.array[8][offs[3]]) if o&64 else None
        guard=int(columns.array[9][offs[4]]) if o&128 else None
        offs[3]+=bool(o&64);offs[4]+=bool(o&128)
        out.append(event(o,q,bit,guard,offs[5]))
        offs[5]+=(o==129)-(o==1)
    return out

def writes(e):
    o,q,*_=e;b=o&127
    return set(q[-1:]) if b in TOGGLES|{80} else set(q[-2:]) if b in SWAPS else set()

def apply(e,x,phase):
    o,q=e; b=o&127
    if b in PHASES:phase ^= all(x>>j&1 for j in q)
    elif b in TOGGLES:
        if all(x>>j&1 for j in q[:-1]):x ^= 1<<q[-1]
    elif b in SWAPS:
        if (b==34 or x>>q[0]&1) and (x>>q[-2]^x>>q[-1])&1:
            x ^= (1<<q[-1])|(1<<q[-2])
    else:raise ValueError("unsupported signed gate")
    return x,phase

@lru_cache(maxsize=16384)
def commute_table(a,b,n):
    for x in range(1<<n):
        if apply(b,*apply(a,x,0)) != apply(a,*apply(b,x,0)):return False
    return True

def commute(a,b):
    if not set(a[1]).intersection(b[1]):return True
    if (b[0]&127)==80:return False
    if b[0]&127 not in PHASES|TOGGLES|SWAPS:return False
    wires={j:k for k,j in enumerate(dict.fromkeys(a[1]+b[1]))}
    return commute_table((a[0]&127,tuple(wires[j] for j in a[1])),
                         (b[0]&127,tuple(wires[j] for j in b[1])),len(wires))

def substitute(e,q,controls):
    o,qs,bit,guard,depth=e;b=o&127
    if b not in PHASES|TOGGLES or q not in qs or (b in TOGGLES and qs[-1]==q):
        raise ValueError("non-read predicate consumer")
    if b in TOGGLES:
        cs=tuple(sorted(set(controls)|set(qs[:-1])-{q}))
        if qs[-1] in cs:raise ValueError("predicate changes on consumer")
        if len(cs)>2:raise ValueError("too many controls")
        return event(17+16*len(cs)+(o&128),cs+(qs[-1],),bit,guard,depth)
    cs=tuple(sorted(set(controls)|set(qs)-{q}))
    if not 1<=len(cs)<=3:raise ValueError("unsupported phase arity")
    return event(16*len(cs)+(o&128),cs,bit,guard,depth)

def fanout(controls,targets,phase):
    # Arbitrary pivot value. The pre/post CX network conjugates a single
    # product toggle or phase into the requested shared-predicate vector.
    t=sorted(j for j,n in Counter(targets).items() if n%2)
    if not t:return []
    pivot=t[0]
    cx=[event(33,(j,pivot) if phase else (pivot,j)) for j in t[1:]]
    center=event(48 if phase else 49,tuple(controls)+(pivot,))
    return cx+[center]+cx[::-1]

def prove_window(q,a,b,kind,controls,uses,window):
    if len(window)!=b-a or not window:raise ValueError("window shape")
    d=window[0]; end=window[-1]
    if d!=event(17+16*len(controls),tuple(controls)+(q,)) or len(set(controls+(q,)))!=len(controls)+1:
        raise ValueError("definition")
    if kind=="ZERO":
        if end!=d:raise ValueError("closing inverse")
    elif kind=="HMR":
        if end!=event(80,(q,),end[2]):raise ValueError("closing measurement")
    else:raise ValueError("unsupported closure")
    real=[]; direct={}
    for i,e in enumerate(window[1:-1],a+1):
        if set(controls).intersection(writes(e)):raise ValueError("predicate operand write")
        if q in e[1]:
            real.append(i);direct[i]=substitute(e,q,controls)
    if real!=uses:raise ValueError("missing or extra consumers")
    edits={a:[],b-1:[]}
    if kind=="HMR":
        if not controls:raise ValueError("constant-phase correction not implemented")
        edits[b-1]=[end,event(128+16*len(controls),tuple(controls),None,end[2])]
    # For 2-control predicates, group a homogeneous unconditional fanout only.
    # Otherwise use pointwise substitutions and let cost admission decide.
    if len(controls)==2 and uses:
        mode={window[i-a][0] for i in uses}
        if mode in ({33},{32}) and all(window[i-a][4]==0 for i in uses):
            phase=mode=={32};first=uses[0]
            targets=[next(t for t in window[i-a][1] if t!=q) for i in uses]
            if not set(targets).intersection(controls):
                # Signed operator crossings checked against *every* retained
                # source event. Own original controls are replaced jointly.
                for i in uses:
                    for j in range(first,i):
                        if j not in direct and not commute(direct[i],window[j-a]):
                            raise ValueError("noncommuting fanout crossing")
                edits.update({i:[] for i in uses})
                edits[first]=fanout(controls,targets,phase)
                return edits,set(targets)
    edits.update({i:[d] for i,d in direct.items()})
    return edits,{t for i in uses for t in window[i-a][1] if t!=q}

def proposal_rows(path):
    for l in path.read_text().splitlines():
        q,a,b,kind,op,*tail=l.split()
        n=(int(op)&48)//16-1
        controls=tuple(map(int,tail[:n]));count=int(tail[n]);uses=list(map(int,tail[n+1:]))
        if len(uses)!=count:raise ValueError("proposal arity")
        yield int(q),int(a),int(b),kind,controls,uses

def scan_plan(columns, ledger, proposed):
    known={(int(q),int(a),int(b),kind) for q,a,b,kind in map(str.split,ledger.read_text().splitlines())}
    accepted=[]; reasons=Counter(); edits={}; old_counts=Counter();new_counts=Counter()
    active=[]
    for row in sorted(proposed,key=lambda r:(r[1],r[2],r[0])):
        q,a,b,kind,controls,uses=row
        if row[:4] not in known:raise ValueError("not a certified scratch interval")
        win=events(columns,a,b)
        try:
            candidate,targets=prove_window(*row,win)
        except ValueError as ex:reasons[str(ex)]+=1;continue
        old=Counter(win[i-a][0]&127 for i in candidate)
        new=Counter(e[0]&127 for p in candidate.values() for e in p)
        if sum(new[c] for c in (48,49,50))>sum(old[c] for c in (48,49,50)):
            reasons["costed gate regression"]+=1;continue
        # Simultaneous fanouts may share immutable controls but neither
        # targets nor virtual predicates; reject any dependence.
        active=[r for r in active if r[0]>a]
        own=set(controls)|targets|{q}
        if any((w&own or (targets|{q})&r) for _,w,r in active):
            reasons["overlapping transformed supports"]+=1;continue
        if set(candidate)&edits.keys():raise ValueError("overlapping edits")
        active.append((b,targets|{q},own))
        edits.update(candidate);accepted.append(row);old_counts.update(old);new_counts.update(new)
    return accepted,edits,old_counts,new_counts,reasons

def columns_for(e):
    o,q,bit,guard,_=e;k=(o&48)//16
    ans={1:o};ans.update(zip(ACOLS[k],q))
    if o&64:ans[8]=bit
    if o&128:ans[9]=guard
    return ans

def emit(columns,destination,edits):
    if destination.exists() or destination.resolve()==columns.path.resolve():raise ValueError("new candidate only")
    col_edits={j:(defaultdict(list),set()) for j in range(1,10)}
    delta=[0]*9
    for i,replace in sorted(edits.items()):
        off=columns.offsets(i);o=events(columns,i,i+1)[0]
        dest={1:i,2:off[2],3:off[2],4:off[2],5:off[1],6:off[1],7:off[0],8:off[3],9:off[4]}
        orig=columns_for(o)
        for k in orig:col_edits[k][1].add(dest[k])
        for z,e in enumerate(replace):
            for k,v in columns_for(e).items():
                col_edits[k][0][dest[k]].append((i,z,v))
    for k,(insert,remove) in col_edits.items():
        d=sum(map(len,insert.values()))-len(remove)
        delta[k-1]=d
    if delta[1]!=delta[2] or delta[1]!=delta[3] or delta[4]!=delta[5]:raise ValueError("arity delta")
    nc=columns.counts[:]
    for j,k in enumerate((1,2,5,7,8,9)):nc[j]+=delta[k-1]
    header=bytearray(columns.header);struct.pack_into("<9Q",header,32,*nc)
    def stream(k):
        if k in col_edits:
            yield from chunks(columns.array[k],*col_edits[k])
        else:
            pos,n=columns.sections[k]
            with columns.path.open("rb") as f:
                f.seek(pos)
                for i in range(0,n,1<<22):yield f.read(min(1<<22,n-i))
    with columns.path.open("rb") as f,destination.open("xb") as g:
        g.write(header);f.seek(104);g.write(f.read(columns.endreg-104))
        for k,(pos,n) in sorted(columns.sections.items(),key=lambda x:x[1][0]):
            n+=0 if k>9 else delta[k-1]*(1 if k==1 else 4)
            g.write(struct.pack("<QQ",k,n));written=0
            for z in stream(k):g.write(z);written+=len(z)
            if written!=n:raise ValueError("column size")
    h,nc2,er,sections,width=parse(destination)
    if h!=header or nc2!=nc or er!=columns.endreg or width!=columns.width:raise ValueError("header mismatch")
    with destination.open("rb") as f,columns.path.open("rb") as g:
        f.seek(104);g.seek(104)
        if f.read(er-104)!=g.read(er-104):raise ValueError("register bytes")
        for k,(pos,n) in sections.items():
            f.seek(pos);compared=0
            for block in stream(k):
                if f.read(len(block))!=block:raise ValueError("column readback")
                compared+=len(block)
            if compared!=n:raise ValueError("incomplete column")
    return {"source_sha256":sha(columns.path),"candidate_sha256":sha(destination),"source_operations":columns.counts[0],"candidate_operations":nc[0],"source_costed":columns.counts[1],"candidate_costed":nc[1],"width_header":width,"all_columns_read_back":True,"register_preserved":True}

def registered_bits(columns):
    with columns.path.open("rb") as f:
        f.seek(28);nr=struct.unpack("<I",f.read(4))[0];f.seek(104)
        bits=set()
        for _ in range(nr):
            k,n=struct.unpack("<QQ",f.read(16));d=f.read(n)
            sl,nv=struct.unpack_from("<II",d)
            if k or 8+sl+4*nv!=n:raise ValueError("register framing")
            bits.update(w for w in struct.unpack_from("<"+"I"*nv,d,8+sl) if not w>>31)
        if f.tell()!=columns.endreg:raise ValueError("register endpoint")
    return bits

def dead_proof(columns,accepted,edits,deadrows):
    """Independent column-level def/use replay, not the native state screen."""
    if len({h for h,_,_ in deadrows})!=len(deadrows):raise ValueError("duplicate dead HMR")
    mapping={r[2]-1:r for r in accepted if r[3]=="HMR"}
    cl_registered=registered_bits(columns)
    start=columns.offsets(min(h for h,_,_ in deadrows))
    prefixes={k:[p[k-5] for p in columns.prefix] for k in (8,9)}
    op=columns.array[1]
    def event_at(k,ordinal):
        block=bisect_right(prefixes[k],ordinal)-1
        left=block*columns.block
        part=op[left:left+columns.block]
        offsets=np.flatnonzero(part&(64 if k==8 else 128))
        return left+int(offsets[ordinal-prefixes[k][block]])
    for bit,group in group_by_bit(deadrows):
        if bit in cl_registered:raise ValueError("registered outcome is not dead")
        accesses={k:np.flatnonzero(columns.array[k][start[k-5]:]==bit)+start[k-5] for k in (8,9)}
        for h,c,_ in group:
            r=mapping[h];control=r[4]
            hrow=events(columns,h,h+1)[0];crow=events(columns,c,c+1)[0]
            if hrow!=event(80,(r[0],),bit) or crow[0]!=128+16*len(control) or crow[3]!=bit or crow[4] or set(crow[1])!=set(control) or not h<c:
                raise ValueError("bad correction metadata")
            if any(set(control)&writes(e) for e in events(columns,h+1,c)):raise ValueError("phase predicate changed")
            ho=columns.offsets(h);co=columns.offsets(c)
            ix=np.searchsorted(accesses[8],ho[3],side="right")
            if ix<len(accesses[8]):
                kill=event_at(8,int(accesses[8][ix]));e=events(columns,kill,kill+1)[0]
                if e[0] not in (64,65,80) or e[4] or e[2]!=bit:raise ValueError("not a definite overwrite")
            else:kill=len(op)
            gi=np.searchsorted(accesses[9],ho[4],side="left")
            if gi>=len(accesses[9]) or int(accesses[9][gi])!=co[4] or c>=kill:
                raise ValueError("correction not sole initial read")
            if gi+1<len(accesses[9]) and event_at(9,int(accesses[9][gi+1]))<kill:
                raise ValueError("outcome read after correction")
            if c in edits or h not in edits:raise ValueError("conflicting correction")
            edits[h]=[];edits[c]=[]
    return len(deadrows)

def group_by_bit(rows):
    groups=defaultdict(list)
    for row in rows:groups[row[2]].append(row)
    return sorted(groups.items())

def run(source,ledger,proposals,proof,out,candidate=None,deadfile=None):
    if sha(source)!=PIN:raise ValueError("unrecognized R37 KMB")
    import hashlib
    archive=Path(__file__).resolve().parents[2]/"docs/evidence/axiom-r37-decoder/final-lifetimes.tsv.gz"
    if hashlib.sha256(gzip.decompress(archive.read_bytes())).hexdigest()!=sha(ledger):raise ValueError("unrecognized clean ledger")
    cols=Columns(source)
    rows=list(proposal_rows(proposals)); accepted,edits,old,new,reasons=scan_plan(cols,ledger,rows)
    deadrows=[tuple(map(int,l.split())) for l in deadfile.read_text().splitlines()] if deadfile else []
    dead_count=dead_proof(cols,accepted,edits,deadrows) if deadrows else 0
    with gzip.open(proof,"wt") as f:json.dump({"accepted":accepted,"dead_outcomes":deadrows},f)
    out.write_text(json.dumps({"proposed":len(rows),"admitted":len(accepted),"dead_outcomes":dead_count,"closure_counts":dict(Counter(r[3] for r in accepted)),"old_ops":dict(old),"new_ops":dict(new),"rejections":dict(reasons),"source_sha256":sha(source),"ledger_sha256":sha(ledger),"proof_sha256":sha(proof),"emission":emit(cols,candidate,edits) if candidate else None},indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("source","ledger","proposals","proof","out"):p.add_argument(arg,type=Path)
    p.add_argument("--candidate",type=Path);p.add_argument("--deadfile",type=Path);a=p.parse_args()
    run(a.source,a.ledger,a.proposals,a.proof,a.out,a.candidate,a.deadfile)
