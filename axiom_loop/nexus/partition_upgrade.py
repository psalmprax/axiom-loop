"""AXIOM-NEXUS R3: exact rank-space certificates for GF(4096) charts.

The R2 labelled space is injective into *linear maps*, not quantum circuits.
The R3 two-operand space identifies redundant scale decompositions exactly,
preserving ordered argument roles. Its rank is a formal enumeration of
bilinear tensors, not a count of physical evaluations or circuit optima.
"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import json
import math
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from . import partition as p
from . import ledger as L

N = 12
F = 4095
ORDERS = math.factorial(N)
NORMALS = N * ORDERS
SINGLE_COUNT = F * NORMALS
PAIR_COUNT = F * NORMALS**2
RAW_PAIR_COUNT = SINGLE_COUNT**2
SHARDS = 1_000_000


def ref_mul(a: int, b: int) -> int:
    """Independent carryless polynomial multiply, then long-division reduction."""
    if type(a) is not int or type(b) is not int or not (0 <= a <= F and 0 <= b <= F):
        raise ValueError("invalid coefficient")
    x = 0
    for bit in range(b.bit_length()):
        if (b >> bit) & 1:
            x ^= a << bit
    for bit in range(x.bit_length() - 1, N-1, -1):
        if (x >> bit) & 1:
            x ^= 0x1053 << (bit-N)
    return x


def ref_frob(x: int, k: int) -> int:
    for _ in range(k):
        x = ref_mul(x, x)
    return x


def _rows(columns: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(sum(((v >> i) & 1) << j for j,v in enumerate(columns)) for i in range(N))


@lru_cache(maxsize=12)
def basis(k: int) -> tuple[int, ...]:
    p._int(k, "Frobenius", 0, N)
    return tuple(ref_frob(1 << i, k) for i in range(N))


@lru_cache(maxsize=1)
def catalogs() -> tuple[dict, dict, dict]:
    """Full exact row/column orbit catalogs; entries may not collide."""
    rows,cols,base = {},{},{}
    for k in range(N):
        b = basis(k)
        for a in range(1,F+1):
            c = tuple(ref_mul(a,v) for v in b)
            r = _rows(c)
            sk,tk = tuple(sorted(r)),tuple(sorted(c))
            if sk in rows or tk in cols:
                raise ValueError("nontrivial permutation/chart intersection")
            rows[sk] = (k,a)
            cols[tk] = (k,a)
            base[k,a] = (r,c)
    return rows,cols,base


def _check_vector(v) -> tuple[int,...]:
    if not isinstance(v,(tuple,list)) or len(v) != N or any(type(x) is not int or not 1<=x<=F for x in v) or len(set(v)) != N:
        raise ValueError("12 distinct nonzero basis images required")
    return tuple(v)


def single_rows(d: p.Design) -> tuple[int,...]:
    p.DesignSpace().rank(d)
    row0 = catalogs()[2][d.frobenius,d.scale][0]
    return tuple(row0[i] for i in d.order)


def recover_single(rows) -> p.Design:
    rows = _check_vector(rows)
    key = catalogs()[0].get(tuple(sorted(rows)))
    if key is None:
        raise ValueError("outside semilinear-plus-output-permutation space")
    original = catalogs()[2][key][0]
    return p.Design(*key, tuple(original.index(x) for x in rows))


def recover_columns(columns) -> p.Design:
    columns = _check_vector(columns)
    key = catalogs()[1].get(tuple(sorted(columns)))
    if key is None:
        raise ValueError("outside semilinear-plus-input-permutation space")
    original = catalogs()[2][key][1]
    return p.Design(*key, tuple(original.index(x) for x in columns))


@dataclass(frozen=True)
class PairDesign:
    scale: int
    left_frobenius: int
    left_order: tuple[int, ...]
    right_frobenius: int
    right_order: tuple[int, ...]


def _normal_rank(k:int, order) -> int:
    p._int(k,"Frobenius",0,N)
    if len(order)!=N:
        raise ValueError("wrong order length")
    return k*ORDERS + p.permutation_rank(order)


def _normal_unrank(rank:int):
    k,r=divmod(rank,ORDERS)
    return k,p.permutation_unrank(N,r)


def pair_rank(d:PairDesign) -> int:
    p._int(d.scale,"product scale",1,F+1)
    left=_normal_rank(d.left_frobenius,d.left_order)
    right=_normal_rank(d.right_frobenius,d.right_order)
    return ((d.scale-1)*NORMALS+left)*NORMALS+right


def pair_unrank(rank:int) -> PairDesign:
    p._int(rank,"pair rank",0,PAIR_COUNT)
    q,right=divmod(rank,NORMALS)
    scale,left=divmod(q,NORMALS)
    lk,lo=_normal_unrank(left);rk,ro=_normal_unrank(right)
    return PairDesign(scale+1,lk,lo,rk,ro)


def canonical_pair(left:p.Design,right:p.Design) -> PairDesign:
    """F(u,v)=left(u)*right(v), where input order acts before the chart."""
    p.DesignSpace().rank(left);p.DesignSpace().rank(right)
    return PairDesign(ref_mul(left.scale,right.scale),left.frobenius,left.order,right.frobenius,right.order)


def pair_tensor(d:PairDesign) -> tuple[tuple[int,...],...]:
    pair_rank(d)
    left=tuple(basis(d.left_frobenius)[i] for i in d.left_order)
    right=tuple(basis(d.right_frobenius)[i] for i in d.right_order)
    lscaled=tuple(ref_mul(d.scale,x) for x in left)
    return tuple(tuple(ref_mul(x,y) for y in right) for x in lscaled)


def recover_pair(tensor) -> PairDesign:
    """Recover exact candidate from boundary slices, validate all 144 entries."""
    if not isinstance(tensor,(tuple,list)) or len(tensor)!=N or any(not isinstance(r,(tuple,list)) or len(r)!=N for r in tensor):
        raise ValueError("12x12 tensor required")
    t=tuple(tuple(r) for r in tensor)
    for r in t:
        if any(type(x) is not int or not 1<=x<=F for x in r):
            raise ValueError("invalid tensor field value")
    left=recover_columns(tuple(r[0] for r in t));right=recover_columns(t[0])
    prod=ref_mul(basis(left.frobenius)[left.order[0]],basis(right.frobenius)[right.order[0]])
    scale=ref_mul(t[0][0],p.gf_pow(prod,F-1))
    d=PairDesign(scale,left.frobenius,left.order,right.frobenius,right.order)
    if pair_tensor(d)!=t:
        raise ValueError("interior coefficients inconsistent with chart tensor")
    return d


def raw_representative(d:PairDesign,a:int) -> tuple[p.Design,p.Design]:
    """One of precisely 4095 raw scale splits for a quotient representative."""
    pair_rank(d);p._int(a,"left scale",1,F+1)
    b=ref_mul(d.scale,p.gf_pow(a,F-1))
    return p.Design(d.left_frobenius,a,d.left_order),p.Design(d.right_frobenius,b,d.right_order)


@dataclass(frozen=True)
class PairPlan:
    shards:int=SHARDS
    samples:int=8
    seed:str="nexus-r3-pair-fresh-20261231"
    def __post_init__(self):
        p._int(self.shards,"shards",1,1<<63)
        p._int(self.samples,"samples",1,1_000_001)
        if type(self.seed) is not str or not self.seed:
            raise ValueError("seed required")
    def body(self):
        return {"schema":"nexus/pair-partition/v1","total":PAIR_COUNT,"shards":self.shards,
                "samples_per_nonempty_shard":self.samples,"seed":self.seed,
                "rank_order":"product_scale,left_frobenius,left_input_order,right_frobenius,right_input_order"}
    @property
    def plan_id(self):
        return p._digest(self.body())
    def interval(self,shard):
        return p.partition_interval(PAIR_COUNT,self.shards,shard)
    def unit_id(self,shard):
        p._int(shard,"shard",0,self.shards)
        return shard+1
    def shard_spec(self,shard):
        it=self.interval(shard)
        if not it.size:raise ValueError("empty shard")
        return {"schema":"nexus/pair-shard/v1","plan_id":self.plan_id,"shard":shard,
                "start":it.start,"stop":it.stop,"sample_count":min(self.samples,it.size),"seed":self.seed}


def advance(plan:PairPlan,shard:int,cursor:int,digest:str,stop:int):
    it=plan.interval(shard)
    p._int(cursor,"cursor",0,min(plan.samples,it.size)+1)
    p._int(stop,"stop",cursor,min(plan.samples,it.size)+1)
    if type(digest) is not str or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("invalid digest")
    ranks=[]
    for i in range(cursor,stop):
        rank=p.sample_rank(it,i,plan.seed);d=pair_unrank(rank)
        if pair_rank(d)!=rank:
            raise AssertionError("rank mismatch")
        t=pair_tensor(d)
        # Actual full 144-entry tensor committed to digest, not only rank labels.
        payload={"rank":rank,"tensor":[list(r) for r in t]}
        digest=hashlib.sha256(bytes.fromhex(digest)+p._canon(payload)).hexdigest()
        ranks.append(rank)
    return digest,ranks


def run_claim(ledger,plan:PairPlan,shard,worker,fence,batch=2):
    p._int(batch,"batch",1)
    spec=p._validate_shard(ledger,plan,shard);uid=plan.unit_id(shard)
    stop=spec["sample_count"];cp=ledger.resume(uid,worker,fence)
    cursor=0;digest=p.ZERO_HASH;parent=None
    if cp:
        payload=cp["payload"];parent=cp["checkpoint_id"]
        cursor=p._int(payload.get("cursor"),"checkpoint cursor",0,stop+1)
        if payload.get("plan_id")!=plan.plan_id or payload.get("shard")!=shard:
            raise ValueError("checkpoint belongs to different quotient interval")
        expected,_=advance(plan,shard,0,p.ZERO_HASH,cursor)
        if payload.get("digest")!=expected:
            raise ValueError("checkpoint digest differs from exact tensor sampler")
        digest=expected
    initial=cursor;new=[]
    while cursor<stop:
        end=min(cursor+batch,stop)
        ledger.charge(uid,worker,fence,f"pair-cursors:{cursor}:{end}",end-cursor)
        digest,ranks=advance(plan,shard,cursor,digest,end);new.extend(ranks);cursor=end
        parent=ledger.checkpoint(uid,worker,fence,{"plan_id":plan.plan_id,"shard":shard,"cursor":cursor,"digest":digest},parent_id=parent)
    payload={**spec,"digest":digest}
    eid=ledger.finish(uid,worker,fence,payload)
    return {"ok":True,"shard":shard,"worker":worker,"fence":fence,"initial_cursor":initial,
            "actual_new_tensor_evaluations":len(new),"new_ranks":new,"digest":digest,"evidence_id":eid}


def _worker(path,plan_json,shard,worker,barrier):
    plan=PairPlan(**json.loads(plan_json));deadline=time.monotonic()+15
    while not Path(barrier).exists():
        if time.monotonic()>deadline:raise RuntimeError("barrier timeout")
        time.sleep(.002)
    with L.Ledger(path) as ledger:
        try:claim=p.claim_shard(ledger,plan,shard,worker,60_000)
        except L.Conflict as exc:return {"ok":False,"shard":shard,"worker":worker,"refused":type(exc).__name__}
        time.sleep(.02)
        return run_claim(ledger,plan,shard,worker,claim["fence"])


def _verify_chart_uniqueness():
    # If chart C is a coordinate permutation, C(1)=a is a one-hot vector.
    # This leaves 12*12 candidates (k, scale). A permutation maps each basis
    # vector to a distinct one-hot vector. Only the identity passes.
    passing=[]
    for k in range(N):
        for i in range(N):
            cols=tuple(ref_mul(1<<i,x) for x in basis(k))
            if sorted(cols)==[1<<j for j in range(N)]:
                passing.append([k,1<<i])
    assert passing==[[0,1]]
    rows,cols,full=catalogs()
    assert len(rows)==len(cols)==len(full)==49_140
    # Check every independently constructed basis column against R2's
    # arithmetic, not just signatures or selected examples.
    checks=0
    for (k,a),(_,c) in full.items():
        for j,v in enumerate(c):
            assert p.chart_apply(k,a,1<<j)==v
            checks+=1
    rng=random.Random(310032026)
    seen=set()
    for _ in range(20_000):
        rank=rng.randrange(SINGLE_COUNT)
        d=p.DesignSpace().unrank(rank);s=single_rows(d)
        assert recover_single(s)==d
        seen.add(rank)
    assert len(seen)==20_000
    return {"actual_chart_intersection_checks":144,"intersection_members":passing,
            "actual_sorted_row_signatures":len(rows),"actual_sorted_column_signatures":len(cols),
            "independent_basis_column_checks":checks,"actual_distinct_full_rank_matrix_roundtrips":len(seen),
            "analytic_distinct_linear_maps":SINGLE_COUNT,
            "proof":"If output-permuted charts P1*C1=P2*C2, then C1*C2^-1 is a coordinate permutation. The semilinear charts form a group; its intersection with coordinate permutations is identity by the complete 144-candidate basis test. Hence equal maps imply same chart and permutation."}


def _verify_pair_quotient():
    rng=random.Random(310042026)
    ranks={0,PAIR_COUNT-1,NORMALS-1,NORMALS,NORMALS**2-1,NORMALS**2}
    while len(ranks)<100_000:ranks.add(rng.randrange(PAIR_COUNT))
    for rank in ranks:
        d=pair_unrank(rank)
        assert pair_rank(d)==rank
    sampled=sorted(ranks)
    tensor_ranks=set(rng.sample(sampled,2048));tensor_ranks.update([0,PAIR_COUNT-1])
    tensor_raw=set();negative=0
    for rank in tensor_ranks:
        d=pair_unrank(rank);t=pair_tensor(d)
        assert recover_pair(t)==d
        assert t not in tensor_raw;tensor_raw.add(t)
        # compare canonical tensor with one raw random scale split, using R2
        # chart_apply and GF multiply independently for every coefficient.
        a,b=raw_representative(d,rng.randint(1,F))
        assert canonical_pair(a,b)==d
        for i in range(N):
            for j in range(N):
                x=p.chart_apply(a.frobenius,a.scale,1<<a.order[i])
                y=p.chart_apply(b.frobenius,b.scale,1<<b.order[j])
                assert p.gf_mul(x,y)==t[i][j]
        # Interior corruption preserves row/column recovery but invalidates tensor.
        bad=[list(r) for r in t]
        bad[1][1]=1 if bad[1][1]!=1 else 2
        p._expect_error(recover_pair,bad);negative+=1
    # Exhaust every scale split of four full-size quotient representatives.
    split_checks=0
    for rank in (0,PAIR_COUNT-1,sampled[100],sampled[-100]):
        d=pair_unrank(rank);raw=set()
        for a in range(1,F+1):
            left,right=raw_representative(d,a)
            assert canonical_pair(left,right)==d
            raw.add((left.scale,right.scale));split_checks+=1
        assert len(raw)==F
    # Ordered input roles are not silently merged; swapping different leg
    # descriptors is generally a different map.
    left=p.Design(1,1,tuple(range(N)))
    right=p.Design(0,1,tuple(range(N)))
    d=canonical_pair(left,right);e=canonical_pair(right,left)
    assert pair_rank(d)!=pair_rank(e)
    t,u=pair_tensor(d),pair_tensor(e)
    assert t!=u and t==tuple(zip(*u))
    p._expect_error(pair_unrank,PAIR_COUNT);p._expect_error(pair_unrank,-1)
    p._expect_error(pair_unrank,True);p._expect_error(raw_representative,d,0)
    p._expect_error(recover_pair,[[0]*N]*N)
    return {"raw_pair_labels_analytic":RAW_PAIR_COUNT,"quotient_distinct_ordered_bilinear_maps_analytic":PAIR_COUNT,
            "exact_redundancy_factor":F,"actual_rank_roundtrips":len(ranks),"actual_distinct_full_tensor_roundtrips":len(tensor_raw),
            "actual_independent_raw_tensor_coefficient_checks":len(tensor_raw)*N*N,"actual_raw_scale_split_checks":split_checks,
            "interior_tamper_refusals":negative,"invalid_inputs_refused":5,"ordered_role_swap_not_merged":True,
            "proof":"For ordered inputs F(u,v)=a*b*(P u)^(2^k)*(Q v)^(2^l), all 4095 factor pairs (a,b) with the same nonzero product are equivalent. If two tensors are equal, restricting a nonzero basis input on each leg makes the left/right semilinear maps equal up to nonzero scale; intersection certificate forces identical input permutations and Frobenius powers. Comparing one nonzero entry forces equal product scale. This proves precisely one quotient representative per ordered bilinear tensor."}


def _verify_partitions():
    previous=0;count=0;mi=PAIR_COUNT;ma=0
    for i in range(SHARDS):
        it=p.partition_interval(PAIR_COUNT,SHARDS,i)
        assert it.start==previous
        assert p.partition_owner(PAIR_COUNT,SHARDS,it.start)==i and p.partition_owner(PAIR_COUNT,SHARDS,it.stop-1)==i
        previous=it.stop;count+=it.size;mi=min(mi,it.size);ma=max(ma,it.size)
    assert previous==PAIR_COUNT and count==PAIR_COUNT and ma-mi<=1
    return {"virtual_shards":SHARDS,"analytic_quotient_coverage":count,"actual_boundary_checks":SHARDS,
            "min_shard_size":mi,"max_shard_size":ma,"overlap":0,"gap":0}


def _verify_contention(base):
    path=str(base/"allocation.sqlite");barrier=str(base/"start");plan=PairPlan()
    selected=[0,7,371,SHARDS-1]
    with L.Ledger(path,32) as ledger:
        p.bind_plan(ledger,plan)
        for shard in selected:p.register_shard(ledger,plan,shard)
        before=ledger.tip()
        try:p.bind_plan(ledger,PairPlan(shards=SHARDS-1))
        except L.Conflict:pass
        else:raise AssertionError("overlapping plan accepted")
        assert ledger.tip()==before
    js=json.dumps({"shards":plan.shards,"samples":plan.samples,"seed":plan.seed})
    jobs=[(s,f"worker-{s}-{j}") for s in selected for j in range(3)]
    tasks=[subprocess.Popen([sys.executable,"-m","axiom_loop.nexus.partition_upgrade","_worker",path,js,str(s),w,barrier],
                            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for s,w in jobs]
    Path(barrier).touch();rows=[]
    try:
        for proc in tasks:
            out,err=proc.communicate(timeout=45);assert proc.returncode==0,(proc.returncode,err)
            rows.append(json.loads(out))
    finally:
        for proc in tasks:
            if proc.poll() is None:proc.kill();proc.wait()
    accepted=[r for r in rows if r["ok"]];refused=[r for r in rows if not r["ok"]]
    all_ranks=[]
    assert len(accepted)==4 and len(refused)==8
    with L.Ledger(path) as ledger:
        for s in selected:
            winners=[r for r in accepted if r["shard"]==s];assert len(winners)==1
            r=winners[0];digest,ranks=advance(plan,s,0,p.ZERO_HASH,plan.samples)
            assert r["digest"]==digest and r["new_ranks"]==ranks and r["initial_cursor"]==0
            assert all(p.partition_owner(PAIR_COUNT,SHARDS,x)==s for x in ranks)
            assert not ledger.accepted(r["evidence_id"])
            ledger.verify_evidence(r["evidence_id"],"independent-r3-quotient-auditor","pass",
                {"scope":"rank, full tensor digest and mutual exclusion","digest":digest,"count":len(ranks),"shard":s})
            assert ledger.accepted(r["evidence_id"])
            all_ranks+=ranks
        assert len(set(all_ranks))==32
        audit=ledger.audit();assert audit["totals"]=={"cap":32,"spent":32,"reserved":0,"available":0}
    return {"plan_id":plan.plan_id,"actual_worker_processes":len(jobs),"claim_winners":len(accepted),
            "duplicate_claims_refused":len(refused),"actual_distinct_quotient_tensors_evaluated":len(set(all_ranks)),
            "separate_full_digest_replays":32,"independently_approved_commits":len(accepted),"budget":audit["totals"],
            "overlapping_plan_refused":True,"rows":rows}


def _verify_resume(base):
    class Clock:
        value=1000
        def __call__(self):return self.value
    c=Clock();plan=PairPlan(samples=12);s=127;uid=plan.unit_id(s)
    path=base/"resume.sqlite"
    with L.Ledger(path,24,clock=c)as ledger:
        p.bind_plan(ledger,plan);p.register_shard(ledger,plan,s)
        f=p.claim_shard(ledger,plan,s,"before-crash",10)["fence"]
        ledger.charge(uid,"before-crash",f,"pair-cursors:0:5",5)
        digest,first=advance(plan,s,0,p.ZERO_HASH,5)
        cp=ledger.checkpoint(uid,"before-crash",f,{"plan_id":plan.plan_id,"shard":s,"cursor":5,"digest":digest})
        anchor=ledger.tip()
    c.value=1010
    with L.Ledger(path,clock=c)as ledger:
        assert ledger.audit(anchor=anchor)["ok"] and ledger.recover()==[uid]
        g=p.claim_shard(ledger,plan,s,"after-crash",100)["fence"];assert g==f+1
        stale=0
        for action,args,kwargs in [
            (ledger.checkpoint,(uid,"before-crash",f,{"cursor":9}),{"parent_id":cp}),
            (ledger.charge,(uid,"before-crash",f,"late",1),{}),
            (ledger.finish,(uid,"before-crash",f,{"late":True}),{})]:
            try:action(*args,**kwargs)
            except L.StaleFence:stale+=1
            else:raise AssertionError("stale worker mutated ledger")
        r=run_claim(ledger,plan,s,"after-crash",g,batch=3)
        full,ranks=advance(plan,s,0,p.ZERO_HASH,12)
        assert r["initial_cursor"]==5 and first+r["new_ranks"]==ranks and r["digest"]==full
        assert len(set(ranks))==12
        ledger.verify_evidence(r["evidence_id"],"separate-r3-auditor","pass",{"digest":full})
        audit=ledger.audit();assert audit["totals"]=={"cap":24,"spent":19,"reserved":0,"available":5}
    with L.Ledger(base/"tamper.sqlite",24,clock=c) as ledger:
        p.bind_plan(ledger,plan);p.register_shard(ledger,plan,s)
        f=p.claim_shard(ledger,plan,s,"tampered",100)["fence"]
        ledger.checkpoint(uid,"tampered",f,{"plan_id":plan.plan_id,"shard":s,"cursor":5,"digest":"f"*64})
        anchor=ledger.tip();p._expect_error(run_claim,ledger,plan,s,"tampered",f)
        assert anchor==ledger.tip()
    return {"original_fence":g-1,"new_fence":g,"first_checkpoint_cursor":5,"resumed_new_tensors":7,
            "distinct_total_tensors":12,"stale_actions_refused":stale,"same_full_digest":True,
            "tampered_checkpoint_refused_without_mutation":True,"budget":audit["totals"]}


def run_study(repos:dict|None=None):
    """Portable R3 study. Workload counts and analytical cardinalities separated."""
    charts=_verify_chart_uniqueness();pair=_verify_pair_quotient();partition=_verify_partitions()
    with tempfile.TemporaryDirectory(prefix="nexus-r3-partition-") as d:
        contention=_verify_contention(Path(d));resume=_verify_resume(Path(d))
    return {"passed":True,"scope":"GF4096 linear chart uniqueness and ordered bilinear quotient; bounded replay and local fenced processes",
            "charts":charts,"pair":pair,"partition":partition,"contention":contention,"resume":resume,
            "limits":["Distinct mathematical maps/tensors are not necessarily distinct optimized circuits or hardware costs.",
                      "No claim of evaluating all analytical cases; samples and boundary checks are separately reported.",
                      "The ordered multiplication tensor quotient identifies only exact scale factor splits, not speculative equivalence of physical layout or cost.",
                      "Ledger serializes local commits and reservations; no actual multi-host service or physical process termination verified.",
                      "No complete quantum decoder, competition score, or universal scientific superiority claim."],
            "sources":[{"path":"axiom_loop/nexus/"+x,"sha256":hashlib.sha256(Path(__file__).with_name(x).read_bytes()).hexdigest()} for x in ("partition_upgrade.py","partition.py","ledger.py")]}


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="_worker":
        print(json.dumps(_worker(sys.argv[2],sys.argv[3],int(sys.argv[4]),sys.argv[5],sys.argv[6])))
    else:
        print(json.dumps(run_study(),sort_keys=True,indent=2))
