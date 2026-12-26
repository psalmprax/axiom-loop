"""Real KMX stream; compile bounded affine windows while copying all barriers.

Every distinct normalized window is independently scalar-certified before use.
Repeated windows transfer the certificate by exact wire renaming. No whole
circuit allocation/HMR/official verification or new submission is asserted.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import argparse,json,time,os,tempfile
from axiom_loop.research.omega_campaign import Campaign,costs
from axiom_loop.quantum.model import Circuit
from axiom_loop.quantum.verify import certify

ARITY={'X':1,'Z':1,'CX':2,'SWAP':2}

def study(path,width,output=None):
    start=time.perf_counter_ns();stats=Counter();old=sha256();new=sha256();block=[];used=set()
    stream=None;tmp=None
    if output is not None:
        output=Path(output)
        if output.exists() or output.resolve()==Path(path).resolve():raise ValueError('output must be a new file')
        fd,tmp=tempfile.mkstemp(prefix=output.name+'.',dir=output.parent);stream=os.fdopen(fd,'wb')
    def emit(raw):
        new.update(raw)
        if stream is not None:stream.write(raw)
    gaussian=Campaign(policy='gaussian');adaptive=Campaign(policy='adaptive',edge_budget=500000)
    @lru_cache(maxsize=32768)
    def run(n,gates):
        ref=Circuit(tuple(range(n)),(),gates);a=gaussian.run(ref);b=adaptive.run(ref)
        cand=Circuit.from_data(b['selected']);cert=certify(ref,cand,max_inputs=4)
        if cert.status!='EXACT':raise RuntimeError('invalid real-window candidate')
        stats['distinct_certificate_evaluations']+=1;stats['distinct_basis_checks']+=cert.assignments
        return a['selected_cost'],b['selected_cost'],cand.gates
    def flush():
        nonlocal block,used
        if not block:return
        stats['affine_windows']+=1;stats['window_source_gates']+=len(block)
        wires=tuple(sorted(used));rename={w:i for i,w in enumerate(wires)}
        gates=tuple((op,*(rename[q] for q in qs)) for _,op,qs in block);n=len(wires)
        src=costs(Circuit(tuple(range(n)),(),gates));a,b,cand=run(n,gates)
        stats['source_cnot_equiv']+=src[2];stats['gaussian_cnot_equiv']+=a[2];stats['adaptive_cnot_equiv']+=b[2]
        stats['gaussian_window_gates']+=a[3];stats['adaptive_window_gates']+=b[3]
        if b<src:
            stats['changed_windows']+=1
            for op,*qs in cand:emit((' '.join([op,*['q'+str(wires[q]) for q in qs]])+'\n').encode())
        else:
            for raw,_,_ in block:emit(raw)
        block=[];used=set()
    try:
        with Path(path).open('rb') as f:
            for raw in f:
                old.update(raw);stats['source_lines']+=1;t=raw.decode('ascii').split()
                if t and t[0] in ARITY and len(t)==ARITY[t[0]]+1 and all(x.startswith('q') and x[1:].isdigit() for x in t[1:]):
                    qs=tuple(int(x[1:]) for x in t[1:])
                    if len(set(qs))!=len(qs) or any(q>=width for q in qs):raise ValueError('malformed affine gate')
                    if len(used|set(qs))>4 or len(block)>=32:flush()
                    block.append((raw,t[0],qs));used.update(qs)
                else:flush();stats['unchanged_barrier_lines']+=1;emit(raw)
            flush()
        if stream is not None:
            stream.flush();os.fsync(stream.fileno());stream.close();os.link(tmp,output)
    finally:
        if stream is not None and not stream.closed:stream.close()
        if tmp is not None and os.path.exists(tmp):os.unlink(tmp)
    stats['saved_source_lines']=stats['window_source_gates']-stats['adaptive_window_gates'];stats['saved_toffoli_like']=0
    return dict(scope='real compiled module: affine windows only',source_sha256=old.hexdigest(),candidate_stream_sha256=new.hexdigest(),interface_width=width,metrics=dict(stats),graph_edge_work=adaptive.edge_work,cache=run.cache_info()._asdict(),elapsed_ns=time.perf_counter_ns()-start,full_circuit_verified=False,external_competition_verified=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('--width',type=int,required=True);p.add_argument('--output');a=p.parse_args();print(json.dumps(study(a.source,a.width,a.output),sort_keys=True))
