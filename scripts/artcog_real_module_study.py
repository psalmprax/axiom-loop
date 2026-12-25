"""Conservative real KMX module screen; barriers remain byte-identical.

No measurement semantics inferred. On changed monomial windows independently
verify all states of the local active coordinates before counting savings.
"""
from collections import Counter
from pathlib import Path
import argparse, hashlib, json
from axiom_loop.quantum.verified_resource_portfolio import MONOMIAL,cancel_commuting_involutions,verify_local_candidate
from axiom_loop.quantum.resource_portfolio import TOFFOLI_LIKE

def study(path,width):
    stats=Counter(); block=[]; used=set(); source_hash=hashlib.sha256(); candidate_hash=hashlib.sha256()
    def flush():
        nonlocal block,used
        if not block:return
        stats['windows']+=1
        gates=[g for _,g in block]
        optimized=cancel_commuting_involutions(gates,width)
        if len(optimized)<len(gates):
            active=sorted(used); remap={q:i for i,q in enumerate(active)};n=max(1,len(active))
            def compact(gs):return tuple((op,tuple(remap[q] for q in qs),b,c) for op,qs,b,c in gs)
            c=dict(width=n,encode=(),decode=(),operations=compact(optimized),input_physical_to_original=tuple(range(n)),output_physical_to_original=tuple(range(n)))
            v=verify_local_candidate(n,(),compact(gates),c)
            stats['basis_checks']+=v['basis_assignments'];stats['changed_windows']+=1
            stats['saved_operations']+=len(gates)-len(optimized)
            stats['saved_toffoli_like']+=sum(g[0] in TOFFOLI_LIKE for g in gates)-sum(g[0] in TOFFOLI_LIKE for g in optimized)
            for op,qs,_,_ in optimized:
                candidate_hash.update((' '.join([op,*['q'+str(q) for q in qs]])+'\n').encode())
        else:
            for raw,_ in block:candidate_hash.update(raw)
        block=[];used=set()
    with Path(path).open('rb') as f:
        for raw in f:
            source_hash.update(raw);stats['source_lines']+=1;t=raw.decode('ascii').split()
            if t and t[0] in MONOMIAL and all(x.startswith('q') and x[1:].isdigit() for x in t[1:]):
                q=tuple(int(x[1:]) for x in t[1:]);g=(t[0],q,None,None)
                if len(used|set(q))>12 or len(block)>=32:flush()
                block.append((raw,g));used.update(q)
            else:
                flush();stats['barrier_lines']+=1;candidate_hash.update(raw)
        flush()
    return dict(scope='real module local window screen',source_sha256=source_hash.hexdigest(),candidate_stream_sha256=candidate_hash.hexdigest(),interface_width=width,metrics=dict(stats),full_circuit_verified=False,competition_promotion=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('--width',type=int,required=True);a=p.parse_args();print(json.dumps(study(a.source,a.width),sort_keys=True))
