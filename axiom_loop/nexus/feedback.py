"""Build a guarded feedback corpus without burning evaluation holdouts.

A benchmark receipt is evidence, not automatically a training example. Every
example is explicitly designated development or evaluation in a frozen split.
No model weights are updated by this module.
"""
from __future__ import annotations
from .contract import content_id,validate_problem,validate_candidate,validate_receipt

def build_feedback(records:list[dict], frozen_evaluation:list[str], *, verified_receipt_ids:list[str]|None=None)->dict:
    if type(records) is not list or type(frozen_evaluation) is not list:
        raise ValueError("expected lists")
    if len(set(frozen_evaluation))!=len(frozen_evaluation):
        raise ValueError("duplicate holdout IDs")
    eval_ids=set(frozen_evaluation)
    trusted=set(verified_receipt_ids or [])
    if any(type(x) is not str or len(x)!=64 or any(ch not in "0123456789abcdef" for ch in x) for x in eval_ids|trusted):
        raise ValueError("invalid content address")
    seen=set();training=[];quarantine=[]
    for row in records:
        if set(row)!={"problem","candidate","receipt","split"}:
            raise ValueError("feedback row fields")
        p=validate_problem(row["problem"])
        c=validate_candidate(row["candidate"],p)
        r=validate_receipt(row["receipt"],p,c)
        # Bind to semantics as well as document identity. A renamed provenance
        # record cannot turn the same disclosed problem inputs into fresh data.
        pid=content_id(p)
        key=problem_key(p)
        cid=content_id(c)
        if cid in seen:
            continue
        seen.add(cid)
        if row["split"] not in ("development","evaluation"):
            raise ValueError("explicit split required")
        reason=None
        if row["split"]=="evaluation" or pid in eval_ids or key in eval_ids:
            reason="holdout_quarantined"
            if row["split"]=="evaluation" and pid not in eval_ids and key not in eval_ids:
                raise ValueError("evaluation item absent from frozen split")
        elif r["status"]!="pass":
            reason="verification_not_passed"
        elif content_id(r) not in trusted:
            reason="untrusted_receipt"
        # Proposal-to-verifier independence and exact source claims are
        # structurally checked by the contract. Runtime source bytes are checked
        # by the coordinator. This does not certify external dataset truth.
        out={"problem_id":pid,"semantic_key":key,"candidate_id":cid,"receipt_id":content_id(r)}
        if reason:
            quarantine.append({**out,"reason":reason})
        else:
            training.append({**out,"problem":p,"candidate":c,"receipt":r})
    return {"schema":"axiom-nexus-feedback/1","training":training,"quarantine":quarantine,
            "frozen_evaluation":sorted(eval_ids),"trusted_receipt_count":len(trusted),"weights_changed":False}

def problem_key(p:dict)->str:
    return content_id({k:p[k] for k in ("domain","inputs","units")})
