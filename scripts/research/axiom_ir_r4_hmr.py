"""Independent column-level proof and emission of early-HMR commutations.

The unconditional HMR on q producing b may cross complete guard scopes and
other gates only if no intervening quantum operand is q, no classical operand
or condition is b, and both endpoints have guard depth zero. Every reversed
pair is covered by the moved later event's source interval. Outcome events
are coupled by source identity, not by random-number draw order.
"""

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import hashlib
from itertools import pairwise
import json
from pathlib import Path
import struct
import numpy as np
from omega_r9_prune_clean import parse, sha

PIN="b0d6efe9c019cb80ab3f8efd3cade0ae501accecb15d67bd71b49908f8004637"
LEDGER="e076ac1a68d7bf4abe7db371d513e00965902734609ae6fdad14f65f2e3f4388"


class Columns:
    def __init__(self,path,block=1<<15):
        self.path=Path(path);self.block=block
        self.header,self.counts,self.endreg,self.sections,self.width=parse(self.path)
        self.array={k:np.memmap(self.path,mode="r",dtype="u1" if k==1 else "<u4",offset=pos,shape=(size//(1 if k==1 else 4),)) for k,(pos,size) in self.sections.items() if k<=9}
        p=[(0,0,0,0,0,0)]
        for start in range(0,len(self.array[1]),block):
            part=self.array[1][start:start+block]
            depth=np.cumsum(part==129)-np.cumsum(part==1)+p[-1][-1]
            if len(depth) and depth.min()<0:raise ValueError("bad source guard")
            p.append(tuple(a+b for a,b in zip(p[-1],self.count(part),strict=True)))
        if p[-1][-1] or tuple(p[-1][i] for i in range(5))!=tuple(len(self.array[k]) for k in (7,5,2,8,9)):
            raise ValueError("source operand/guard totals")
        self.prefix=p
    @staticmethod
    def count(part):
        return tuple(int(np.count_nonzero((part&48)==ar*16)) for ar in (1,2,3))+(int(np.count_nonzero(part&64)),int(np.count_nonzero(part&128)),int(np.count_nonzero(part==129))-int(np.count_nonzero(part==1)))
    def offsets(self,index):
        if not 0<=index<=len(self.array[1]):raise ValueError("bad coordinate")
        k=index//self.block
        return tuple(a+b for a,b in zip(self.prefix[k],self.count(self.array[1][k*self.block:index]),strict=True))
    def prove(self,old,dest,q,b):
        if not 0<=dest<old<len(self.array[1]) or int(self.array[1][old])!=80:
            raise ValueError("not an earlier unconditional HMR")
        left=self.offsets(dest);right=self.offsets(old)
        if left[-1] or right[-1]:raise ValueError("measurement moved into/out of guard")
        if int(self.array[7][right[0]])!=q or int(self.array[8][right[3]])!=b:
            raise ValueError("wrong measurement operands")
        for keys,arity in (((7,),0),((5,6),1),((2,3,4),2)):
            if any(np.any(self.array[k][left[arity]:right[arity]]==q) for k in keys):raise ValueError("intervening qubit hazard")
        if np.any(self.array[8][left[3]:right[3]]==b) or np.any(self.array[9][left[4]:right[4]]==b):
            raise ValueError("intervening classical/guard hazard")
        return left,right


def admit(columns, rows, proposed):
    ends={b-1:(q,a) for q,a,b,c in rows if c=="HMR"}
    accepted=[];offsets={};seen=set()
    for old,dest,q,b in proposed:
        if old in seen:raise ValueError("duplicate proposal")
        seen.add(old)
        if old not in ends or ends[old][0]!=q or not ends[old][1]<dest<old:
            raise ValueError("not a shorten-able certified HMR lifetime")
        offsets[old]=columns.prove(old,dest,q,b)
        accepted.append((old,dest,q,b))
    return sorted(accepted),offsets


def profile(rows):
    changes=Counter()
    for _,a,b,_ in rows:
        if not 0<=a<b:raise ValueError("empty interval")
        changes[a]+=1;changes[b]-=1
    live=peak=0;first=None;occupancy=Counter()
    for a,b in pairwise(sorted(changes)):
        live+=changes[a];occupancy[live]+=b-a
        if live>peak:peak=live;first=a
    return {"peak":peak,"earliest_peak":first,"peak_steps":occupancy[peak],"over49_steps":sum(v for k,v in occupancy.items() if k>49)}


def plan_profile(rows,accepted):
    moves={old:dest for old,dest,_,_ in accepted}
    # Conservative source-coordinate accounting: count moved HMR through the
    # insertion coordinate itself, even though it executes before that gate.
    shifted=[(q,a,moves[b-1]+1 if c=="HMR" and b-1 in moves else b,c) for q,a,b,c in rows]
    return profile(shifted)


def edits_for(plan,offsets):
    edits={k:(defaultdict(list),set()) for k in (1,7,8)}
    for old,dest,q,b in plan:
        left,right=offsets[old]
        for k,pos,orig,value in ((1,dest,old,80),(7,left[0],right[0],q),(8,left[3],right[3],b)):
            insert,remove=edits[k]
            insert[pos].append((dest,old,value))
            if orig in remove:raise ValueError("duplicate column deletion")
            remove.add(orig)
    return edits


def chunks(a,insert,remove,limit=1<<20):
    """Stable source-boundary insertion and source-index deletion."""
    def plain(lo,hi):
        for i in range(lo,hi,limit):yield a[i:min(i+limit,hi)].tobytes()
    at=0
    for pos in sorted(set(insert)|remove):
        if not at<=pos<=len(a) or (pos==len(a) and pos in remove):raise ValueError("bad column edit")
        yield from plain(at,pos)
        if pos in insert:
            yield np.array([v for _,_,v in sorted(insert[pos])],dtype=a.dtype).tobytes()
        at=pos+int(pos in remove)
    yield from plain(at,len(a))


def emit(columns,plan,offsets,destination):
    if destination.exists() or destination.resolve()==columns.path.resolve():raise ValueError("require new candidate")
    edits=edits_for(plan,offsets)
    def section_chunks(k):
        pos,size=columns.sections[k]
        if k in edits:return chunks(columns.array[k],*edits[k])
        def unmodified():
            with columns.path.open("rb") as f:
                f.seek(pos)
                for i in range(0,size,1<<22):yield f.read(min(1<<22,size-i))
        return unmodified()
    with columns.path.open("rb") as f,destination.open("xb") as g:
        g.write(f.read(columns.endreg))
        for k,(pos,size) in sorted(columns.sections.items(),key=lambda x:x[1][0]):
            g.write(struct.pack("<QQ",k,size))
            written=0
            for block in section_chunks(k):g.write(block);written+=len(block)
            if written!=size:raise ValueError("column size changed")
    h,counts,endreg,secs,width=parse(destination)
    if h!=columns.header or counts!=columns.counts or endreg!=columns.endreg or width!=columns.width or secs!=columns.sections:raise ValueError("candidate header/register/section mismatch")
    with destination.open("rb") as f,columns.path.open("rb") as g:
        if f.read(endreg)!=g.read(endreg):raise ValueError("header or register differs")
        for k,(pos,size) in secs.items():
            f.seek(pos);compared=0
            for block in section_chunks(k):
                if f.read(len(block))!=block:raise ValueError("column readback mismatch")
                compared+=len(block)
            if compared!=size:raise ValueError("column incomplete")
    return sha(destination)


def study(source,ledger,proposals,planfile,candidate=None):
    if (sha(source),sha(ledger))!=(PIN,LEDGER):raise ValueError("unrecognized exact R3 source or ledger")
    rows=[(int(q),int(a),int(b),c) for q,a,b,c in map(str.split,ledger.read_text().splitlines())]
    proposed=[tuple(map(int,row.split())) for row in proposals.read_text().splitlines()]
    columns=Columns(source)
    accepted,offsets=admit(columns,rows,proposed)
    with planfile.open("x") as f:
        for row in accepted:print(*row,sep="\t",file=f)
    r={"scope":"exact signed branchwise disjoint HMR commutation; outcomes by event identity, not seeded draw order",
       "source_sha256":PIN,"ledger_sha256":LEDGER,"plan_sha256":sha(planfile),"moves":len(accepted),
       "total_advanced_positions":sum(a-b for a,b,_,_ in accepted),"baseline":profile(rows),"conservative_source_coordinate_profile":plan_profile(rows,accepted),
       "source_operations":len(columns.array[1]),"source_width":columns.width,"changed_sections":[1,7,8]}
    print(json.dumps(r),flush=True)
    if candidate is not None:
        r["candidate_sha256"]=emit(columns,accepted,offsets,candidate)
        r["column_readback_verified"]=True
    return r


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("source","ledger","proposals","plan","receipt"):p.add_argument(name,type=Path)
    p.add_argument("--candidate",type=Path);a=p.parse_args()
    r=study(a.source,a.ledger,a.proposals,a.plan,a.candidate)
    with a.receipt.open("x") as f:json.dump(r,f,indent=2);f.write("\n")
    print(json.dumps(r),flush=True)
