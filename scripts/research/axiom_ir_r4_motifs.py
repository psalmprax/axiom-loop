"""Structural fingerprints of actual repeated R3 HMR lifetimes.

A full-window fingerprint binds every opcode, guard and operand equality under
separate registered/scratch/classical first-occurrence renaming. It is not a
proof of interchangeability: boundary state and external guards still matter.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import struct
import numpy as np
from axiom_ir_r4_hmr import Columns, PIN, LEDGER
from omega_r9_prune_clean import sha
from axiom_loop.ir.pressure import verify_pressure


def fingerprints(columns,lo,hi,target,fixed=840):
    left=columns.offsets(lo);right=columns.offsets(hi);part=columns.array[1][lo:hi]
    c1,c2,c3,cb,cc=left[:5];depth=left[-1];touch_depth=depth
    groups={0:(),1:(7,),2:(5,6),3:(2,3,4)};ordinal=[0,c1,c2,c3]
    qr={};qs={target:0};br={};tq={target:0};tb={}
    full=hashlib.sha256(struct.pack("<QQ",hi-lo,depth));touch=hashlib.sha256(struct.pack("<QQ",hi-lo,depth))
    touched=0;counts=Counter();guarded=0
    def canon(w,reg,scratch):
        if w<fixed:return 0x40000000+reg.setdefault(w,len(reg))
        return scratch.setdefault(w,len(scratch))
    # Full trace: exact relative positions, operand roles and all guard/bit events.
    for i,op_ in enumerate(part):
        op=int(op_);ar=(op&48)//16;wires=[int(columns.array[k][ordinal[ar]]) for k in groups[ar]];ordinal[ar]+=1
        b=int(columns.array[8][cb]) if op&64 else None;c=int(columns.array[9][cc]) if op&128 else None;cb+=bool(op&64);cc+=bool(op&128)
        vals=[canon(w,qr,qs) for w in wires];bv=br.setdefault(b,len(br)) if b is not None else 0xffffffff;cv=br.setdefault(c,len(br)) if c is not None else 0xffffffff
        full.update(struct.pack("<B5I",op,*(vals+[0xffffffff]*(3-ar)),bv,cv))
        if target in wires:
            vals=[tq.setdefault(w,len(tq))+(0x40000000 if w<fixed else 0) for w in wires]
            bv=tb.setdefault(b,len(tb)) if b is not None else 0xffffffff;cv=tb.setdefault(c,len(tb)) if c is not None else 0xffffffff
            touch.update(struct.pack("<QIB5I",i,depth,op,*(vals+[0xffffffff]*(3-ar)),bv,cv));touched+=1;counts[op]+=1;guarded+=bool(depth or op&128)
        depth+=int(op==129)-int(op==1)
    if ordinal[1:]!=list(right[:3]) or cb!=right[3] or cc!=right[4] or depth!=right[-1]:raise ValueError("fingerprint column traversal drift")
    return {"full":full.hexdigest(),"touch":touch.hexdigest(),"touches":touched,"guarded_touches":guarded,"touch_opcode_counts":dict(counts)}


def study(source,ledger,pressure,min_frequency=40,max_lifetime=100000):
    if (sha(source),sha(ledger))!=(PIN,LEDGER):raise ValueError("unrecognized R3 source/ledger")
    rows=[(int(q),int(a),int(b),c) for q,a,b,c in map(str.split,ledger.read_text().splitlines())]
    witness=next(r["witness"] for r in json.loads(pressure.read_text())["rows"] if r["mode"]=="dedicated" and r["scratch_cap"]==49)
    verify_pressure([(a,b) for _,a,b,_ in rows],[],49,witness)
    counts=Counter(b-a for i in witness["disturbed"] for q,a,b,c in [rows[i]])
    columns=Columns(source);out=[]
    for i in witness["disturbed"]:
        q,a,b,c=rows[i]
        if counts[b-a]<min_frequency or b-a>max_lifetime:continue
        out.append({"ledger_row":i,"q":q,"start":a,"end":b,"close":c,**fingerprints(columns,a,b,q)})
    def groups(key):
        by=defaultdict(list)
        for row in out:by[row[key]].append(row["ledger_row"])
        return [{"digest":h,"members":m} for h,m in sorted(by.items(),key=lambda x:(-len(x[1]),x[0]))]
    return {"scope":"exact structural fingerprints under local wire renaming; not semantic equivalence or synthesized replacement",
            "source_sha256":PIN,"ledger_sha256":LEDGER,"selection_rule":{"minimum_duration_frequency":min_frequency,"maximum_lifetime":max_lifetime},"selected":len(out),"rows":out,"touch_groups":groups("touch"),"full_groups":groups("full")}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("source","ledger","pressure","receipt"):p.add_argument(name,type=Path)
    a=p.parse_args();r=study(a.source,a.ledger,a.pressure)
    with a.receipt.open("x") as f:json.dump(r,f,separators=(",",":"));f.write("\n")
    print({"selected":r["selected"],"touch_classes":[len(x["members"]) for x in r["touch_groups"]],"full_classes":[len(x["members"]) for x in r["full_groups"]]},flush=True)
