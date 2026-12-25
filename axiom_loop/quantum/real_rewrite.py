"""Conservative exact local optimization of R20 KMX arithmetic cores.

Conditional/classical/measurement gates are opaque barriers. All local
equivalence certificates quantify every assignment of referenced wires;
no zero assumptions and phase accounted in monomial gates. The complete
DKI decoder is NOT synthesized here.
"""
import argparse,json,hashlib,time
from pathlib import Path
from .model import Circuit,objective,resources,ARITY
from .synthesis import discovery,compile_update,simplify,Unsupported
from .verify import certify
from .controller import atomic

def parse(line):
    a=line.split()
    if not a or a[0] not in ARITY or len(a)!=1+ARITY[a[0]]:return None
    if not all(x.startswith('q') and x[1:].isdigit() for x in a[1:]):return None
    q=tuple(int(x[1:]) for x in a[1:])
    if len(set(q))!=len(q):return None
    if a[0] in ('CCX',):q=tuple(sorted(q[:2]))+q[2:]
    if a[0] in ('CZ','CCZ','SWAP'):q=tuple(sorted(q))
    return (a[0],*q)

def emit(g):return ' '.join((g[0],*(f'q{x}' for x in g[1:])))

def access(g):
    op,*q=g
    if op=='SWAP':return set(q),set(q),False
    if op in ('X','CX','CCX'):return set(q[:-1]),{q[-1]},True
    return set(q),set(),True
def commute(a,b):
    ra,wa,xa=access(a);rb,wb,xb=access(b)
    return not(wa&rb or wb&ra or (wa&wb and not(xa and xb)))

def cancellation(lines):
    # Buffer of at most 64 gates; no reorder except commuting cancellation.
    out=[];buf=[];proofs=[]
    def flush():
        out.extend(emit(g) for g in buf);buf.clear()
    for line in lines:
        g=parse(line)
        if g is None:flush();out.append(line);continue
        found=False
        for j in range(len(buf)-1,-1,-1):
            h=buf[j]
            if h==g:
                # g commutes with each intervening gate; g^2=I including phase.
                proofs.append(dict(gate=g,crossed=buf[j+1:]))
                del buf[j];found=True;break
            if not commute(g,h):break
        if not found:buf.append(g)
        if len(buf)>64:out.append(emit(buf.pop(0)))
    flush();return out,proofs

def synthesis_pass(lines,max_attempts):
    gs=[parse(l) for l in lines];out=[];proof=[];attempts=0;i=0
    while i<len(gs):
        if attempts>=max_attempts:out.extend(lines[i:]);break
        if gs[i] is None or gs[i][0] not in ('CCX','CX'):out.append(lines[i]);i+=1;continue
        # Require a nearby second nonlinear gate; do not enumerate all linear-only regions.
        if not any(g and g[0]=='CCX' for g in gs[i:min(i+14,len(gs))]):out.append(lines[i]);i+=1;continue
        support=set();ncc=0;ends=[]
        for j in range(i,min(i+28,len(gs))):
            g=gs[j]
            if g is None:break
            support.update(g[1:])
            if len(support)>9:break
            ncc+=g[0]=='CCX'
            if ncc>=2:ends.append(j+1)
        chosen=None
        for end in reversed(ends[-5:]):
            gates=tuple(gs[i:end]);w=tuple(sorted({q for g in gates for q in g[1:]}))
            c=Circuit(w,(),gates)
            try:inv,ts=discovery(c)
            except Unsupported:continue
            attempts+=1
            if attempts>max_attempts:break
            paths=[()]+[((a,b),) for a in range(len(ts)) for b in range(len(ts)) if a!=b][:6]
            best=c
            for path in paths:
                for method in ('rank','joint'):
                    try:d=compile_update(c,inv,ts,path,method=method)
                    except (ValueError,Unsupported):continue
                    if resources(d)['toffoli']<resources(best)['toffoli']:best=d
            if best.id!=c.id and resources(best)['toffoli']<resources(c)['toffoli']:
                cert=certify(c,best)
                if cert.status!='EXACT':raise ArithmeticError("local falsification")
                chosen=(end,c,best,cert);break
        if chosen:
            end,c,best,cert=chosen;proof.append(dict(start=i,stop=end,reference=c.data(),candidate=best.data(),certificate=cert.data()))
            out.extend(emit(g) for g in best.gates);i=end
        else:out.append(lines[i]);i+=1
    return out,proof,attempts

def stats(lines):
    return dict(instructions=len(lines),ccx=sum(l.startswith('CCX ') for l in lines),hms=sum(l.startswith('HMR ') for l in lines))

def optimize(source,dest,receipt,max_attempts=100):
    lines=Path(source).read_text().splitlines();st=time.perf_counter()
    mid,proofs=cancellation(lines)
    for p in proofs:
        g=tuple(p['gate']);assert all(commute(g,h) for h in p['crossed'])
    after,proof,attempts=synthesis_pass(mid,max_attempts)
    # Re-run cancellation simplifier to remove newly adjacent involutions.
    final,p2=cancellation(after)
    for p in p2:assert all(commute(p['gate'],h) for h in p['crossed'])
    dst=Path(dest);dst.write_text('\n'.join(final)+'\n')
    record=dict(source_sha256=hashlib.sha256(Path(source).read_bytes()).hexdigest(),
      candidate_sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),source=stats(lines),after_cancellation=stats(mid),candidate=stats(final),
      global_width_unchanged=True,local_attempts=attempts,commutation_cancellations=proofs,second_cancellations=p2,exact_local_rewrites=proof,
      seconds=time.perf_counter()-st)
    atomic(receipt,record)
    print(json.dumps({k:v for k,v in record.items() if not isinstance(v,list)},indent=2),flush=True)
    return record

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('dest');p.add_argument('receipt');p.add_argument('--attempts',type=int,default=100)
    a=p.parse_args();optimize(a.source,a.dest,a.receipt,a.attempts)
