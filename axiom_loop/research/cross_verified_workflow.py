"""Finite research coordinator; immutable domain judges, no automatic promotion.

The same hash-chained AXIOM-LOOP ledger coordinates two distinct domains.
Candidates are only allowlisted recipe names, not code, weights or permissions.
"""
from __future__ import annotations
from copy import deepcopy
from dataclasses import dataclass
from typing import Callable
from axiom_loop.core import Ledger, FrozenHoldout, IntegrityError, digest

@dataclass(frozen=True)
class Domain:
    name:str
    recipes:tuple[str,...]
    initial:str
    evaluate:Callable
    compare:Callable
    key:Callable=digest
    def validate(self):
        if not self.recipes or len(set(self.recipes))!=len(self.recipes) or self.initial not in self.recipes:raise ValueError("invalid registered recipe list")

def run_review(domains,development,holdout_factory,ledger,check_pins,*,rounds=2,pin_record=None):
    """Fixed two-round offline pilot; selection uses only disclosed development.

    Each candidate is replayed on an untouched sealed panel exactly once per
    round. The returned research incumbent is not a deployment or certification.
    Domain-specific verdicts are never pooled or traded.
    """
    if type(rounds) is not int or not 1<=rounds<=2:raise ValueError("finite review limit")
    if ledger.records():raise IntegrityError("review requires a new ledger")
    names=[d.name for d in domains]
    if len(set(names))!=len(names) or set(development)!=set(names):raise ValueError("invalid domain configuration")
    for d in domains:d.validate()
    development={name:tuple(deepcopy(tuple(rows))) for name,rows in development.items()}
    if any(not rows for rows in development.values()):raise ValueError("empty development panel")
    current={d.name:d.initial for d in domains}
    seen={d.name:set(d.key(task) for task in development[d.name]) for d in domains}
    archive=[];check_pins()
    ledger.append("research_run",{"round_limit":rounds,"domains":{d.name:{"recipes":d.recipes,"initial":d.initial} for d in domains},"promotion":False,"pins":pin_record})
    for step in range(rounds):
        check_pins();chosen={};dev_receipts={};dev_choices={}
        for d in domains:
            rows=development[d.name];baseline=current[d.name]
            results={recipe:d.evaluate(recipe,deepcopy(rows)) for recipe in d.recipes}
            scores={r:d.compare(results[baseline],v) for r,v in results.items()}
            eligible=[r for r in d.recipes if r!=baseline and scores[r]["eligible"]]
            # compare() provides a domain-specific deterministic lexicographic
            # score. A rejected recipe can never win on another domain's score.
            candidate=min(eligible,key=lambda r:tuple(scores[r]["rank"]),default=baseline)
            chosen[d.name]=candidate;dev_receipts[d.name]=results;dev_choices[d.name]=scores
        ledger.append("development_selection",{"round":step+1,"parent":current,"selected":chosen,"scores":dev_choices})
        decisions={}
        for d in domains:
            rows=tuple(deepcopy(tuple(holdout_factory(d.name,step,frozenset(seen[d.name])))))
            if not rows:raise IntegrityError("empty holdout panel")
            sealed=FrozenHoldout.freeze(d.name,rows,d.key);sealed.assert_disjoint(seen[d.name]);sealed.check()
            seen[d.name].update(sealed.keys);check_pins()
            ledger.append("sealed_holdout",{"round":step+1,"domain":d.name,"seal":sealed.seal,"cases":len(rows)})
            parent=current[d.name];candidate=chosen[d.name]
            base=d.evaluate(parent,deepcopy(rows))
            result=base if candidate==parent else d.evaluate(candidate,deepcopy(rows))
            sealed.check();check_pins()
            score=d.compare(base,result)
            accepted=candidate!=parent and score["eligible"]
            if accepted:current[d.name]=candidate
            record={"domain":d.name,"parent":parent,"candidate":candidate,"research_accepted":accepted,"holdout_seal":sealed.seal,"gate":score,"base":base,"candidate_result":result,"production_promotion":False}
            ledger.append("research_decision",{**{k:v for k,v in record.items() if k not in ("base","candidate_result")},"base_digest":digest(base),"candidate_digest":digest(result)})
            decisions[d.name]=record
            # A used panel is development only in later rounds, never reused as holdout.
            development[d.name]=tuple(rows)
        archive.append({"round":step+1,"development":dev_receipts,"development_scores":dev_choices,"decisions":decisions,"research_incumbents":dict(current)})
    check_pins();ledger.append("research_complete",{"research_incumbents":current,"production_promotion":False})
    return {"rounds":archive,"research_incumbents":current,"ledger_head":ledger.verify(),"production_promotion":False}
