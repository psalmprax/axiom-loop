"""Actual archived rank42 field block, local rewrite and exact full 36-wire ANF."""
import argparse
import hashlib
import json
import random
from pathlib import Path
import compiler_backend as old
import compiler_r11 as r11
import structural as s


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def field_mul(a,b):
    # Independent shift/reduce over the pinned x^12 + x^6 + x^4 + x + 1.
    v=0
    for _ in range(12):
        if b&1:v^=a
        b>>=1;a<<=1
        if a&4096:a^=0x1053
    return v


def anf(gates):
    q=[{1<<i} for i in range(36)]
    for g in gates:
        if g[0]=='CX':q[g[2]]^=q[g[1]]
        elif g[0]=='CCX':
            _,a,b,c=g
            for x in q[a]:
                for y in q[b]:
                    m=x|y
                    if m in q[c]:q[c].remove(m)
                    else:q[c].add(m)
        else:raise ValueError('only literal CX/CCX')
        if any(len(x)>4096 for x in q):raise ValueError('ANF budget')
    return q


def expected():
    q=[{1<<i} for i in range(36)]
    for i in range(12):
        for j in range(12):
            v=field_mul(1<<i,1<<j)
            for k in range(12):
                if v>>k&1:q[24+k].add((1<<i)|(1<<(12+j)))
    return q


def counts(g):
    return {'cx':sum(x[0]=='CX' for x in g),'ccx':sum(x[0]=='CCX' for x in g),'gates':len(g),'wires':36,'ancilla':0}


def full_metrics(g):
    """Dependency depth on all 36 wires, explicit existing native lowering."""
    def depths(gates):
        ready=[0]*36;td=[0]*36
        for op,*q in gates:
            level=max(ready[i] for i in q)+1
            tlevel=max(td[i] for i in q)+int(op in ("T","TDG"))
            for i in q:ready[i]=level;td[i]=tlevel
        return max(ready),max(td)
    logical,_=depths(g);native=tuple(old.dl.lower_native(g));depth,tdepth=depths(native)
    return {**counts(g),"logical_depth":logical,"native_depth":depth,"native_t_depth":tdepth,
            "native_gates":len(native),"native_cx":sum(op=="CX" for op,*_ in native),
            "native_t":sum(op in ("T","TDG") for op,*_ in native)}


def execute(g,a,b,z):
    x=a|(b<<12)|(z<<24)
    for op,*q in g:
        v=(x>>q[0])&1
        if op=='CCX':v&=(x>>q[1])&1
        x^=v<<q[-1]
    return x


def optimize(g):
    current=tuple(g);records=[];inspections=0
    for generation in range(3):
        changed=False;i=0;out=[]
        while i<len(current):
            wires=set();j=i
            while j<len(current) and j-i<12:
                new=wires|set(current[j][1:])
                if len(new)>6:break
                wires=new;j+=1
            if j-i<3:out.append(current[i]);i+=1;continue
            w=sorted(wires);mp={q:k for k,q in enumerate(w)}
            local=tuple((op,*(mp[q] for q in qs)) for op,*qs in current[i:j]);p=old.Program('fieldwindow',len(w),local)
            baseline=old.metrics(p);selected=None;bestm=baseline
            for route,rows in itertools_candidates(p):
                if any(op not in ('CX','CCX') for op,*_ in rows):continue
                c=old.program(p,rows);m=old.metrics(c);inspections+=1
                if old.dominates(m,bestm):
                    # Signed full columns in local support (<=6), APEDP proof.
                    proof=old.fullproof(p,c);ind=r11.wide_independent(p,c)
                    selected=(c,route,proof,ind);bestm=m
            if selected:
                c,route,proof,ind=selected;new=tuple((op,*(w[q] for q in qs)) for op,*qs in c.gates)
                records.append({'generation':generation,'start':i,'end':j,'wire_map':w,'original':[list(x) for x in current[i:j]],
                                'selected':[list(x) for x in new],'route':route,'before':baseline,'after':bestm,'proof':proof,'independent':ind})
                out.extend(new);changed=True
                i=j
            else:
                # Slide by one to avoid arbitrarily missing cross-boundary windows.
                out.append(current[i]);i+=1
        current=tuple(out)
        if not changed:break
    return current,records,inspections


def itertools_candidates(p):
    yield from s.conjugate_candidates(p);yield from s.block_candidates(p)


def main():
    a=argparse.ArgumentParser();a.add_argument('--original',type=Path,required=True);a.add_argument('--incumbent',type=Path,required=True);a.add_argument('--out',type=Path,required=True)
    args=a.parse_args();original=json.loads(args.original.read_text());inc=json.loads(args.incumbent.read_text())['best_gates']
    def decode(rows):return tuple(('CX' if g[0]==33 else 'CCX',*g[1:]) for g in rows)
    a,b=decode(original),decode(inc)
    exp=expected();assert anf(a)==anf(b)==exp
    challenger,rows,checks=optimize(b);assert anf(challenger)==exp
    previous,trial=full_metrics(b),full_metrics(challenger)
    promoted=all(trial[k]<=previous[k] for k in previous) and trial!=previous
    c=challenger if promoted else b
    assert anf(c)==exp
    assert all(full_metrics(c)[k]<=previous[k] for k in previous)
    rng=random.Random(20270101483)
    for _ in range(256):
        x,y,z=(rng.randrange(4096) for _ in range(3))
        assert execute(c,x,y,z)==execute(b,x,y,z)==x|(y<<12)|((z^field_mul(x,y))<<24)
    report={'scope':'archived 889Q decoder rank42 GF4096 multiplication component only; no full 889/900Q splice, score or circuit replay',
            'modulus':0x1053,'original_sha256':sha(args.original),'incumbent_sha256':sha(args.incumbent),
            'original':full_metrics(a),'incumbent':previous,'challenger':trial,'selected':full_metrics(c),'global_pareto_promoted':promoted,'literal_selected':[list(x) for x in c],
            'actual_candidate_inspections':checks,'promoted_windows':len(rows),'proved_full_36_output_anf':True,
            'analytical_dirty_basis_domain':2**36,'fresh_literal_dirty_cases':256,'rows':rows}
    args.out.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print({k:v for k,v in report.items() if k not in ('literal_selected','rows')})
if __name__=='__main__':main()
