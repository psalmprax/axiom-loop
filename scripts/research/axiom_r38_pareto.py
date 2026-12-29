"""Reproduce the strict local non-regression subset from the full R38 proof."""
import argparse
import gzip
import json
from pathlib import Path
from axiom_r38_virtual_predicate import Columns, events, prove_window, PIN
from omega_r9_prune_clean import sha

def select(source,proof,out_proposals,out_dead):
    if sha(source)!=PIN:raise ValueError("unrecognized R37 KMB")
    p=json.load(gzip.open(proof,"rt"));dead={r[0]:r for r in p["dead_outcomes"]}
    c=Columns(source)
    chosen=[];dr=[];saved=0
    for q,a,b,kind,cs,uses in p["accepted"]:
        row=q,a,b,kind,tuple(cs),uses
        e,_=prove_window(*row,events(c,a,b))
        old=len(e);new=sum(len(v) for v in e.values())
        if b-1 in dead:old+=1;new-=len(e[b-1])
        if new<old:
            chosen.append(row);saved+=old-new
            if b-1 in dead:dr.append(dead[b-1])
    with out_proposals.open("x") as f:
        for q,a,b,k,cs,u in chosen:f.write(" ".join(map(str,[q,a,b,k,17+16*len(cs),*cs,len(u),*u]))+"\n")
    with out_dead.open("x") as f:
        for r in dr:f.write(" ".join(map(str,r))+"\n")
    return {"selected":len(chosen),"dead":len(dr),"expected_instruction_reduction":saved}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for arg in ("source","proof","out_proposals","out_dead"):p.add_argument(arg,type=Path)
    a=p.parse_args();print(json.dumps(select(a.source,a.proof,a.out_proposals,a.out_dead)))
