"""Opt-in experimental policy replay and content-bound discovery receipts.

No production promotion path or scientific referee override.
"""
from hashlib import sha256
from itertools import combinations
import json
from math import isfinite


def _digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def policy_replay(train, evaluation, budget=1):
    """Equal candidate-arm budget, no evaluation outcomes used in policy fitting."""
    if not train or not evaluation:raise ValueError('empty panel')
    arms=sorted(train[0]['costs']);keys=set(arms)
    if type(budget) is not int or not 1<=budget<=len(arms) or len(arms)>12:raise ValueError('budget')
    for row in [*train,*evaluation]:
        if set(row['costs'])!=keys or not isinstance(row['content'],str) or not row['content'] or not isinstance(row['group'],str) or any(type(v) not in (int,float) or not isfinite(v) or v<0 for v in row['costs'].values()):raise ValueError('row')
    if {r['content'] for r in train}&{r['content'] for r in evaluation}:raise ValueError('content leakage')
    if len({r['content'] for r in [*train,*evaluation]})!=len(train)+len(evaluation):raise ValueError('duplicate evidence')
    portfolios=list(combinations(arms,budget))
    def loss(rows,p):return sum(min(r['costs'][a] for a in p) for r in rows)
    fixed=min(portfolios,key=lambda p:(loss(train,p),p))
    groups={g:[r for r in train if r['group']==g] for g in sorted({r['group'] for r in train})}
    # Conservative shrinkage: only use a local policy after two distinct training
    # cases; a global portfolio remains the comparator and fallback.
    policy={g:min(portfolios,key=lambda p:(loss(rows,p),loss(train,p),p)) for g,rows in groups.items() if len(rows)>=2}
    scores=[]
    for row in evaluation:
        f=min(row['costs'][a] for a in fixed);p=policy.get(row['group'],fixed);a=min(row['costs'][x] for x in p)
        scores.append((f,a,min(row['costs'].values())))
    return {'fixed':fixed,'context':policy,'train':len(train),'evaluation':len(evaluation),'budget_per_case':budget,'fixed_total':sum(x[0] for x in scores),'context_total':sum(x[1] for x in scores),'oracle_total':sum(x[2] for x in scores),'wins':sum(x[1]<x[0] for x in scores),'losses':sum(x[1]>x[0] for x in scores),'ties':sum(x[1]==x[0] for x in scores),'promotion':False}


def seal_receipts(rows):
    """Hash chain over experiment outcome and its scope, not producer authentication."""
    records=[];previous='0'*64;ids=set()
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get('id'),str) or not row['id'] or row['id'] in ids or row.get('scope') not in ('exact','simulation','measured_cpu','offline_replay','blocked','negative') or not isinstance(row.get('evidence'),dict) or row.get('promotion') is not False:raise ValueError('receipt')
        if any(k in row for k in ('hash','previous')):raise ValueError('reserved field')
        ids.add(row['id']);copy=json.loads(json.dumps(row,allow_nan=False));copy['previous']=previous;previous=_digest(copy);copy['hash']=previous;records.append(copy)
    return {'schema':'axiom.omega.discovery-ledger/v1','records':records,'tail':previous,'production_promotion':False}


def verify_chain(ledger, *, expected_tail=None):
    """Check internal consistency and optionally compare a separately trusted anchor."""
    if ledger.get('schema')!='axiom.omega.discovery-ledger/v1' or ledger.get('production_promotion') is not False:raise ValueError('ledger scope')
    rows=[{k:v for k,v in row.items() if k not in ('previous','hash')} for row in ledger['records']]
    if seal_receipts(rows)!=ledger or (expected_tail is not None and ledger['tail']!=expected_tail):raise ValueError('receipt mutation or anchor mismatch')
    return True


def bounded_policy_revision(train, evaluation, revisions, baseline):
    """Select a better fixed policy in bounded train-only revisions, then test once.

    Offline outcome replay, not execution-time recursive code rewriting.
    """
    if not train or not evaluation or not revisions or len(revisions)>12:raise ValueError('revision budget')
    # Reuse the complete overlap, duplicate and outcome validation.
    policy_replay(train,evaluation,1)
    arms=set(train[0]['costs'])
    if baseline not in arms or len(set(revisions))!=len(revisions) or any(r not in arms for r in revisions):raise ValueError('revision arms')
    def score(data,arm):return sum(r['costs'][arm] for r in data)
    active=baseline;steps=[]
    for arm in revisions:
        before=score(train,active);candidate=score(train,arm);accepted=candidate<before
        steps.append({'candidate':arm,'previous':active,'train_before':before,'train_candidate':candidate,'accepted_training':accepted})
        if accepted:active=arm
    return {'baseline':baseline,'selected':active,'train':len(train),'evaluation':len(evaluation),'revisions':steps,'evaluation_baseline':score(evaluation,baseline),'evaluation_selected':score(evaluation,active),'promotion':False}
