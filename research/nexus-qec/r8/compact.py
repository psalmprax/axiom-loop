"""Generate identical native noise schedule without Python unrolling.

The repeat body is transformed once, with exact qubit state at both
boundaries checked. Stim itself flattens the final circuit when requested.
"""
from collections import Counter
import itertools
import stim


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def optimized_compact(basis,d):
    src=stim.Circuit.generated("surface_code:rotated_memory_"+basis,
                              distance=d,rounds=d)
    ops=list(src)
    repeat=[i for i,a in enumerate(ops) if isinstance(a,stim.CircuitRepeatBlock)]
    require(len(repeat)==1,"one actual Stim repeat block")
    i=repeat[0]
    body=list(ops[i].body_copy())
    times=ops[i].repeat_count
    require(times==d-1,"round count")
    xs={t.value for a in ops[:i]+body if a.name=="H" for t in a.targets_copy()}
    active=set(src.get_final_qubit_coordinates())
    # H removal and native X reset/readout as in frozen R5.
    def native(ops):
        out=stim.Circuit()
        skip=False
        for a in ops:
            if skip:
                require(a.name=="TICK","H tick");skip=False;continue
            if a.name=="H":
                skip=True;continue
            if a.name in ("R","MR"):
                for isx,ts in itertools.groupby(a.targets_copy(),lambda t:t.value in xs):
                    out.append(a.name+("X" if isx else ""),[t.value for t in ts])
            else:out.append(a)
        require(not skip,"unmatched tick")
        return out

    used=set()
    finished=set()
    counts=Counter()
    def noisy(ideal):
        out=stim.Circuit()
        loc=Counter()
        for a in ideal:
            op=a.name
            if op=="TICK":
                idle=sorted(active-used-finished)
                if idle:
                    out.append("DEPOLARIZE1",idle,.001)
                    loc["idle_tick_locations"]+=len(idle)
                out.append(a);used.clear();loc["ticks"]+=1;continue
            if op in ("QUBIT_COORDS","DETECTOR","OBSERVABLE_INCLUDE","SHIFT_COORDS"):
                out.append(a);continue
            q=[t.value for t in a.targets_copy()]
            require(len(q)==len(set(q)) and not used.intersection(q),"tick occupancy")
            used.update(q)
            if op in ("R","RX"):
                out.append(a);out.append("X_ERROR" if op=="R" else "Z_ERROR",q,.001)
                loc["reset_locations"]+=len(q)
            elif op=="CX":
                out.append(a);out.append("DEPOLARIZE2",q,.001)
                loc["gate_2q_locations"]+=len(q)//2
            elif op in ("M","MX","MR","MRX"):
                out.append("X_ERROR" if op in ("M","MR") else "Z_ERROR",q,.001)
                loc["readout_locations"]+=len(q);out.append(a)
                if op in ("MR","MRX"):
                    out.append("X_ERROR" if op=="MR" else "Z_ERROR",q,.001)
                    loc["reset_locations"]+=len(q)
                else:finished.update(q)
            else:raise ValueError(op)
        require(out.without_noise()==ideal,"native noise identity")
        return out,loc
    a,ca=noisy(native(ops[:i]))
    before=(used.copy(),finished.copy())
    b,cb=noisy(native(body))
    require(before==(used,finished),"repeat state is not invariant")
    z,cz=noisy(native(ops[i+1:]))
    result=a+b*times+z
    totals={k:ca[k]+times*cb[k]+cz[k] for k in ("gate_1q_locations","gate_2q_locations",
            "idle_tick_locations","reset_locations","readout_locations","ticks")}
    return result,totals
