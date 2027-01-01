"""R4 exact autotopism orbit reduction of two actual GF(4096) decompositions.

This is decomposition-search pruning, not deduplication of arbitrary circuits
with equal semantics. Only sorted rank-one term multisets proven identical are
compiled once, with the same deterministic search budget and seed. All
analytic orbit cardinalities and actual executed native calls are separate.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import random
import subprocess
import tempfile
import time

from . import partition as p
from . import partition_upgrade as r3
from . import geometry_upgrade as gu
from . import geometry_r3 as gr3

N=12
F=4095
ORDER=N*F*F
SHARDS=1_000_000
U=(1,)*N
IDENTITY=(0,0,0)
ROOT=Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def field_tables():
    """Primitive chart generator and nondegenerate absolute-trace pairing."""
    pows=[1]
    for _ in range(1,F):
        pows.append(r3.ref_mul(pows[-1],2))
    if len(set(pows))!=F or r3.ref_mul(pows[-1],2)!=1 or set(pows)!=set(range(1,F+1)):
        raise ValueError("two does not generate all nonzero field coordinates")
    log={x:i for i,x in enumerate(pows)}
    trace=[]
    for x in range(F+1):
        t=y=x
        for _ in range(1,N):
            y=r3.ref_mul(y,y);t^=y
        if t not in (0,1):raise ValueError("absolute trace outside F2")
        trace.append(t)
    masks=tuple(sum(trace[r3.ref_mul(x,1<<j)]<<j for j in range(N))for x in range(F+1))
    bymask={m:l for l,m in enumerate(masks)}
    if len(bymask)!=F+1:raise ValueError("trace pairing is degenerate")
    return tuple(pows),log,tuple(trace),masks,bymask


def group(g):
    if not isinstance(g,(tuple,list)) or len(g)!=3:raise ValueError("group triple")
    a,b,k=g
    p._int(a,"left scale exponent",0,F);p._int(b,"right scale exponent",0,F)
    p._int(k,"Frobenius",0,N)
    return a,b,k


def group_mul(g,h):
    """Chart composition g∘h; field scale exponents modulo 4095."""
    a,b,k=group(g);c,d,j=group(h);q=1<<k
    return (a+q*c)%F,(b+q*d)%F,(k+j)%N


def group_inv(g):
    a,b,k=group(g);q=pow(1<<k,-1,F)
    return (-q*a)%F,(-q*b)%F,(-k)%N


def validate_terms(terms):
    if not isinstance(terms,(tuple,list)) or not terms:raise ValueError("nonempty decomposition required")
    out=[]
    for t in terms:
        if not isinstance(t,(tuple,list)) or len(t)!=3:raise ValueError("rank-one triple")
        for x in t:p._int(x,"logarithmic term coefficient",0,F)
        out.append(tuple(t))
    return tuple(sorted(out))


def transform_log(terms,g):
    """Right action T·g = C_g^-1 ◦ T(A_g u,B_g v), preserving multiplicities."""
    a,b,k=group(g);q=pow(1<<k,-1,F)
    return tuple(sorted((q*(l+a)%F,q*(r+b)%F,q*(o-a-b)%F)for l,r,o in terms))


def terms_to_log(terms,cols):
    """Transport actual left-basis masks to polynomial trace coordinates."""
    if sorted(cols)==[] or len(cols)!=N or any(type(c)is not int or c<1 or c>F for c in cols):
        raise ValueError("invalid input basis")
    inv=[gu.coeff(cols,1<<j)for j in range(N)]
    _,log,_,_,bymask=field_tables();out=[]
    for t in terms:
        if len(t)!=3 or any(type(x)is not int or x<1 or x>F for x in t):raise ValueError("invalid rank-one mask")
        a,b,z=t
        ap=sum(gu.dot(a,x)<<j for j,x in enumerate(inv))
        out.append((log[bymask[ap]],log[bymask[b]],log[z]))
    return validate_terms(out)


def terms_from_log(terms,cols):
    pows,_,_,masks,_=field_tables()
    out=[]
    for l,r,o in terms:
        a=masks[pows[l]]
        alocal=sum(gu.dot(a,x)<<j for j,x in enumerate(cols))
        out.append((alocal,masks[pows[r]],pows[o]))
    return tuple(sorted(out))


def exact_stabilizer(terms):
    """Complete search: fix one anchor occurrence, try every target and Frobenius.

    For fixed k and target (L,R,O), the left and right mask equations uniquely
    determine a,b. Thus at most 12*rank distinct candidates need full replay
    even though the group has 201,228,300 elements.
    """
    s=validate_terms(terms);l,r,o=s[0];found=set();candidates=set()
    anchor_compatible=0
    for k in range(N):
        q=1<<k;qi=pow(q,-1,F)
        for L,R,O in s:
            a=(q*L-l)%F;b=(q*R-r)%F;g=(a,b,k)
            candidates.add(g)
            if qi*(o-a-b)%F!=O:continue
            anchor_compatible+=1
            if transform_log(s,g)==s:found.add(g)
    if IDENTITY not in found:raise AssertionError("identity missing")
    if any(group_inv(g)not in found or any(group_mul(g,h)not in found for h in found)for g in found):
        raise AssertionError("stabilizer is not a subgroup")
    return tuple(sorted(found)),{"anchor_pairs_checked":N*len(s),"distinct_candidate_group_elements":len(candidates),
                                 "anchor_output_compatible":anchor_compatible}


@dataclass(frozen=True)
class OrbitSpace:
    """Rank actual two orbit families, fail closed for unsupported H.

    Both measured stabilizers are diagonal scale subgroups with k=0. For a
    general stabilizer this compact rank scheme must not be used.
    """
    stabilizer:tuple[tuple[int,int,int],...]
    def __post_init__(self):
        if not isinstance(self.stabilizer,tuple):raise ValueError("immutable stabilizer required")
        d=len(self.stabilizer)
        if not d or F%d or self.stabilizer!=tuple((i*(F//d),i*(F//d),0)for i in range(d)):
            raise ValueError("unsupported stabilizer structure")
    @property
    def step(self):return F//len(self.stabilizer)
    @property
    def size(self):return ORDER//len(self.stabilizer)
    def representative(self,g):
        a,b,k=group(g)
        shift=(a//self.step)*self.step
        return a%self.step,(b-shift)%F,k
    def rank(self,g):
        a,b,k=self.representative(g)
        return (k*self.step+a)*F+b
    def unrank(self,rank):
        p._int(rank,"orbit rank",0,self.size)
        q,b=divmod(rank,F);k,a=divmod(q,self.step)
        return a,b,k
    def aliases(self,rank):
        g=self.unrank(rank)
        return tuple(group_mul(h,g)for h in self.stabilizer)


def verified_space(terms):
    H,receipt=exact_stabilizer(terms)
    return OrbitSpace(H),receipt


def prune_candidates(terms,cols,raw_groups):
    """Safe reusable planner boundary: compute, never trust, stabilizer.

    Return unique canonical raw ranks and each input label's quotient rank.
    Caller must fix physical chart and compiler search parameters for reuse.
    """
    logs=terms_to_log(terms,cols)
    space,_=verified_space(logs)
    ranks=[space.rank(g)for g in raw_groups]
    return {"representatives":[list(space.unrank(r))for r in sorted(set(ranks))],
            "representative_ranks":sorted(set(ranks)),"input_to_rank":ranks,
            "stabilizer":[list(g)for g in space.stabilizer],"analytical_size":space.size,
            "raw_count":len(ranks),"unique_count":len(set(ranks))}


def _direct_transform(terms,cols,g):
    """Independent literal mask transport in original physical coordinates.

    Here no trace/log conversion is used. Compute semilinear maps on each
    coordinate basis vector, transform parity masks and inverse output vector.
    """
    a,b,k=group(g);powers,_,_,_,_=field_tables()
    A,B=powers[a],powers[b]
    # Convert polynomial chart outputs to actual left coordinates.
    left=tuple(gu.coeff(cols,p.chart_apply(k,A,x))for x in cols)
    right=tuple(p.chart_apply(k,B,1<<i)for i in range(N))
    out=[]
    for l,r,z in terms:
        lnew=sum(gu.dot(l,x)<<j for j,x in enumerate(left))
        rnew=sum(gu.dot(r,x)<<j for j,x in enumerate(right))
        znew=p.chart_inverse(k,p.gf_mul(A,B),z)
        out.append((lnew,rnew,znew))
    return tuple(sorted(out))


def tensor_from_terms(terms):
    t=[[0]*N for _ in range(N)]
    for a,b,z in terms:
        for i in range(N):
            if a>>i&1:
                for j in range(N):
                    if b>>j&1:t[i][j]^=z
    return t


def _canonical_key(label,space,rank,seed,trials):
    """Key includes physical chart, rank and unchanged search parameters."""
    return (label,rank,seed,trials)


def _compile_actual(optimizer,work,terms,tag,seed,trials,expected,holdout):
    """Use actual R3 C++ search, emit literal gate list, prove all dirty targets."""
    inp=work/(tag+".terms");seedfile=work/(tag+".seed");out=work/(tag+".plan")
    inp.write_text("\n".join(" ".join(map(str,t))for t in terms)+"\n")
    # Fixed lex term order, with invalid pivot sentinel: native planner selects
    # legal pivots, then performs exactly the same deterministic trial budget.
    seedfile.write_text("0 0 0 0\n"+" ".join(map(str,range(42)))+"\n"+(" ".join(["-1"]*42)+"\n")*3)
    start=time.monotonic_ns()
    proc=subprocess.run([str(optimizer),str(inp),str(seedfile),str(out),str(trials),str(seed)],
                        check=True,capture_output=True,text=True,timeout=60)
    native_ms=(time.monotonic_ns()-start)//1_000_000
    plan=gu.parse_plan(out);g=gu.emit(terms,plan);res=gu.resources(g)
    if plan["trials"]!=trials or res["ccx"]!=42 or res["width"]!=36 or res["scratch"]!=0:
        raise AssertionError("native compiler resource mismatch")
    if gu.symbolic(g)!=expected:
        raise AssertionError("native compiled circuit differs from exact tensor")
    if any(gu.literal(g,ins)!=want for ins,want in holdout):
        raise AssertionError("native holdout mismatch")
    if not any(x.startswith("final ") and f"trials {trials} " in x for x in proc.stdout.splitlines()):
        raise AssertionError("native search did not report complete budget")
    return {"gates_sha256":gu.digest(g),"resources":res,"native_trials":trials,
            "native_ms":native_ms,"gate_count":len(g)}


def _verify_orbit(row,work,optimizer):
    old=row["payload"];terms=tuple(tuple(t)for t in old["terms"]);cols=old["field"]["left_to_poly"]
    source=old["source_tensor"];label=row["label"]
    logs=terms_to_log(terms,cols)
    assert terms_from_log(logs,cols)==tuple(sorted(terms))
    H,stabilizer_checks=exact_stabilizer(logs)
    space=OrbitSpace(H)
    expect=1 if label==0 else 3
    assert len(H)==expect
    assert sum(1 for _ in H)*space.size==ORDER
    assert tensor_from_terms(terms)==source
    # Independent constant-term oracle: direct mask transport for every
    # stabilizer element, and fresh sampled group transformations.
    for h in H:assert _direct_transform(terms,cols,h)==tuple(sorted(terms))

    rng=random.Random(3104512026+label)
    rank_samples={0,space.size-1,space.step-1,F-1,F}
    while len(rank_samples)<50_000:rank_samples.add(rng.randrange(space.size))
    for x in rank_samples:
        g=space.unrank(x);assert space.rank(g)==x
        for q in space.aliases(x):assert space.rank(q)==x and space.representative(q)==g
    # Entire left-exponent axis, sampled other axes: exact independent check
    # of left-coset reconstruction.
    axis_count=0
    for k in range(N):
        for a in range(F):
            b=(73*a+19*k)%F;g=(a,b,k);c=space.representative(g)
            assert g in space.aliases(space.rank(g)) and c==space.unrank(space.rank(g))
            axis_count+=1
    # Analytic partition proof is separate from those actual case checks.
    prior=0;counts=0
    # For the native orbit space, one million actual interval boundaries.
    for i in range(SHARDS):
        iv=p.partition_interval(space.size,SHARDS,i)
        assert iv.start==prior and p.partition_owner(space.size,SHARDS,iv.start)==i
        assert p.partition_owner(space.size,SHARDS,iv.stop-1)==i
        prior=iv.stop;counts+=iv.size
    assert prior==space.size and counts==space.size

    # Fresh direct field transporter (864 actual transformations per orbit).
    arbitrary={(rng.randrange(F),rng.randrange(F),rng.randrange(N))for _ in range(864)}
    assert len(arbitrary)==864
    unique_tensors=set()
    for g in sorted(arbitrary):
        got=terms_from_log(transform_log(logs,g),cols)
        assert got==_direct_transform(terms,cols,g)
        assert tensor_from_terms(got)==source
        assert terms_from_log(transform_log(logs,space.representative(g)),cols)==got
        unique_tensors.add(got)
    # Safe compiler cache on actual raw alias candidates. Select distinct
    # random quotient ranks before compiling. Both arms use same native
    # program, seed/trials and lex sorted term multiset. The cache arm must
    # genuinely skip duplicate native invocations, not just count them.
    chosen=tuple(sorted(rng.sample(sorted(rank_samples),24)))
    panel_rng=random.Random(3104522026+label)
    holdout=[]
    for i in range(N):
        for j in range(N):
            t=panel_rng.randrange(F+1);x=1<<i;y=1<<j
            holdout.append((x|(y<<12)|(t<<24),x|(y<<12)|((t^source[i][j])<<24)))
    for _ in range(32):
        x,y,t=[panel_rng.randrange(F+1)for _ in range(3)]
        holdout.append((x|(y<<12)|(t<<24),x|(y<<12)|((t^p.gf_mul(gu.lin(cols,x),y))<<24)))
    assert len({x for x,y in holdout})==len(holdout)
    target=gu.expected_anf(source)
    raw_groups=[g for rank in chosen for g in space.aliases(rank)]
    pruning=prune_candidates(terms,cols,raw_groups)
    assert pruning["representative_ranks"]==list(chosen) and pruning["raw_count"]==len(raw_groups)
    assert pruning["unique_count"]==len(chosen)
    raw_rows=[];dedup_rows=[];cache={}
    seed=3104532026+label;trials=96
    for rank in chosen:
        reps=space.aliases(rank);want=None
        for j,g in enumerate(reps):
            raw=terms_from_log(transform_log(logs,g),cols)
            direct=_direct_transform(terms,cols,g)
            assert raw==direct
            if want is None:want=raw
            else:assert raw==want
            a=_compile_actual(optimizer,work,raw,f"raw-{label}-{rank}-{j}",seed,trials,target,holdout)
            raw_rows.append({"rank":rank,"alias":list(g),**a})
        # Distinct quotient call, executed only once and recorded in cache.
        key=_canonical_key(label,space,rank,seed,trials)
        g=space.unrank(rank);new=terms_from_log(transform_log(logs,g),cols)
        assert new==want and key not in cache
        b=_compile_actual(optimizer,work,new,f"quotient-{label}-{rank}",seed,trials,target,holdout)
        cache[key]=b
        for j,alias in enumerate(reps):
            lookup=_canonical_key(label,space,space.rank(alias),seed,trials)
            assert cache[lookup]["gates_sha256"]==raw_rows[-len(reps)+j]["gates_sha256"]
            assert cache[lookup]["resources"]==raw_rows[-len(reps)+j]["resources"]
        dedup_rows.append({"rank":rank,"alias":list(g),"cache_hits":len(reps)-1,**b})
    assert len(cache)==len(chosen)
    raw_calls=len(raw_rows);new_calls=len(dedup_rows)
    # Adversarial case: wrong output dual (omitting inverse Frobenius and
    # scale), wrong stabilizer assertion, swapped left physical chart, invalid
    # rank and nonmembers must all be rejected or fail exact tensor equality.
    bad_dual=0;nonmember_rejected=0;wrong_chart=0
    for g in sorted(arbitrary)[:32]:
        a,b,k=g;qi=pow(1<<k,-1,F)
        wrong=tuple(sorted((qi*(l+a)%F,qi*(r+b)%F,o)for l,r,o in logs))
        correct=transform_log(logs,g)
        if wrong!=correct and tensor_from_terms(terms_from_log(wrong,cols))!=source:bad_dual+=1
        if g not in H:
            assert transform_log(logs,g)!=logs
            nonmember_rejected+=1
        # Using identity local basis instead of actual left chart must not be
        # accidentally admitted as representing the actual tensor.
        wrong_terms=terms_from_log(correct,[1<<i for i in range(N)])
        if tuple(sorted(wrong_terms))!=terms_from_log(correct,cols) and tensor_from_terms(wrong_terms)!=source:
            wrong_chart+=1
    assert bad_dual==32 and nonmember_rejected==32 and wrong_chart==32
    p._expect_error(space.unrank,space.size);p._expect_error(space.unrank,True)
    p._expect_error(space.rank,(0,0,N));p._expect_error(OrbitSpace,((0,0,0),(1,0,0)))
    # Exact independent anchor control: mutate one term's output; the
    # unmodified group certificate must fail on the nontrivial orbit.
    tampered=list(logs);t=tampered[0];tampered[0]=(t[0],t[1],(t[2]+1)%F)
    H_bad,_=exact_stabilizer(tampered)
    if expect>1:assert H_bad!=H
    return {"label":label,"passed":True,"rank_one_terms":len(terms),"left_basis":list(cols),
            "raw_group_cardinality_analytic":ORDER,"distinct_term_multisets_analytic":space.size,
            "stabilizer_log_scale_exponents":[list(g)for g in H],"stabilizer_order":len(H),"stabilizer_search":stabilizer_checks,
            "actual_rank_roundtrips":len(rank_samples),"actual_left_axis_group_roundtrips":axis_count,
            "actual_full_term_transforms":len(arbitrary),"actual_distinct_sampled_term_multisets":len(unique_tensors),
            "actual_independent_mask_transforms":len(arbitrary)+len(H)+raw_calls,"actual_stabilizer_member_replays":len(H),
            "partition":{"shards":SHARDS,"checked_boundaries":SHARDS,"covered_analytic":counts,"gap":0,"overlap":0},
            "pruning_plan":pruning,
            "native":{"raw_compiler_calls":raw_calls,"quotient_compiler_calls":new_calls,
                      "actual_calls_avoided_at_equal_coverage":raw_calls-new_calls,
                      "raw_native_trials":raw_calls*trials,"quotient_native_trials":new_calls*trials,
                      "actual_trials_avoided":(raw_calls-new_calls)*trials,
                      "trials_per_call":trials,"exact_gate_digest_matches":raw_calls,
                      "all_circuits_exact_dirty_anf":True,"holdout_inputs_per_compiled_circuit":len(holdout),
                      "actual_literal_native_gate_replays":(raw_calls+new_calls)*len(holdout),
                      "raw_total_native_ms":sum(r["native_ms"]for r in raw_rows),
                      "quotient_total_native_ms":sum(r["native_ms"]for r in dedup_rows),
                      "raw":raw_rows,"quotient":dedup_rows},
            "negative_controls":{"wrong_output_transport_refused":bad_dual,
                                 "nonstabilizer_refused":nonmember_rejected,
                                 "wrong_left_basis_refused":wrong_chart,"invalid_group_or_rank_refused":4,
                                 "tampered_stabilizer_order":len(H_bad),
                                 "nontrivial_stabilizer_tamper_detected":H_bad!=H if expect>1 else None}}


def run_study(repos:dict|None=None):
    """Replay actual pinned R3 term fixtures and native search."""
    rows=gr3.fixture()["rows"]
    powers,log,trace,masks,bymask=field_tables()
    # Independently validate the trace-mask basis pairing and field table
    # against R2 arithmetic, then check group action law on actual terms.
    trace_checks=0
    for x in range(F+1):
        for j in range(N):
            assert (masks[x]>>j&1)==trace[p.gf_mul(x,1<<j)]
            trace_checks+=1
    rng=random.Random(3104502026);group_checks=0
    sample=terms_to_log(rows[0]["payload"]["terms"],rows[0]["payload"]["field"]["left_to_poly"])
    for _ in range(2048):
        g=(rng.randrange(F),rng.randrange(F),rng.randrange(N))
        h=(rng.randrange(F),rng.randrange(F),rng.randrange(N))
        assert group_mul(g,group_inv(g))==group_mul(group_inv(g),g)==IDENTITY
        assert transform_log(transform_log(sample,g),h)==transform_log(sample,group_mul(g,h))
        group_checks+=1
    with tempfile.TemporaryDirectory(prefix="nexus-r4-partition-")as td:
        w=Path(td);optimizer=w/"optimizer"
        subprocess.run(["g++","-O3","-std=c++17",str(ROOT/"geometry_r3.cpp"),"-o",str(optimizer)],
                       check=True,capture_output=True,timeout=90)
        result=[_verify_orbit(row,w,optimizer)for row in rows]
    # Distinct stabilizer orders are orbit invariants; after transporting both
    # decompositions to polynomial coordinates, they cannot lie in the same orbit.
    assert result[0]["stabilizer_order"]!=result[1]["stabilizer_order"]
    sums={k:sum(r["native"][k]for r in result)for k in
          ("raw_compiler_calls","quotient_compiler_calls","actual_calls_avoided_at_equal_coverage",
           "raw_native_trials","quotient_native_trials","actual_trials_avoided",
           "exact_gate_digest_matches","actual_literal_native_gate_replays")}
    sources=[{"path":"axiom_loop/nexus/"+x,"sha256":hashlib.sha256((ROOT/x).read_bytes()).hexdigest()}
             for x in ("partition_r4.py","partition.py","partition_upgrade.py","geometry_upgrade.py",
                       "geometry_r3.py","geometry_r3.cpp","geometry-r2-baseline.json")]
    return {"passed":True,"scope":"Actual pinned 42-term decomposition stabilizer quotient and equal-coverage native compiler duplicate pruning",
            "field":{"nonzero_primitive_powers":len(powers),"trace_pairing_bijection":len(bymask),
                     "independent_basis_trace_checks":trace_checks,"group_action_inverse_checks":group_checks},
            "proof":"The group acts by precomposing its two input charts and inverse output chart. Anchor trace-mask equations uniquely determine scales for each Frobenius and target term, so 12*42 targets cover every possible stabilizer element. Equality of sorted term multisets iff group elements are in the same left coset H*g. For the measured diagonal H, a canonical (left exponent mod 4095/|H|, right exponent shifted identically, k) gives exact mixed-radix random access. Different stabilizer sizes prove disjoint polynomial-coordinate orbits.",
            "raw_transforms_across_two_orbits_analytic":2*ORDER,
            "distinct_term_multisets_across_two_orbits_analytic":sum(r["distinct_term_multisets_analytic"]for r in result),
            "duplicate_transforms_across_two_orbits_analytic":2*ORDER-sum(r["distinct_term_multisets_analytic"]for r in result),
            "polynomial_coordinate_orbits_disjoint":True,"rows":result,"native_totals":sums,
            "limits":["Analytic orbit sizes are not execution counts or numbers of agents.",
                      "This dedups identical sorted rank-one term multisets at the same physical chart and search parameters; equal mathematical functions with different decompositions are NOT merged.",
                      "Native optimizer trials are bounded; same gate output verified at the fixed tested seed/budget. No ranking or global optimum guarantee.",
                      "Fewer compiler calls/trials, not a claim of lower native gate count, physical runtime or full decoder score.",
                      "Other stabilizer subgroup structures fail closed until a new quotient rank proof is supplied."],
            "sources":sources}


if __name__=="__main__":
    print(json.dumps(run_study(),sort_keys=True,indent=2))
