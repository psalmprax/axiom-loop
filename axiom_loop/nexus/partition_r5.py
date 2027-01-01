"""AXIOM-NEXUS R5 exact chart/layout rank space and equivariant compiler cache.

A coordinate wire permutation is a semantic transformation, not an
instruction to reuse gates blindly. The cache admits only abstract all-to-all
positive-control CX/CCX circuits with unweighted count and dependency depth;
it maps every gate into the requested physical coordinates and independently
certifies the actual target tensor. Hardware topology and weighted costs are
not silently declared permutation invariant.
"""
from __future__ import annotations
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import math
import random
import subprocess
import tempfile
import threading
import time

from . import partition as p
from . import partition_r4 as r4
from . import partition_upgrade as r3
from . import geometry_r3 as gr3
from . import geometry_upgrade as gu
from . import ledger as L

N=12
F=4095
ORDERS=math.factorial(N)
LAYOUT_COUNT=ORDERS**3
COST="abstract-all-to-all-cx-ccx-unweighted-wire-dependency-depth/1"
ROOT=Path(__file__).resolve().parent
IDENTITY=tuple(range(N))


def order(q):
    if not isinstance(q,(tuple,list)) or len(q)!=N:raise ValueError("12-wire bijection required")
    p.permutation_rank(q)
    return tuple(q)


def _perm_mask(x,q):
    return sum(((x>>j)&1)<<i for i,j in enumerate(q))

def perm_mask(x,q):
    p._int(x,"coordinate vector",0,F+1);q=order(q)
    return _perm_mask(x,q)


def inverse_order(q):
    q=order(q)
    return tuple(q.index(j)for j in range(N))


@dataclass(frozen=True)
class LayoutJob:
    chart:tuple[int,int,int]
    left:tuple[int,...]
    right:tuple[int,...]
    output:tuple[int,...]
    def __post_init__(self):
        # Enforce immutable strictly typed representation even for API callers.
        if any(not isinstance(q,tuple)for q in (self.chart,self.left,self.right,self.output)):
            raise ValueError("immutable job tuples required")
        r4.group(self.chart);order(self.left);order(self.right);order(self.output)


@dataclass(frozen=True)
class LayoutSpace:
    orbit:r4.OrbitSpace
    @property
    def size(self):return self.orbit.size*LAYOUT_COUNT
    @property
    def raw_labels(self):return r4.ORDER*LAYOUT_COUNT
    def rank(self,j:LayoutJob):
        if not isinstance(j,LayoutJob):raise ValueError("layout job required")
        k=self.orbit.rank(j.chart)
        return (((k*ORDERS)+p.permutation_rank(j.left))*ORDERS+p.permutation_rank(j.right))*ORDERS+p.permutation_rank(j.output)
    def unrank(self,rank):
        p._int(rank,"physical state rank",0,self.size)
        a,o=divmod(rank,ORDERS);a,q=divmod(a,ORDERS);a,l=divmod(a,ORDERS)
        return LayoutJob(self.orbit.unrank(a),p.permutation_unrank(N,l),p.permutation_unrank(N,q),p.permutation_unrank(N,o))
    def canonical_chart(self,j):
        self.rank(j)
        return self.orbit.unrank(self.orbit.rank(j.chart))


def permute_terms(terms,j):
    return tuple(sorted((_perm_mask(a,j.left),_perm_mask(b,j.right),_perm_mask(z,j.output))for a,b,z in terms))


def permute_tensor(tensor,j):
    return [[_perm_mask(tensor[a][b],j.output)for b in j.right]for a in j.left]


def lift_gates(gates,j):
    """Old-index → new-index (inverse permutation) independently on each leg."""
    maps=[inverse_order(q)for q in (j.left,j.right,j.output)]
    out=[]
    for gate in gates:
        if not isinstance(gate,(list,tuple)) or not gate:raise ValueError("gate format")
        op,*qs=gate
        if op not in ("CX","CCX") or len(qs)!=(2 if op=="CX"else 3) or len(set(qs))!=len(qs):
            raise ValueError("unsupported operation")
        if any(type(x)is not int or not 0<=x<3*N for x in qs):raise ValueError("unsupported wire")
        out.append([op,*[(x//N)*N+maps[x//N][x%N]for x in qs]])
    return out


class CompilePlan:
    """Immutable verified context: tensor, physical chart, exact term orbit.

    Cache keys include source basis and terms, native optimizer content,
    algorithm seed/budget and cost semantics. Layout is intentionally absent
    from the canonical key but retained in each verified physical request.
    """
    def __setattr__(self,name,value):
        if getattr(self,"_sealed",False):
            raise AttributeError("compile context is immutable")
        object.__setattr__(self,name,value)

    def __init__(self,terms,cols,tensor,*,cost=COST):
        if cost!=COST:raise ValueError("layout covariance unsupported for this cost model")
        self.cost=cost
        self.cols=tuple(cols)
        if len(self.cols)!=N or any(type(x)is not int or not 1<=x<=F for x in self.cols):
            raise ValueError("left basis")
        # No assumption of the tensor chart: require each 12x12 source entry
        # to be exactly L(e_i)*e_j in the polynomial right/output basis.
        expected=[[p.gf_mul(x,1<<j)for j in range(N)]for x in self.cols]
        if tensor!=expected:raise ValueError("unsupported physical source chart")
        # Coeff independently checks invertibility; zero/dependent basis refuses.
        for j in range(N):gu.coeff(self.cols,1<<j)
        raw=tuple(tuple(t)for t in terms)
        self.logs=r4.terms_to_log(raw,self.cols)
        self.terms=tuple(sorted(raw));self.tensor=tuple(tuple(row)for row in expected)
        if r4.tensor_from_terms(self.terms)!=expected:raise ValueError("factor decomposition does not reproduce physical source")
        H,counts=r4.exact_stabilizer(self.logs)
        self.space=LayoutSpace(r4.OrbitSpace(H));self.stabilizer_checks=counts
        self.plan_id=gu.digest({"schema":"nexus-r5-layout-plan/1","terms":[list(x)for x in self.terms],
                                "cols":list(self.cols),"tensor":[list(x)for x in self.tensor],
                                "stabilizer":[list(x)for x in H],"cost":COST})
        self._sealed=True
    def canonical_terms(self,j):
        q=self.space.canonical_chart(j)
        return r4.terms_from_log(r4.transform_log(self.logs,q),self.cols)
    def materialize(self,j):
        transform=self.canonical_terms(j)
        return permute_terms(transform,j),permute_tensor(self.tensor,j)
    def validate_request(self,j,terms,tensor):
        expected_t,expected_tensor=self.materialize(j)
        if expected_t!=tuple(sorted(tuple(x)for x in terms)) or expected_tensor!=tensor:
            raise ValueError("request does not match exact layout and canonical chart")
        return self.space.rank(j)
    def cache_key(self,j,native_sha,seed,trials):
        self.space.rank(j)
        if type(native_sha)is not str or len(native_sha)!=64 or any(c not in "0123456789abcdef"for c in native_sha):
            raise ValueError("native source hash")
        p._int(seed,"optimizer seed",0,1<<64);p._int(trials,"optimizer trials",0,1_000_001)
        return gu.digest({"schema":"nexus-r5-layout-cache/1","plan":self.plan_id,
                          "orbit_rank":self.space.orbit.rank(j.chart),"native_executable_sha256":native_sha,
                          "seed":seed,"trials":trials,"cost":self.cost})
    def cache_receipt(self,j,canonical_gates,native_sha,seed,trials):
        """Content-bound receipt; actual custody is the fenced ledger entry."""
        return {"schema":"nexus-r5-cache-receipt/1",
                "cache_key":self.cache_key(j,native_sha,seed,trials),
                "canonical_terms_sha256":gu.digest([list(x)for x in self.canonical_terms(j)]),
                "gate_sha256":gu.digest(canonical_gates),"resources":gu.resources(canonical_gates)}

    def lift(self,j,canonical_gates,receipt,native_sha,seed,trials):
        if receipt!=self.cache_receipt(j,canonical_gates,native_sha,seed,trials):
            raise ValueError("cache entry does not bind source, chart, model, parameters and exact gate artifact")
        if gu.symbolic(canonical_gates)!=gu.expected_anf(self.tensor):
            raise ValueError("canonical gate semantics not certified")
        terms,tensor=self.materialize(j)
        if r4.tensor_from_terms(terms)!=tensor:
            raise ValueError("requested layout terms inconsistent")
        gates=lift_gates(canonical_gates,j)
        if gu.symbolic(gates)!=gu.expected_anf(tensor):
            raise ValueError("lifted gate semantics invalid")
        if gu.resources(gates)!=gu.resources(canonical_gates):
            raise ValueError("abstract resource covariance failed")
        return gates


def _intersection_certificate():
    """Independent 144 chart candidates with C(1) a one-hot vector."""
    found=[]
    for k in range(N):
        for i in range(N):
            cols=[p.chart_apply(k,1<<i,1<<j)for j in range(N)]
            if sorted(cols)==[1<<j for j in range(N)]:found.append([k,1<<i])
    assert found==[[0,1]]
    # Polynomial coordinate permutation group ∩ semilinear charts = identity.
    return {"actual_intersection_candidates":144,"intersection_members":found,
            "proof":"If R1^-1 T(P1 u,Q1 v)=R2^-1 T(P2 u,Q2 v), conjugate the left permutation by L to obtain A(x)B(y)=C(xy), with B,C polynomial wire permutations. Let a=A(1),b=B(1). Restricting x or y to 1 gives A=aσ, B=bσ, C=abσ, where σ is an additive multiplicative unital field automorphism, hence a Frobenius power. Both B and C lie in the proved trivial polynomial-permutation/semilinear intersection; forcing k=0,a=b=1 makes all three relative permutations identity. Thus ordered layout triples have distinct physical tensors."}


def _compile(native,work,terms,name,seed,trials):
    """Actual unmodified R3 C++ rank42 optimizer."""
    inp=work/(name+".terms");s=work/(name+".seed");out=work/(name+".plan")
    inp.write_text("\n".join(" ".join(map(str,t))for t in terms)+"\n")
    s.write_text("0 0 0 0\n"+" ".join(map(str,range(42)))+"\n"+(" ".join(["-1"]*42)+"\n")*3)
    start=time.monotonic_ns()
    proc=subprocess.run([str(native),str(inp),str(s),str(out),str(trials),str(seed)],check=True,
                        capture_output=True,text=True,timeout=60)
    ms=(time.monotonic_ns()-start)//1_000_000
    plan=gu.parse_plan(out);g=gu.emit(terms,plan);res=gu.resources(g)
    if plan["trials"]!=trials or res["ccx"]!=42 or res["width"]!=36 or res["scratch"]!=0:
        raise AssertionError("native compile resource mismatch")
    if not any(x.startswith("final ") and f"trials {trials} " in x for x in proc.stdout.splitlines()):
        raise AssertionError("native trial commitment")
    return g,ms


def _jobs(space,seed):
    rng=random.Random(seed)
    ranks=sorted(rng.sample(range(space.orbit.size),6))
    result={}
    for rank in ranks:
        layouts=set()
        while len(layouts)<4:
            layouts.add(tuple(tuple(rng.sample(range(N),N))for _ in range(3)))
        jobs=[]
        for q in sorted(layouts):
            for chart in space.orbit.aliases(rank):
                jobs.append(LayoutJob(chart,*q))
        result[rank]=jobs
    return result


def _literal_gate_audit(gates,tensor,seed):
    rng=random.Random(seed);checks=0
    for i in range(N):
        for j in range(N):
            a=1<<i;b=1<<j;z=rng.randrange(F+1)
            want=a|(b<<12)|((z^tensor[i][j])<<24)
            assert gu.literal(gates,a|(b<<12)|(z<<24))==want;checks+=1
    for _ in range(16):
        a,b,z=[rng.randrange(F+1)for _ in range(3)];t=z
        for i in range(N):
            if a>>i&1:
                for j in range(N):
                    if b>>j&1:t^=tensor[i][j]
        assert gu.literal(gates,a|(b<<12)|(z<<24))==a|(b<<12)|(t<<24)
        checks+=1
    return checks


def _verify_large_partition(plan,label):
    rng=random.Random(3105512026+label)
    s=plan.space;ranks={0,s.size-1,LAYOUT_COUNT-1,LAYOUT_COUNT}
    while len(ranks)<50000:ranks.add(rng.randrange(s.size))
    for k in ranks:
        j=s.unrank(k);assert s.rank(j)==k
        for g in s.orbit.aliases(s.orbit.rank(j.chart)):
            assert s.rank(LayoutJob(g,j.left,j.right,j.output))==k
    # Explicitly enumerate a disjoint sample of actual transformed tensor
    # states, not all analytical labels. Verify independent direct field maps
    # and physical term reconstruction, including different chart aliases.
    tensor_set=set();pairs=set();actual=0;direct_coeff_checks=0
    for rank in rng.sample(sorted(ranks),1024):
        j=s.unrank(rank);t,T=plan.materialize(j)
        # Direct unnormalized autotopism + independent coordinate permutation.
        raw=r4._direct_transform(plan.terms,plan.cols,j.chart)
        assert t==permute_terms(raw,j) and r4.tensor_from_terms(t)==T
        for i in range(N):
            for k in range(N):
                z=p.gf_mul(plan.cols[j.left[i]],1<<j.right[k])
                assert T[i][k]==sum(((z>>j.output[b])&1)<<b for b in range(N))
                direct_coeff_checks+=1
        pairs.add((tuple(map(tuple,T)),t));tensor_set.add(tuple(map(tuple,T)));actual+=1
    assert len(pairs)==actual and len(tensor_set)==actual
    # Same layout, multiple distinct chart representatives: same tensor,
    # different decompositions. Cache must NOT collapse these.
    fixed=(IDENTITY,IDENTITY,IDENTITY);term_states=set()
    for rnk in rng.sample(range(s.orbit.size),256):
        j=LayoutJob(s.orbit.unrank(rnk),*fixed);t,T=plan.materialize(j)
        assert T==[list(x)for x in plan.tensor];term_states.add(t)
    assert len(term_states)==256
    # One million actual interval boundaries over exact large rank space.
    prior=0;count=0;shards=1_000_000
    for i in range(shards):
        it=p.partition_interval(s.size,shards,i)
        assert it.start==prior and p.partition_owner(s.size,shards,it.start)==i
        assert p.partition_owner(s.size,shards,it.stop-1)==i
        prior=it.stop;count+=it.size
    assert prior==s.size and count==s.size
    return {"raw_layout_labels_analytic":s.raw_labels,"distinct_physical_tensor_decomposition_pairs_analytic":s.size,
            "canonical_compiler_jobs_analytic":s.orbit.size,"layout_orbit_size":LAYOUT_COUNT,
            "stabilizer_order":len(s.orbit.stabilizer),"exact_rank_roundtrips":len(ranks),
            "actual_distinct_full_physical_pairs":actual,"actual_independent_tensor_coefficients":direct_coeff_checks,
            "actual_fixed_layout_distinct_chart_term_states":len(term_states),
            "actual_partition_boundaries":shards,"partition_analytic_coverage":count,"gap":0,"overlap":0}


def _verify_native(plan,label,native,work,native_sha):
    jobs=_jobs(plan.space,3105522026+label)
    seed=3105532026+label;trials=96
    # A true concurrent canonical cache: all layout aliases for one chart
    # race for the same immutable ledger unit. Only the winning fenced
    # worker may invoke the C++ compiler. Losers refuse instead of duplicating
    # the native search. Distinct chart candidates are separate ledger units.
    db=work/f"cache-{label}.sqlite"
    with L.Ledger(db,len(jobs))as ledger:
        for i,(rank,items)in enumerate(jobs.items()):
            keys={plan.cache_key(j,native_sha,seed,trials)for j in items};assert len(keys)==1
            key=keys.pop()
            ledger.register_unit(i+1,{"plan_id":plan.plan_id,"orbit_rank":rank,"cache_key":key},1,exclusion_key=key)
    raw_calls=0;cache_calls=0;direct_calls=0;duplicate_refused=0;literal_checks=0
    raw_native_ms=0;cache_native_ms=0;direct_native_ms=0
    digest_matches=0;row_records=[];direct_delta={"better":0,"worse":0,"tie":0,"mixed":0}
    bad_controls={"wrong_layout":0,"wrong_gate_permutation":0,"tampered_cache_gate_commitment":0,"tampered_cache_term_commitment":0}
    for i,(rank,items)in enumerate(jobs.items()):
        key=plan.cache_key(items[0],native_sha,seed,trials)
        gate_terms=plan.canonical_terms(items[0]);barrier=threading.Barrier(len(items))
        def attempt(entry):
            j_index,j=entry;worker=f"layout-{label}-{rank}-{j_index}"
            with L.Ledger(db)as ld:
                barrier.wait(timeout=30)
                try:claim=ld.claim(i+1,worker,60_000)
                except L.Conflict:return {"ok":False}
                ld.charge(i+1,worker,claim["fence"],"native-compile",1)
                g,ms=_compile(native,work,gate_terms,f"cache-{label}-{rank}",seed,trials)
                if gu.symbolic(g)!=gu.expected_anf(plan.tensor):raise AssertionError("bad canonical compile")
                receipt=plan.cache_receipt(j,g,native_sha,seed,trials)
                assert receipt["cache_key"]==key
                eid=ld.finish(i+1,worker,claim["fence"],receipt)
                return {"ok":True,"evidence_id":eid,"gates":g,"receipt":receipt,"ms":ms}
        with ThreadPoolExecutor(max_workers=len(items))as pool:out=list(pool.map(attempt,enumerate(items)))
        win=[x for x in out if x["ok"]];assert len(win)==1
        duplicate_refused+=len(out)-1;cache_calls+=1
        canonical=win[0]["gates"];cache_native_ms+=win[0]["ms"]
        # Independent exact symbolic check before evidence admission.
        with L.Ledger(db)as ld:
            assert gu.symbolic(canonical)==gu.expected_anf(plan.tensor)
            ev=ld.db.execute("SELECT body FROM evidence WHERE evidence_id=?",(win[0]["evidence_id"],)).fetchone()
            entry=json.loads(ev["body"])["payload"]
            assert entry==win[0]["receipt"]==plan.cache_receipt(items[0],canonical,native_sha,seed,trials)
            ld.verify_evidence(win[0]["evidence_id"],"r5-cache-auditor","pass",
                {"cache_key":key,"gate_sha256":gu.digest(canonical),"exact_anf":True})
            assert ld.accepted(win[0]["evidence_id"])
        physical_seen={}
        for jx,j in enumerate(items):
            terms,T=plan.materialize(j)
            physical_rank=plan.validate_request(j,terms,T)
            physical_basis=[list(j.left),list(j.right),list(j.output)]
            # Reference arm repeats the *same canonical equivariant* optimizer
            # call for each labelled request; not a claim that the old native
            # heuristic is coordinate equivariant.
            raw,ms=_compile(native,work,gate_terms,f"raw-{label}-{rank}-{jx}",seed,trials)
            raw_calls+=1;raw_native_ms+=ms
            direct_equiv=plan.lift(j,raw,plan.cache_receipt(j,raw,native_sha,seed,trials),native_sha,seed,trials)
            cached=plan.lift(j,canonical,entry,native_sha,seed,trials)
            assert gu.digest(cached)==gu.digest(direct_equiv)
            digest_matches+=1
            literal_checks+=_literal_gate_audit(cached,T,3105542026+label+jx)
            literal_checks+=_literal_gate_audit(direct_equiv,T,3105542026+label+jx)
            # Separately execute conventional native heuristic directly on
            # each distinct physical job (no H duplicates). It may produce a
            # different count/depth even though both circuits are exact.
            if physical_rank not in physical_seen:
                direct,ms=_compile(native,work,terms,f"physical-{label}-{rank}-{jx}",seed,trials)
                direct_calls+=1;direct_native_ms+=ms
                assert gu.symbolic(direct)==gu.expected_anf(T)
                literal_checks+=_literal_gate_audit(direct,T,3105542026+label+jx)
                rc,rd=gu.resources(cached),gu.resources(direct)
                a=(rc["cx"],rc["wire_dependency_depth"]);b=(rd["cx"],rd["wire_dependency_depth"])
                kind="tie"if a==b else "better"if a[0]<=b[0]and a[1]<=b[1] else "worse"if b[0]<=a[0]and b[1]<=a[1] else "mixed"
                direct_delta[kind]+=1
                physical_seen[physical_rank]={"rank":physical_rank,"layout":physical_basis,"raw_chart":list(j.chart),
                    "term_commitment":gu.digest([list(x)for x in terms]),"tensor_commitment":gu.digest(T),
                    "equivariant_gate_sha256":gu.digest(cached),"direct_physical_gate_sha256":gu.digest(direct),
                    "equivariant_resources":rc,"direct_physical_resources":rd,"equivariant_vs_direct":kind}
                # Wrong physical target/layout and wrong gate permutation use
                # actual native gates and complete ANF mismatch check.
                wrong=LayoutJob(j.chart,j.left,j.right,tuple(reversed(j.output)))
                with_error=False
                try:plan.validate_request(wrong,terms,T)
                except ValueError:with_error=True
                assert with_error;bad_controls["wrong_layout"]+=1
                wrongg=lift_gates(canonical,wrong)
                assert gu.symbolic(wrongg)!=gu.expected_anf(T)
                bad_controls["wrong_gate_permutation"]+=1
                for field,control in (("gate_sha256","tampered_cache_gate_commitment"),("canonical_terms_sha256","tampered_cache_term_commitment")):
                    fake={**entry,field:"0"*64 if entry[field]!="0"*64 else "f"*64}
                    p._expect_error(plan.lift,j,canonical,fake,native_sha,seed,trials)
                    bad_controls[control]+=1
        row_records.extend(physical_seen.values())
    with L.Ledger(db)as ld:
        audit=ld.audit();assert audit["totals"]=={"cap":len(jobs),"spent":len(jobs),"reserved":0,"available":0}
    assert raw_calls==cache_calls+duplicate_refused and digest_matches==raw_calls
    return {"raw_labelled_jobs_executed":raw_calls,"canonical_cache_compiler_calls":cache_calls,
            "actual_cache_claim_winners":cache_calls,"actual_duplicate_claims_refused":duplicate_refused,
            "native_calls_avoided_at_equal_equivariant_coverage":duplicate_refused,
            "native_trials_avoided":duplicate_refused*trials,"trials_per_call":trials,
            "same_gate_digest_matches":digest_matches,"independent_physical_native_calls":direct_calls,
            "actual_literal_native_gate_replays":literal_checks,"all_dirty_anf_exact":True,
            "equivariant_vs_direct_physical_native":direct_delta,
            "raw_repeated_canonical_ms":raw_native_ms,"cached_canonical_ms":cache_native_ms,
            "direct_physical_native_ms":direct_native_ms,"ledger_totals":audit["totals"],
            "negative_controls":bad_controls,"physical_rows":row_records}


def _stale_controls(plans,native_sha):
    old=plans[1];row=json.loads((ROOT/"geometry-r4-orbit-fixture.json").read_text())
    changed=next(x for x in row if x["name"]=="rank-best2-1-0.txt")
    assert changed["label"]==1
    new=CompilePlan(changed["terms"],old.cols,[list(x)for x in old.tensor])
    assert len(old.space.orbit.stabilizer)==3 and len(new.space.orbit.stabilizer)==1
    g0=(0,0,0);g1=(1365,1365,0)
    j=LayoutJob(g0,IDENTITY,IDENTITY,IDENTITY);alias=LayoutJob(g1,IDENTITY,IDENTITY,IDENTITY)
    assert old.space.rank(j)==old.space.rank(alias) and new.space.rank(j)!=new.space.rank(alias)
    assert new.materialize(j)[0]!=new.materialize(alias)[0] and new.materialize(j)[1]==new.materialize(alias)[1]
    stale=old.cache_receipt(j,[],native_sha,123,96)
    assert stale["cache_key"]!=new.cache_key(j,native_sha,123,96)
    p._expect_error(new.lift,j,[],stale,native_sha,123,96)
    try:old.plan_id="mutated"
    except AttributeError:pass
    else:raise AssertionError("immutable compile plan mutated")
    # Even within an unchanged chart, changing search seed/trials or source
    # optimizer hash forms a separate cache coordinate.
    base=old.cache_key(j,native_sha,123,96)
    assert base!=old.cache_key(j,native_sha,124,96) and base!=old.cache_key(j,native_sha,123,97)
    other="0"*64 if native_sha!="0"*64 else "f"*64
    assert base!=old.cache_key(j,other,123,96)
    assert base!=plans[0].cache_key(j,native_sha,123,96)
    p._expect_error(CompilePlan,old.terms,old.cols,[list(x)for x in old.tensor],cost="hardware-weighted-lattice")
    p._expect_error(LayoutJob,g0,(0,)*N,IDENTITY,IDENTITY)
    p._expect_error(LayoutJob,(0,0,True),IDENTITY,IDENTITY,IDENTITY)
    p._expect_error(old.space.unrank,old.space.size)
    p._expect_error(old.space.unrank,-1)
    return {"old_stabilizer_order":3,"changed_actual_stabilizer_order":1,
            "stale_alias_separated":True,"stale_cache_entry_refused":True,"immutable_context_mutation_refused":True,
            "distinct_search_seed_budget_source_and_physical_basis_keys":True,
            "hardware_cost_model_refused":True,"malformed_jobs_and_rank_refused":4,
            "changed_factor_source":changed["name"]}


def run_study(repos:dict|None=None):
    rows=gr3.fixture()["rows"]
    plans=[CompilePlan(x["payload"]["terms"],x["payload"]["field"]["left_to_poly"],x["payload"]["source_tensor"])for x in rows]
    intersection=_intersection_certificate();native_src=ROOT/"geometry_r3.cpp";native_source_sha=hashlib.sha256(native_src.read_bytes()).hexdigest()
    results=[]
    with tempfile.TemporaryDirectory(prefix="nexus-r5-layout-")as td:
        w=Path(td);native=w/"native_optimizer"
        subprocess.run(["g++","-O3","-std=c++17",str(native_src),"-o",str(native)],check=True,capture_output=True,timeout=90)
        native_sha=hashlib.sha256(native.read_bytes()).hexdigest()
        for label,plan in enumerate(plans):
            results.append({"label":label,"plan_id":plan.plan_id,"stabilizer":[list(x)for x in plan.space.orbit.stabilizer],
                            "rank_space":_verify_large_partition(plan,label),"native":_verify_native(plan,label,native,w,native_sha)})
    stale=_stale_controls(plans,native_sha)
    sums={k:sum(r["native"][k]for r in results)for k in
          ("raw_labelled_jobs_executed","canonical_cache_compiler_calls","actual_cache_claim_winners","actual_duplicate_claims_refused",
           "native_calls_avoided_at_equal_equivariant_coverage","native_trials_avoided","same_gate_digest_matches",
           "independent_physical_native_calls","actual_literal_native_gate_replays")}
    result={"passed":True,"scope":"Joint exact physical-layout/decomposition rank space and concurrent native equivariant compiler cache",
            "intersection":intersection,"rank_proof":"Physical layout permutation triples are injective by the ordered field autotopism intersection certificate. For a fixed layout, rank-one multisets are distinct exactly modulo the R4 stabilizer H. Mixed-radix rank is (H\\G)×S12³; half-open shard boundaries telescope. No assertion merges different physical tensors or gate sequences.",
            "compilation_proof":"Under the stated unweighted all-to-all cost model, a bijective within-leg relabeling preserves CX/CCX semantics, gate count and wire dependency depth. Compile a canonical exact factor multiset once per immutable tensor/basis/term/stabilizer/native source/seed/trials context, then lift each requested layout and check requested tensor, ANF and resources. Conventional direct native heuristic is separately measured and need not be equivariant.",
            "rows":results,"native_totals":sums,"stale_controls":stale,"native_source_sha256":native_source_sha,"native_executable_sha256":native_sha,
            "raw_labels_analytic_across_two_plans":sum(x["rank_space"]["raw_layout_labels_analytic"]for x in results),
            "distinct_physical_states_analytic_across_two_plans":sum(x["rank_space"]["distinct_physical_tensor_decomposition_pairs_analytic"]for x in results),
            "canonical_compiler_jobs_analytic_across_two_plans":sum(x["rank_space"]["canonical_compiler_jobs_analytic"]for x in results),
            "limits":["Analytic rank cardinalities are not executed trials, agents, distinct circuits or hardware costs.",
                      "The cache implements an equivariant policy; a conventional direct native optimizer can obtain different resources on permuted physical coordinates. No universal improvement claimed.",
                      "All-to-all unit count/dependency depth only; hardware topology, layout routing, calibrated noise, timing and weighted costs explicitly refused.",
                      "Cross-plan states may be related, conservatively kept separate because their actual reducer bases and source provenance differ; aggregate count is plan-tagged.",
                      "Local threaded SQLite lease admission tested; no production multi-host deployment or full decoder score claim."],
            "sources":[{"path":"axiom_loop/nexus/"+x,"sha256":hashlib.sha256((ROOT/x).read_bytes()).hexdigest()}for x in
                       ("partition_r5.py","partition_r4.py","partition_upgrade.py","partition.py","ledger.py","geometry_upgrade.py",
                        "geometry_r3.py","geometry_r3.cpp","geometry-r2-baseline.json","geometry-r4-orbit-fixture.json")]}
    return result


if __name__=="__main__":
    print(json.dumps(run_study(),sort_keys=True,indent=2))
