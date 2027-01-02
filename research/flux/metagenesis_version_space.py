"""Finite conditional version-space discovery: smaller evidence cost, stronger caveat.

All deterministic binary Moore machines with <=3 reachable states, canonicalized
by exact partition refinement. The finite family is explicit and defeasible.
Selecting one family member is not a proof of the hidden device's state bound.
"""
from functools import lru_cache
from itertools import product
from metagenesis import Moore,ExactAccess,EvidenceLimit

ALPHA=(0,1)

def canonical(outputs,transitions):
    """Canonical minimal reachable Moore machine by partition refinement."""
    n=len(outputs);cls=tuple(outputs)
    while True:
        ranks={};next_cls=[]
        for i in range(n):
            key=(outputs[i],tuple(cls[j] for j in transitions[i]))
            next_cls.append(ranks.setdefault(key,len(ranks)))
        nc=tuple(next_cls)
        if all((cls[i]==cls[j])==(nc[i]==nc[j]) for i in range(n) for j in range(n)):
            cls=nc;break
        cls=nc
    reps={}
    for i,c in enumerate(cls):reps.setdefault(c,i)
    todo=[cls[0]];ids={todo[0]:0};out=[];tr=[]
    for c in todo:
        i=reps[c];out.append(outputs[i]);row=[]
        for j in transitions[i]:
            nxt=cls[j]
            if nxt not in ids:ids[nxt]=len(todo);todo.append(nxt)
            row.append(ids[nxt])
        tr.append(tuple(row))
    return Moore(ALPHA,tuple(out),tuple(tr))

@lru_cache(maxsize=1)
def family():
    models=set()
    for n in range(1,4):
        for flat in product(range(n),repeat=2*n):
            tr=tuple(flat[2*i:2*i+2] for i in range(n))
            for out in product(range(2),repeat=n):models.add(canonical(out,tr))
    return tuple(sorted(models,key=lambda m:(len(m.outputs),m.outputs,m.transitions)))

@lru_cache(maxsize=1)
def experiment_masks():
    # Product bound <= 3*3=9 states: distinct members must have a witness word
    # of length <=8. This identifies the finite family, not unknown devices.
    models=family();patterns={}
    for n in range(9):
        for word in product(ALPHA,repeat=n):
            mask=sum(1<<i for i,m in enumerate(models) if m.predict(word))
            # Retain shortest lexicographic witness per binary partition.
            patterns.setdefault(mask,word)
    return tuple((w,m) for m,w in patterns.items())

def conditional_discovery(access: ExactAccess, validation_horizon=3):
    all_models=family();pool=(1<<len(all_models))-1
    selected=[];candidate=None;horizon=-1
    try:
        while pool.bit_count()>1:
            choices=[]
            for w,mask in experiment_masks():
                left=pool&mask;right=pool&~mask
                if left and right:choices.append((max(left.bit_count(),right.bit_count()),len(w),w,mask))
            if not choices:raise AssertionError("finite family has indistinguishable distinct members")
            _,_,word,mask=min(choices)
            bit=access(word);selected.append((word,bit))
            if bit not in (0,1):return {"status":"REFUSE_DOMAIN","model":None,"tested_horizon":-1,"reads":access.reads,"discovery_reads":len(selected)}
            pool=pool&mask if bit else pool&~mask
            if not pool:return {"status":"REFUTE_FAMILY","model":None,"tested_horizon":-1,"reads":access.reads,"discovery_reads":len(selected)}
        candidate=all_models[pool.bit_length()-1]
        # Independent coverage test, reuse queried cells but never hide mismatch.
        for n in range(validation_horizon+1):
            for word in product(ALPHA,repeat=n):
                bit=access(word)
                if candidate.predict(word)!=bit:
                    return {"status":"REFUTE_FAMILY","model":None,"tested_horizon":horizon,"reads":access.reads,"discovery_reads":len(selected),"witness":word}
            horizon=n
        return {"status":"CONDITIONAL_FAMILY","model":candidate,"tested_horizon":horizon,
                "reads":access.reads,"discovery_reads":len(selected),"family_size":len(all_models)}
    except EvidenceLimit as e:
        return {"status":"ABSTAIN","model":None,"tested_horizon":horizon,"reads":access.reads,"discovery_reads":len(selected),"reason":str(e)}
