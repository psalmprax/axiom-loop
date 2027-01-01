"""AXIOM-NEXUS R2: exact labeled chart/order rank space and disjoint allocation.

The design label consists of a nonzero GF(2^12) scale, a Frobenius exponent,
and a coordinate permutation. Labels are distinct; composed circuits can be
equivalent. Analytic rank coverage is not execution of every design.
The ledger controls independent local processes, not a remote compute service.
"""
from __future__ import annotations

import hashlib
import importlib.util
import itertools
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterator

POLY12 = 0x1053
DEGREE = 12
SCALE_COUNT = (1 << DEGREE) - 1
VIRTUAL_SHARDS = 1_000_000
ZERO_HASH = "0"*64

def _int(value:Any,name:str,lower:int,upper:int|None=None)->int:
    if type(value)is not int or value<lower or (upper is not None and value>=upper):
        raise ValueError(f"{name} outside [{lower},{upper if upper is not None else 'infinity'})")
    return value

def _canon(value:Any)->bytes:
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")

def _digest(value:Any)->str:
    return hashlib.sha256(_canon(value)).hexdigest()

def permutation_rank(order:tuple[int,...]|list[int])->int:
    if not isinstance(order,(tuple,list)):raise ValueError("order must be a sequence")
    n=len(order)
    if any(type(x)is not int for x in order)or sorted(order)!=list(range(n)):
        raise ValueError("order is not a permutation")
    pool=list(range(n));rank=0
    for i,x in enumerate(order):
        j=pool.index(x);rank=rank*(n-i)+j;pool.pop(j)
    return rank

def permutation_unrank(n:int,rank:int)->tuple[int,...]:
    n=_int(n,"permutation length",0,65);rank=_int(rank,"permutation rank",0,math.factorial(n))
    pool=list(range(n));out=[]
    for k in range(n,0,-1):
        block=math.factorial(k-1);q,rank=divmod(rank,block);out.append(pool.pop(q))
    assert rank==0
    return tuple(out)

@dataclass(frozen=True)
class Design:
    frobenius:int
    scale:int  # nonzero field element (coordinate integer), not exponent
    order:tuple[int,...]

@dataclass(frozen=True)
class DesignSpace:
    degree:int=DEGREE
    def __post_init__(self):
        _int(self.degree,"degree",1,65)
    @property
    def scales(self)->int:return (1<<self.degree)-1
    @property
    def orders(self)->int:return math.factorial(self.degree)
    @property
    def size(self)->int:return self.degree*self.scales*self.orders
    def rank(self,d:Design)->int:
        k=_int(d.frobenius,"Frobenius index",0,self.degree)
        s=_int(d.scale,"scale",1,1<<self.degree)
        if len(d.order)!=self.degree:raise ValueError("coordinate order length mismatch")
        return (k*self.scales+s-1)*self.orders+permutation_rank(d.order)
    def unrank(self,rank:int)->Design:
        rank=_int(rank,"design rank",0,self.size)
        chart,p=divmod(rank,self.orders);k,s=divmod(chart,self.scales)
        return Design(k,s+1,permutation_unrank(self.degree,p))

@dataclass(frozen=True)
class Interval:
    shard:int
    start:int
    stop:int
    @property
    def size(self)->int:return self.stop-self.start
    def contains(self,rank:int)->bool:return self.start<=rank<self.stop

def partition_interval(total:int,shards:int,shard:int)->Interval:
    total=_int(total,"total",0);shards=_int(shards,"shards",1);shard=_int(shard,"shard index",0,shards)
    q,r=divmod(total,shards);start=shard*q+min(shard,r);stop=start+q+int(shard<r)
    return Interval(shard,start,stop)

def partition_owner(total:int,shards:int,rank:int)->int:
    total=_int(total,"total",0);shards=_int(shards,"shards",1);rank=_int(rank,"rank",0,total)
    q,r=divmod(total,shards);cut=(q+1)*r
    if rank<cut:return rank//(q+1)
    # q=0 implies every valid rank belongs to first r nonempty shards.
    assert q>0
    return r+(rank-cut)//q

def sample_rank(interval:Interval,index:int,seed:str)->int:
    """A deterministic full-cycle affine ordering of an interval, without replacement."""
    if not isinstance(seed,str)or not seed:raise ValueError("seed required")
    i=_int(index,"sample cursor",0,interval.size)
    if interval.size==1:return interval.start
    x=int(_digest(["nexus-affine-sampler-v1",interval.shard,interval.start,interval.stop,seed]),16)
    start=x%interval.size;step=(x//interval.size)%interval.size
    if step==0:step=1
    while math.gcd(step,interval.size)!=1:
        step=(step+1)%interval.size
        if step==0:step=1
    return interval.start+(start+i*step)%interval.size

def gf_mul(a:int,b:int)->int:
    _int(a,"field input",0,4096);_int(b,"field input",0,4096)
    out=0
    while b:
        if b&1:out^=a
        b>>=1;a<<=1
        if a&4096:a^=POLY12
    return out

def gf_pow(a:int,n:int)->int:
    _int(a,"field input",0,4096);_int(n,"exponent",0)
    out=1
    while n:
        if n&1:out=gf_mul(out,a)
        n>>=1
        if n:a=gf_mul(a,a)
    return out

@lru_cache(maxsize=49_140)
def chart_signature(k:int,a:int)->tuple[int,int]:
    _int(k,"Frobenius index",0,12);_int(a,"scale",1,4096)
    return a,gf_mul(a,gf_pow(2,1<<k))

def chart_apply(k:int,a:int,x:int)->int:
    _int(k,"Frobenius index",0,12);_int(a,"scale",1,4096);_int(x,"field input",0,4096)
    return gf_mul(a,gf_pow(x,1<<k))

def chart_inverse(k:int,a:int,y:int)->int:
    _int(k,"Frobenius index",0,12);_int(a,"scale",1,4096);_int(y,"field input",0,4096)
    return gf_pow(gf_mul(gf_pow(a,4094),y),1<<((12-k)%12))

def label_payload(space:DesignSpace,rank:int)->dict:
    d=space.unrank(rank)
    assert space.rank(d)==rank
    out={"rank":rank,"frobenius":d.frobenius,"scale":d.scale,"order":list(d.order)}
    if space.degree==12:out["chart_signature"]=list(chart_signature(d.frobenius,d.scale))
    return out

def advance_digest(space:DesignSpace,interval:Interval,cursor:int,digest:str,stop:int,seed:str)->tuple[str,list[int]]:
    _int(cursor,"cursor",0,interval.size+1);_int(stop,"stop",cursor,interval.size+1)
    if not isinstance(digest,str)or len(digest)!=64 or any(c not in "0123456789abcdef"for c in digest):
        raise ValueError("invalid digest")
    ranks=[]
    for i in range(cursor,stop):
        rank=sample_rank(interval,i,seed);assert interval.contains(rank)
        digest=hashlib.sha256(bytes.fromhex(digest)+_canon(label_payload(space,rank))).hexdigest();ranks.append(rank)
    return digest,ranks

def _expect_error(fn,*args,**kwargs)->None:
    try:fn(*args,**kwargs)
    except ValueError:return
    raise AssertionError("invalid input accepted")

def _verify_design_space()->dict:
    small=[]
    # Exhaustive candidate roundtrip on tractable finite dimensions, not the full space.
    for degree in range(1,7):
        space=DesignSpace(degree);seen=set()
        for rank in range(space.size):
            d=space.unrank(rank);assert space.rank(d)==rank;seen.add(d)
        assert len(seen)==space.size
        small.append({"degree":degree,"executed":space.size,"distinct":len(seen)})
    space=DesignSpace();rng=random.Random(202612311001)
    sample={0,space.size-1,space.orders-1,space.orders,space.scales*space.orders-1,space.scales*space.orders}
    while len(sample)<100_000:sample.add(rng.randrange(space.size))
    for rank in sample:
        d=space.unrank(rank);assert space.rank(d)==rank
    # Independent permutation lex ordering oracle for all small permutations.
    lex_checks=0
    for n in range(0,8):
        for i,p in enumerate(itertools.permutations(range(n))):
            assert permutation_rank(p)==i and permutation_unrank(n,i)==p;lex_checks+=1
    _expect_error(space.unrank,space.size);_expect_error(space.unrank,-1);_expect_error(space.unrank,True)
    _expect_error(space.rank,Design(12,1,tuple(range(12))))
    _expect_error(space.rank,Design(0,0,tuple(range(12))))
    _expect_error(space.rank,Design(0,1,(0,)*12))
    _expect_error(permutation_unrank,4,24);_expect_error(permutation_rank,[0,1,1])
    return {"analytic_size":space.size,"small_exhaustive":small,"sampled_distinct_full_ranks":len(sample),
            "independent_lex_permutation_checks":lex_checks,"invalid_inputs_refused":8}

def _verify_partitions()->dict:
    space=DesignSpace();total=space.size;shards=VIRTUAL_SHARDS
    # One million interval boundaries actually checked, not one million candidate tasks.
    previous=0;minsize=total;maxsize=0;counts=0
    for i in range(shards):
        it=partition_interval(total,shards,i)
        assert it.start==previous and it.stop>=it.start
        assert partition_owner(total,shards,it.start)==i and partition_owner(total,shards,it.stop-1)==i
        previous=it.stop;minsize=min(minsize,it.size);maxsize=max(maxsize,it.size);counts+=it.size
    assert previous==total and counts==total and maxsize-minsize<=1
    # Exhaustive small nonuniform and empty-shard partitions: owner inverse, no overlap.
    small=0
    for n in range(0,65):
        for k in range(1,65):
            parts=[partition_interval(n,k,i)for i in range(k)]
            labels=[r for p in parts for r in range(p.start,p.stop)]
            assert labels==list(range(n))
            for r in labels:assert parts[partition_owner(n,k,r)].contains(r)
            small+=1
    _expect_error(partition_interval,total,0,0);_expect_error(partition_interval,total,10,10)
    _expect_error(partition_owner,total,10,total);_expect_error(partition_owner,0,5,0)
    return {"analytic_labeled_cases":total,"physical_interval_boundary_checks":shards,"small_partition_configurations":small,
            "smallest_interval":minsize,"largest_interval":maxsize,"covered_labels":counts,"overlap":0,"gap":0,
            "invalid_inputs_refused":4}

def _verify_chart_scopes()->dict:
    assert gf_pow(2,4095)==1
    # 4095 = 3^2*5*7*13; primitive generator and distinct Frobenius signatures.
    for p in (3,5,7,13):assert gf_pow(2,4095//p)!=1
    signatures={chart_signature(k,a)for k in range(12)for a in range(1,4096)}
    assert len(signatures)==49_140
    rng=random.Random(202612311202)
    checks=10_000
    for _ in range(checks):
        k=rng.randrange(12);a=rng.randrange(1,4096);x=rng.randrange(4096);y=rng.randrange(4096)
        assert chart_inverse(k,a,chart_apply(k,a,x))==x
        assert chart_apply(k,a,x^y)==chart_apply(k,a,x)^chart_apply(k,a,y)
    return {"exact_distinct_chart_signatures":len(signatures),"field_linearity_and_inverse_sample_checks":checks,
            "scope":"Distinct chart maps certified by evaluations at 1 and primitive 2; coordinate permutations are distinct labels, not necessarily distinct composed circuits."}

def _verify_sampler()->dict:
    # Small intervals, including nonprime lengths, must emit each rank exactly once.
    count=0
    for n in range(1,257):
        it=Interval(n,17,17+n)
        vals=[sample_rank(it,i,"fixed")for i in range(n)]
        assert sorted(vals)==list(range(17,17+n));count+=len(vals)
        assert vals==[sample_rank(it,i,"fixed")for i in range(n)]
    space=DesignSpace();it=partition_interval(space.size,VIRTUAL_SHARDS,371)
    full,ranks=advance_digest(space,it,0,ZERO_HASH,128,"resume")
    mid,a=advance_digest(space,it,0,ZERO_HASH,57,"resume")
    resumed,b=advance_digest(space,it,57,mid,128,"resume")
    assert resumed==full and a+b==ranks and len(set(ranks))==128
    return {"full_cycle_small_samples":count,"resume_rank_count":len(ranks),"same_digest":resumed==full,"digest":full}

@dataclass(frozen=True)
class AllocationPlan:
    degree:int=12
    shards:int=VIRTUAL_SHARDS
    samples:int=8
    seed:str="nexus-r2-fixed"
    def __post_init__(self):
        _int(self.degree,"degree",1,65);_int(self.shards,"shards",1,1<<63)
        _int(self.samples,"samples",1,1_000_001)
        if not isinstance(self.seed,str)or not self.seed:raise ValueError("nonempty seed required")
    @property
    def space(self)->DesignSpace:return DesignSpace(self.degree)
    def body(self)->dict:
        return {"schema":"nexus/partition/v1","degree":self.degree,"total":self.space.size,
                "shards":self.shards,"samples_per_nonempty_shard":self.samples,"seed":self.seed,
                "rank_order":"frobenius,nonzero_scale_integer,lexicographic_permutation"}
    @property
    def plan_id(self)->str:return _digest(self.body())
    def interval(self,shard:int)->Interval:return partition_interval(self.space.size,self.shards,shard)
    def shard_spec(self,shard:int)->dict:
        it=self.interval(shard)
        if not it.size:raise ValueError("empty shard has no executable sample work")
        return {"schema":"nexus/shard/v1","plan_id":self.plan_id,"shard":shard,"start":it.start,"stop":it.stop,
                "sample_count":min(self.samples,it.size),"seed":self.seed}
    def unit_id(self,shard:int)->int:
        _int(shard,"shard",0,self.shards);return shard+1

def bind_plan(ledger:Any,plan:AllocationPlan)->str:
    """Bind immutable unit 0 to a single partition plan for this run-local DB."""
    return ledger.register_unit(0,plan.body(),1,exclusion_key="nexus-partition-plan-v1")

def _validate_plan(ledger:Any,plan:AllocationPlan)->None:
    row=ledger.get_unit(0)
    if json.loads(row["spec"])!=plan.body() or row["exclusion_key"]!="nexus-partition-plan-v1":
        raise ValueError("allocation plan mismatch")

def register_shard(ledger:Any,plan:AllocationPlan,shard:int)->str:
    _validate_plan(ledger,plan);spec=plan.shard_spec(shard);uid=plan.unit_id(shard)
    return ledger.register_unit(uid,spec,spec["sample_count"],exclusion_key=f"nexus-shard-v1:{plan.plan_id}:{shard}")

def _validate_shard(ledger:Any,plan:AllocationPlan,shard:int)->dict:
    _validate_plan(ledger,plan);spec=plan.shard_spec(shard);row=ledger.get_unit(plan.unit_id(shard))
    if (json.loads(row["spec"])!=spec or row["max_cost"]!=spec["sample_count"]
            or row["exclusion_key"]!=f"nexus-shard-v1:{plan.plan_id}:{shard}"):
        raise ValueError("shard allocation differs from immutable partition")
    return spec

def claim_shard(ledger:Any,plan:AllocationPlan,shard:int,worker:str,lease_ms:int)->dict:
    _validate_shard(ledger,plan,shard)
    return ledger.claim(plan.unit_id(shard),worker,lease_ms)

def run_claim(ledger:Any,plan:AllocationPlan,shard:int,worker:str,fence:int,*,batch:int=2)->dict:
    _int(batch,"batch",1);spec=_validate_shard(ledger,plan,shard);uid=plan.unit_id(shard)
    it=plan.interval(shard);stop=spec["sample_count"];cp=ledger.resume(uid,worker,fence)
    cursor=0;digest=ZERO_HASH;parent=None
    if cp:
        payload=cp["payload"];parent=cp["checkpoint_id"]
        cursor=_int(payload.get("cursor"),"checkpoint cursor",0,stop+1)
        if payload.get("plan_id")!=plan.plan_id or payload.get("shard")!=shard:
            raise ValueError("checkpoint belongs to different design interval")
        expected,_=advance_digest(plan.space,it,0,ZERO_HASH,cursor,plan.seed)
        if payload.get("digest")!=expected:
            raise ValueError("checkpoint digest differs from deterministic sampler")
        digest=expected
    initial_cursor=cursor;new_ranks=[]
    while cursor<stop:
        end=min(cursor+batch,stop)
        # Charge before evaluating. A crash between charge and checkpoint can cause
        # physical re-execution on a new fence, not duplicated committed rank labels.
        ledger.charge(uid,worker,fence,f"rank-cursors:{cursor}:{end}",end-cursor)
        digest,ranks=advance_digest(plan.space,it,cursor,digest,end,plan.seed)
        new_ranks.extend(ranks);cursor=end
        parent=ledger.checkpoint(uid,worker,fence,{"plan_id":plan.plan_id,"shard":shard,"cursor":cursor,"digest":digest},parent_id=parent)
    payload={"plan_id":plan.plan_id,"shard":shard,"start":it.start,"stop":it.stop,"sample_count":stop,"digest":digest}
    eid=ledger.finish(uid,worker,fence,payload)
    return {"ok":True,"shard":shard,"fence":fence,"worker":worker,"initial_cursor":initial_cursor,
            "actual_new_rank_evaluations":len(new_ranks),"new_ranks":new_ranks,"digest":digest,"evidence_id":eid}

def _load_ledger(explicit:str|Path|None=None):
    if explicit is None:
        try:
            from . import ledger
            return ledger
        except (ImportError,ValueError):
            # Direct CLI within the same repository.
            sibling=Path(__file__).with_name("ledger.py")
            if sibling.is_file():explicit=sibling
            else:
                raise RuntimeError("actual R1 ledger module unavailable")
    path=Path(explicit).resolve()
    if not path.is_file():raise RuntimeError("actual R1 ledger source unavailable")
    spec=importlib.util.spec_from_file_location("_nexus_r1_ledger",path)
    if spec is None or spec.loader is None:raise RuntimeError("cannot load actual R1 ledger")
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    return module

def _worker(ledger_path:str,db_path:str,plan_json:str,shard:int,worker:str,barrier:str)->dict:
    mod=_load_ledger(ledger_path);p=AllocationPlan(**json.loads(plan_json))
    deadline=time.monotonic()+15
    while not Path(barrier).exists():
        if time.monotonic()>deadline:raise RuntimeError("test barrier timeout")
        time.sleep(0.002)
    with mod.Ledger(db_path)as ledger:
        try:
            claim=claim_shard(ledger,p,shard,worker,60_000)
        except mod.Conflict as exc:
            return {"ok":False,"shard":shard,"worker":worker,"refused":type(exc).__name__}
        # Let competing independent processes attempt the same active lease.
        time.sleep(0.02)
        return run_claim(ledger,p,shard,worker,claim["fence"])

def _verify_contention(mod:Any,base:Path)->dict:
    path=str(base/"allocation.sqlite");barrier=str(base/"start")
    plan=AllocationPlan();selected=[0,7,371,VIRTUAL_SHARDS-1]
    with mod.Ledger(path,32)as ledger:
        bind_plan(ledger,plan)
        for shard in selected:register_shard(ledger,plan,shard)
        # A distinct partition scheme on same ledger must not coexist.
        before=ledger.tip()
        try:bind_plan(ledger,AllocationPlan(shards=VIRTUAL_SHARDS-1))
        except mod.Conflict:pass
        else:raise AssertionError("different overlapping partition admitted")
        assert ledger.tip()==before
    js=json.dumps({"degree":plan.degree,"shards":plan.shards,"samples":plan.samples,"seed":plan.seed})
    jobs=[(s,f"worker-{s}-{j}")for s in selected for j in range(3)]
    tasks=[subprocess.Popen([sys.executable,str(Path(__file__).resolve()),"_worker",str(mod.__file__),path,js,str(s),w,barrier],
                            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)for s,w in jobs]
    Path(barrier).touch();rows=[]
    try:
        for proc in tasks:
            out,err=proc.communicate(timeout=45);assert proc.returncode==0,(proc.returncode,err)
            rows.append(json.loads(out))
    finally:
        for proc in tasks:
            if proc.poll() is None:proc.kill();proc.wait()
    accepted=[r for r in rows if r["ok"]];refused=[r for r in rows if not r["ok"]];all_ranks=[]
    assert len(accepted)==4 and len(refused)==8
    with mod.Ledger(path)as ledger:
        for s in selected:
            winners=[r for r in accepted if r["shard"]==s];assert len(winners)==1
            r=winners[0];it=plan.interval(s);digest,ranks=advance_digest(plan.space,it,0,ZERO_HASH,plan.samples,plan.seed)
            assert r["digest"]==digest and r["new_ranks"]==ranks and r["initial_cursor"]==0 and r["actual_new_rank_evaluations"]==8
            assert all(partition_owner(plan.space.size,plan.shards,x)==s for x in ranks)
            assert not ledger.accepted(r["evidence_id"])  # Completion isn't approval.
            ledger.verify_evidence(r["evidence_id"],"independent-partition-auditor","pass",
                                   {"scope":"rank/digest/exclusion only","digest":digest,"count":len(ranks),"shard":s})
            assert ledger.accepted(r["evidence_id"])
            all_ranks+=ranks
        assert len(set(all_ranks))==32
        audit=ledger.audit();assert audit["totals"]=={"cap":32,"spent":32,"reserved":0,"available":0}
    return {"plan_id":plan.plan_id,"independent_worker_processes":len(jobs),"distinct_shards_executed":len(selected),
            "claim_winners":len(accepted),"duplicate_claims_refused":len(refused),"actual_distinct_rank_evaluations":len(set(all_ranks)),
            "committed_results":len(accepted),"independent_digest_approvals":len(accepted),"budget":audit["totals"],"ledger_events":audit["events"],
            "overlapping_partition_plan_refused":True,"rows":rows}

def _verify_recovery(mod:Any,base:Path)->dict:
    class Clock:
        value=1000
        def __call__(self):return self.value
    c=Clock();plan=AllocationPlan(samples=12);s=127;uid=plan.unit_id(s);it=plan.interval(s);path=base/"resume.sqlite"
    with mod.Ledger(path,24,clock=c)as ledger:
        bind_plan(ledger,plan);register_shard(ledger,plan,s)
        f=claim_shard(ledger,plan,s,"worker-before-crash",10)["fence"];original_fence=f
        ledger.charge(uid,"worker-before-crash",f,"rank-cursors:0:5",5)
        digest,first=advance_digest(plan.space,it,0,ZERO_HASH,5,plan.seed)
        cp=ledger.checkpoint(uid,"worker-before-crash",f,{"plan_id":plan.plan_id,"shard":s,"cursor":5,"digest":digest})
        anchor=ledger.tip()
    # Actual reopen, then lease recovery; deterministic clock models expiration.
    c.value=1010
    with mod.Ledger(path,clock=c)as ledger:
        assert ledger.audit(anchor=anchor)["ok"] and ledger.recover()==[uid]
        g=claim_shard(ledger,plan,s,"worker-after-crash",100)["fence"];assert g==f+1
        stale=0
        for action,args,kwargs in [
            (ledger.checkpoint,(uid,"worker-before-crash",f,{"cursor":9}),{"parent_id":cp}),
            (ledger.charge,(uid,"worker-before-crash",f,"late",1),{}),
            (ledger.finish,(uid,"worker-before-crash",f,{"late":True}),{}),
        ]:
            try:action(*args,**kwargs)
            except mod.StaleFence:stale+=1
            else:raise AssertionError("stale worker mutated ledger")
        r=run_claim(ledger,plan,s,"worker-after-crash",g,batch=3)
        full,ranks=advance_digest(plan.space,it,0,ZERO_HASH,12,plan.seed)
        assert r["initial_cursor"]==5 and first+r["new_ranks"]==ranks and r["digest"]==full
        assert len(set(ranks))==12 and r["actual_new_rank_evaluations"]==7
        ledger.verify_evidence(r["evidence_id"],"separate-auditor","pass",{"digest":full,"scope":"resumed rank sequence"})
        audit=ledger.audit();assert audit["totals"]=={"cap":24,"spent":19,"reserved":0,"available":5}
    # Corrupted payload: ledger accepts custody, sampler refuses invalid digest.
    path2=base/"corrupt.sqlite";c.value=2000
    with mod.Ledger(path2,24,clock=c)as ledger:
        bind_plan(ledger,plan);register_shard(ledger,plan,s)
        f=claim_shard(ledger,plan,s,"bad-cp",100)["fence"]
        ledger.checkpoint(uid,"bad-cp",f,{"plan_id":plan.plan_id,"shard":s,"cursor":5,"digest":"f"*64})
        before=ledger.tip()
        _expect_error(run_claim,ledger,plan,s,"bad-cp",f)
        assert ledger.tip()==before and ledger.get_unit(uid)["state"]=="leased"
    # A raw caller cannot smuggle an overlapping/mislabeled interval through this allocator.
    path3=base/"mislabeled.sqlite"
    with mod.Ledger(path3,24,clock=c)as ledger:
        bind_plan(ledger,plan)
        malformed=plan.shard_spec(s);malformed["start"]-=1
        ledger.register_unit(uid,malformed,malformed["sample_count"],
                             exclusion_key=f"nexus-shard-v1:{plan.plan_id}:{s}")
        before=ledger.tip()
        _expect_error(claim_shard,ledger,plan,s,"bad-interval",100)
        assert ledger.tip()==before and ledger.get_unit(uid)["state"]=="pending"
    return {"original_fence":original_fence,"recovered_fence":g,"checkpoint_cursor":5,"resumed_rank_evaluations":7,
            "distinct_total_ranks":12,"stale_actions_refused":stale,"same_digest_as_uninterrupted":True,"digest":full,
            "corrupt_checkpoint_refused_without_mutation":True,"mislabeled_interval_refused_without_claim":True,"conservative_forfeit":7,"budget":audit["totals"]}

def run_study(repos:dict)->dict:
    """JSON-only study result. Explicitly separates proof-sized labels and actual tests."""
    try:
        # Root may integrate beside actual R1 ledger; standalone callers can pin source path.
        explicit=repos.get("ledger_path")if isinstance(repos,dict)else None
        mod=_load_ledger(explicit)
        design=_verify_design_space();partition=_verify_partitions();charts=_verify_chart_scopes();sampler=_verify_sampler()
        with tempfile.TemporaryDirectory(prefix="nexus-r2-partition-")as d:
            base=Path(d);contention=_verify_contention(mod,base);recovery=_verify_recovery(mod,base)
        result={"passed":True,"scope":"Exact labeled chart/order rank space, analytic disjoint cover, bounded executed checks and local multiprocess allocation",
                "analytic_labeled_configurations":DesignSpace().size,"virtual_partition_count":VIRTUAL_SHARDS,
                "design":design,"partition":partition,"charts":charts,"sampler":sampler,"contention":contention,"recovery":recovery,
                "proof":"Mixed radices are bijective; half-open shard endpoints i*q+min(i,r) telescope from 0 to N; affine sample step chosen coprime to length.",
                "limits":["Not individually executing the full analytic space.","Distinct labels may map to equivalent circuits.","Local SQLite claim fencing; not a distributed service or physical process termination.","Retry can recompute uncheckpointed physical work.","No decoder score or new mathematical discovery claimed."],
                "sources":[{"path":"axiom_loop/nexus/partition.py","sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},{"path":"axiom_loop/nexus/ledger.py","sha256":hashlib.sha256(Path(mod.__file__).read_bytes()).hexdigest()}]}
        # Strict JSON-only result, no float metrics.
        json.dumps(result,allow_nan=False)
        return result
    except Exception as exc:
        return {"passed":False,"scope":"Partition/allocation study failed closed","observed":{"error":type(exc).__name__,"detail":str(exc)},
                "expected":{"all_assertions_pass":True},"sources":["axiom_loop/nexus/partition.py"]}

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="_worker":
        print(json.dumps(_worker(sys.argv[2],sys.argv[3],sys.argv[4],int(sys.argv[5]),sys.argv[6],sys.argv[7])))
    else:
        result=run_study({"ledger_path":sys.argv[1]}if len(sys.argv)>1 else {})
        print(json.dumps(result,indent=2));sys.exit(0 if result["passed"]else 1)
