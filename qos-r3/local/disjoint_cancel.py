"""Linear-time exact inverse-pair removal through disjoint operations.

The pass deliberately cannot change the gate semantics or width. The caller
must independently certify the entire candidate before accepting it.
"""
from collections import Counter

SELF_INVERSE={"X","CX","CCX","SWAP"}
def reduce(circuit):
    """Cancel inverse classical gates with disjoint intervening supports."""
    gates=circuit["gates"]
    last={}
    active=[]; previous=[]; keys=[]; cancelled=Counter()
    for gate in gates:
        op,*w=gate
        wires=tuple(w)
        # Exact commutative control-order symmetry of CCX and SWAP.
        k=(op,*sorted(wires)) if op=="SWAP" else (op,*sorted(wires[:2]),wires[2]) if op=="CCX" else tuple(gate)
        cand=last.get(wires[0]) if wires else None
        if op in SELF_INVERSE and cand is not None and keys[cand]==k and all(last.get(q)==cand for q in wires):
            active[cand]=None;cancelled[op]+=2
            for q,v in previous[cand].items():
                if v is None:last.pop(q,None)
                else:last[q]=v
        else:
            pos=len(active);active.append(gate.copy());keys.append(k)
            previous.append({q:last.get(q) for q in wires})
            for q in wires:last[q]=pos
    out={**circuit,"gates":[g for g in active if g is not None],"measure":list(circuit["measure"])}
    return {"circuit":out,"receipt":{"version":"qos.disjoint-inverse.v1","removed":sum(cancelled.values()),"removed_by_gate":dict(cancelled),"scope":"classical involutions separated only by commuting disjoint-support operations; caller verifies entire candidate"}}
