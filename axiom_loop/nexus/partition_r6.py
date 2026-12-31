"""R6 exact canonical two-exterior-direction partition for actual GF4 rank14.

The quotient is the 22-dimensional residual space of the 14-dimensional
rank-one pair span W in 36-dimensional GF(4) matrix space. Analytical
Grassmannian and supported-pair cardinalities are not executed line counts.
Canonical owner is computed from all five projective points of a plane,
filtered against the complete actual residual catalogue (or a declared
selected subset). Relaxed kernel/block lower bounds are sound per-plane
pruning only, not a global rank14 theorem.
"""
from __future__ import annotations
from array import array
from bisect import bisect_left
from collections import Counter
from functools import lru_cache
import hashlib
import itertools
import json
from pathlib import Path
import random
import struct
import subprocess
import tempfile

from . import partition as p
from . import geometry_r5 as g5
from . import geometry_r4 as g4
from . import geometry_upgrade as gu

N=22
Q=4
RECORD=struct.Struct("<QIHHB")
ROOT=Path(__file__).resolve().parent
MASK=int("55"*9,16)
SEED_FILE=ROOT/"outer-r5-seed.json"


def sc(x,k):
    if k==0:return 0
    if k==1:return x
    lo=x&MASK;hi=(x>>1)&MASK;v=hi|((lo^hi)<<1)
    return v if k==2 else v^x


def coeff(x,i):return (x>>(2*i))&3


def inv(k):
    if k==0:raise ValueError("zero inverse")
    return 1 if k==1 else k^1


def first(x):
    if x==0:raise ValueError("zero projective vector")
    return ((x&-x).bit_length()-1)//2


def norm(x):return sc(x,inv(coeff(x,first(x))))


class Basis:
    """Canonical reduced row basis over GF4 with lowest pivot first."""
    def __init__(self,rows=()):
        self.b={}
        for x in rows:self.add(x)
    def reduce(self,x):
        for i,v in sorted(self.b.items()):
            k=coeff(x,i)
            if k:x^=sc(v,k)
        return x
    def add(self,x):
        x=self.reduce(x)
        if not x:return False
        i=first(x);x=sc(x,inv(coeff(x,i)))
        for j,y in self.b.copy().items():
            k=coeff(y,i)
            if k:self.b[j]=y^sc(x,k)
        self.b[i]=x
        return True
    @property
    def rows(self):return tuple(v for i,v in sorted(self.b.items()))
    @property
    def rank(self):return len(self.b)


@lru_cache(maxsize=32)
def pivot_blocks(n=N):
    p._int(n,"dimension",2,37)
    offset=0;rows=[]
    for i in range(n):
        for j in range(i+1,n):
            free0=tuple(k for k in range(i+1,n)if k!=j)
            free1=tuple(range(j+1,n))
            size=4**(len(free0)+len(free1));rows.append((offset,size,i,j,free0,free1));offset+=size
    closed=((4**n-1)*(4**n-4))//((16-1)*(16-4))
    assert offset==closed
    return tuple(rows),closed


def plane_rank(a,b,n=N):
    p._int(a,"first vector",1,4**n);p._int(b,"second vector",1,4**n)
    B=Basis((a,b))
    if B.rank!=2:raise ValueError("dependent plane basis")
    u,v=B.rows;i,j=first(u),first(v)
    for start,size,ii,jj,free0,free1 in pivot_blocks(n)[0]:
        if (i,j)==(ii,jj):
            tag=0;k=0
            for row,free in ((u,free0),(v,free1)):
                for col in free:tag|=coeff(row,col)<<(2*k);k+=1
            assert tag<size
            return start+tag
    raise AssertionError("pivot block missing")


def plane_unrank(rank,n=N):
    blocks,total=pivot_blocks(n);p._int(rank,"plane rank",0,total)
    for start,size,i,j,f0,f1 in blocks:
        if start<=rank<start+size:
            tag=rank-start;u=1<<(2*i);v=1<<(2*j)
            for k in f0:u|=(tag&3)<<(2*k);tag>>=2
            for k in f1:v|=(tag&3)<<(2*k);tag>>=2
            assert tag==0
            return u,v
    raise AssertionError("plane rank missing")


def projective_line(a,b):
    if norm(a)==norm(b):raise ValueError("dependent projective directions")
    result={norm(a):(inv(coeff(a,first(a))),0),norm(b):(0,inv(coeff(b,first(b))))}
    for l in (1,2,3):
        x=a^sc(b,l);k=inv(coeff(x,first(x)));result[sc(x,k)]=(k,sc(l,k))
    assert len(result)==5
    return result


def pair_rank(i,j,n):
    p._int(i,"first direction index",0,n);p._int(j,"second direction index",i+1,n)
    return i*(2*n-i-1)//2+j-i-1


def pair_unrank(rank,n):
    p._int(n,"direction count",2);p._int(rank,"pair rank",0,n*(n-1)//2)
    lo=0;hi=n-1
    while lo+1<hi:
        i=(lo+hi)//2
        if i*(2*n-i-1)//2<=rank:lo=i
        else:hi=i
    return lo,lo+1+rank-lo*(2*n-lo-1)//2


def seed_terms(repos=None):
    f=json.loads(SEED_FILE.read_text());terms=f["terms"]
    raw=("\n".join(" ".join(map(str,x))for x in terms)+"\n").encode()
    assert hashlib.sha256(raw).hexdigest()==f["r5_seed_text_sha256"] and len(terms)==14
    sources=[];recovered=False
    if repos and all(k in repos for k in gu.PINS):
        sources=gu.init(repos)
        from scientia_x import omega_ir_field_search as search
        regenerated,verify,_=g4.gf4_seed(search);regenerated=list(map(g5.norm,regenerated));verify(regenerated)
        assert regenerated==terms
        recovered=True
    return terms,raw,sources,recovered


class Catalog:
    """Complete compact residual records, sorted by normalized residual and factors."""
    def __init__(self,path):
        self.data=Path(path).read_bytes()
        self.pivots,self.count=struct.unpack_from("<QQ",self.data)
        if len(self.data)!=16+self.count*RECORD.size or self.pivots.bit_count()!=14:
            raise ValueError("invalid catalog size/pivot mask")
        self.free=tuple(i for i in range(36)if not self.pivots>>i&1)
        self.dirs=array("Q");self.starts=array("I");self.sizes=array("B")
        old=None;start=0
        # Complete native record stream is traversed, including singleton classes.
        for i,row in enumerate(RECORD.iter_unpack(memoryview(self.data)[16:])):
            q,t,a,b,s=row
            if (not old is None) and q<old:raise ValueError("catalog not sorted")
            if q!=old:
                if old:
                    self.dirs.append(old);self.starts.append(start);self.sizes.append(i-start)
                elif old==0:self.inside_count=i
                start=i;old=q
        if old:
            self.dirs.append(old);self.starts.append(start);self.sizes.append(self.count-start)
        self.selected=tuple(q for q,n in zip(self.dirs,self.sizes)if n>=5)
        self.shared=tuple(q for q,n in zip(self.dirs,self.sizes)if n>=2)
        assert self.count==1863225 and len(self.dirs)==1820943 and self.inside_count==20
        assert len(self.selected)==358 and len(self.shared)==14078
    def read(self,i):
        return RECORD.unpack_from(self.data,16+i*RECORD.size)
    def bucket_index(self,q):
        i=bisect_left(self.dirs,q)
        return i if i<len(self.dirs) and self.dirs[i]==q else None
    def bucket(self,q):
        i=self.bucket_index(q)
        if i is None:return []
        return [self.read(z)[1:]for z in range(self.starts[i],self.starts[i]+self.sizes[i])]
    def compress(self,x):
        for i in range(36):
            if self.pivots>>i&1 and coeff(x,i):raise ValueError("nonzero pivot coordinate")
        return sum(coeff(x,i)<<(2*j)for j,i in enumerate(self.free))
    def expand(self,q):
        p._int(q,"compressed residual",0,4**N)
        return sum(coeff(q,j)<<(2*i)for j,i in enumerate(self.free))
    def owner(self,a,b,selected_only=False):
        if self.bucket_index(a)is None or self.bucket_index(b)is None:raise ValueError("unsupported residual direction")
        points=projective_line(a,b)
        active=[]
        for q in points:
            i=self.bucket_index(q)
            if i is not None and (not selected_only or self.sizes[i]>=5):active.append(q)
        if len(active)<2:raise ValueError("plane not supported in selected domain")
        return tuple(sorted(active)[:2]),tuple(sorted(active))


class KernelBound:
    """Relaxation: all external rank-one lifts available, use their exact kernel.

    Selected E' spanning two residual directions contributes K' within W,
    necessarily K'⊆K. Project onto eight disjoint internal blocks: any
    admissible internal choices must cover target slices modulo projected K.
    The minimum #inside points per block sums to a lower bound. At least
    two exterior points are required, so L+2>=14 rules out rank<=13 in this
    particular plane. This does not claim existence when the bound permits.
    """
    def __init__(self,terms,catalog):
        self.terms=terms;self.catalog=catalog
        self.targets=[sum(coeff(sc(z,w),j)<<(2*i)for i,(_,_,z,w)in enumerate(terms))for j in range(6)]
        self.blocks=[3<<(2*i)for i in range(5)]+[63<<(2*(5+3*i))for i in range(3)]
        self.options=[];self.cache={}
        inside=[catalog.read(i)[1]for i in range(catalog.inside_count)]
        for mask in self.blocks:
            ids=[v for v in inside if v&mask]
            assert all(not(v&~mask)for v in ids)
            groups={}
            for n in range(1<<len(ids)):
                B=Basis(v for i,v in enumerate(ids)if n>>i&1)
                groups[B.rows]=min(groups.get(B.rows,99),n.bit_count())
            self.options.append(tuple(sorted(groups.items(),key=lambda x:x[1])))
        assert [len(x)for x in self.options]==[2]*5+[17]*3
        assert [self.minimum(i,())for i in range(8)]==[1]*5+[3]*3
    def minimum(self,i,K):
        mask=self.blocks[i];key=(i,Basis(x&mask for x in K).rows)
        if key in self.cache:return self.cache[key]
        target=[t&mask for t in self.targets]
        for rows,cost in self.options[i]:
            B=Basis((*key[1],*rows))
            if all(B.reduce(t)==0 for t in target):
                self.cache[key]=cost;return cost
        raise AssertionError("full block must cover")
    def kernel(self,a,b):
        points=projective_line(a,b)
        t0=self.catalog.bucket(a)[0][0];t1=self.catalog.bucket(b)[0][0]
        rows=[];count=0;dirs=0
        for q,(alpha,beta)in points.items():
            bucket=self.catalog.bucket(q)
            if not bucket:continue
            dirs+=1
            for tag,*_ in bucket:
                rows.append(tag^sc(t0,alpha)^sc(t1,beta));count+=1
        K=Basis(rows)
        return K.rows,dirs,count
    def assess(self,a,b):
        K,dirs,count=self.kernel(a,b)
        minimum=sum(self.minimum(i,K)for i in range(8))if K else 14
        return {"kernel_rank":len(K),"directions":dirs,"external_points":count,
                "inside_relaxed_lower_bound":minimum,"rank_lower_bound":minimum+2,"pruned":minimum+2>=14}


def verify_catalog(cat,terms):
    B=g5.gf4_basis([g5.matrix(a,b)for a,b,c,w in terms]);assert len(B)==14
    rng=random.Random(3106612026)
    inds=list(range(cat.inside_count))+rng.sample(range(cat.inside_count,cat.count),4096)
    for i in inds:
        q,tag,a,b,s=cat.read(i)
        r,t=g5.gf4_reduce(B,g5.sc(g5.matrix(a,b),s))
        assert cat.compress(r)==q and t==tag
    hist=Counter(cat.sizes)
    assert hist=={1:1806865,2:290,3:450,4:12980,5:30,7:320,8:5,20:3}
    return {"actual_rank_one_points":cat.count,"inside_points":cat.inside_count,
            "residual_directions":len(cat.dirs),"shared_directions":len(cat.shared),
            "selected_ge5_directions":len(cat.selected),"independent_python_record_checks":len(inds),
            "bucket_histogram":{str(k):v for k,v in sorted(hist.items())}}


def verify_grassmannian():
    # Complete independent orbit multiplicity (GL2(4) size 180) on all
    # nonzero ordered independent vectors in dimensions2,3,4.
    small=[]
    for n in (2,3,4):
        seen=Counter()
        for a in range(1,4**n):
            for b in range(1,4**n):
                if norm(a)==norm(b):continue
                seen[plane_rank(a,b,n)]+=1
        total=pivot_blocks(n)[1]
        assert len(seen)==total and set(seen.values())=={180} and set(seen)==set(range(total))
        for rank in seen:assert plane_rank(*plane_unrank(rank,n),n)==rank
        small.append({"dimension":n,"actual_ordered_independent_pairs":sum(seen.values()),"planes":total,"exact_aliases_each":180})
    total=pivot_blocks(N)[1];rng=random.Random(3106622026);samples={0,total-1}
    while len(samples)<50000:samples.add(rng.randrange(total))
    for rank in samples:
        a,b=plane_unrank(rank);assert plane_rank(a,b)==rank
    prior=0;count=0;shards=1_000_000
    for i in range(shards):
        it=p.partition_interval(total,shards,i)
        assert it.start==prior and p.partition_owner(total,shards,it.start)==i and p.partition_owner(total,shards,it.stop-1)==i
        prior=it.stop;count+=it.size
    assert prior==total and count==total
    return {"quotient_dimension":N,"grassmannian_planes_analytic":total,
            "ordered_nonzero_independent_vectors_analytic":(4**N-1)*(4**N-4),"exact_gl2_aliases":180,
            "small_exhaustive":small,"actual_full_plane_rank_roundtrips":len(samples),
            "actual_grassmannian_partition_boundaries":shards,"partition_gap":0,"partition_overlap":0,
            "proof":"Unique reduced row echelon form with two increasing pivots. For pivots i<j, first row has n-i-2 free coordinates and second n-j-1, all independent GF4 values. Lex pivot blocks and base-four digits give bijective random access; every plane has |GL2(4)|=180 ordered vector bases."}


def _audit_pairs(cat,bound):
    domain=cat.dirs;size=len(domain);pair_count=size*(size-1)//2
    rng=random.Random(3106632026)
    ranks={0,pair_count-1}
    while len(ranks)<100000:ranks.add(rng.randrange(pair_count))
    # Uniform pair panel, stratified shared+shared and rich lines. Count each
    # actual owner only once per panel before applying lower bound.
    panels=[("uniform",[tuple((domain[i],domain[j]))for i,j in map(lambda x:pair_unrank(x,size),sorted(ranks))])]
    panels.append(("shared_shared",[tuple(sorted(rng.sample(cat.shared,2)))for _ in range(12000)]))
    # Direct rank-one affine line: fixed left factor and two independent
    # right projective vectors, giving all five rank-one points.
    structured=[]
    # Draw actual records from catalog. Compute matching residuals from raw
    # matrices with fixed a using R5 independent reduction.
    B=g5.gf4_basis([g5.matrix(a,b)for a,b,c,w in bound.terms])
    while len(structured)<2000:
        _,_,a,b,_=cat.read(rng.randrange(cat.inside_count,cat.count))
        c=(1<<(2*rng.randrange(6)))
        if norm(b)==norm(c):continue
        r,_=g5.gf4_reduce(B,g5.matrix(a,b));s,_=g5.gf4_reduce(B,g5.matrix(a,c))
        if not r or not s:continue
        x,y=cat.compress(norm(r)),cat.compress(norm(s))
        if x!=y:structured.append(tuple(sorted((x,y))))
    panels.append(("fixed_factor_lines",structured))
    rows=[];alias_checks=0;scale_checks=0
    for name,pairs in panels:
        seen={};hist=Counter();pruned=0;kernel0=0;refused_old_selected_owner=0
        for idx,(a,b)in enumerate(pairs):
            owner,active=cat.owner(a,b)
            rank=plane_rank(a,b)
            assert plane_rank(*owner)==rank
            if owner in seen:assert seen[owner]==rank;continue
            seen[owner]=rank
            info=bound.assess(*owner);hist[(info["directions"],info["kernel_rank"],info["rank_lower_bound"])]+=1
            pruned+=int(info["pruned"]);kernel0+=int(info["kernel_rank"]==0)
            if name=="uniform" and idx<2048:
                # For every supported alias (up to 10 unordered pairs, 180
                # ordered scaled bases), verify unique plane and owner.
                for x,y in itertools.combinations(active,2):
                    assert cat.owner(x,y)[0]==owner and plane_rank(x,y)==rank;alias_checks+=1
                    for alpha in (1,2,3):
                        for beta in (1,2,3):
                            assert plane_rank(sc(x,alpha),sc(y,beta))==rank
                            assert plane_rank(sc(y,beta),sc(x,alpha))==rank;scale_checks+=2
        rows.append({"panel":name,"actual_input_pairs":len(pairs),"actual_distinct_planes":len(seen),
                     "actual_duplicate_plane_inputs":len(pairs)-len(seen),"kernel_zero_planes":kernel0,
                     "sound_bound_pruned_planes":pruned,"remaining_not_pruned":len(seen)-pruned,
                     "histogram":[{"directions":k[0],"kernel_rank":k[1],"lower_bound":k[2],"count":v}for k,v in sorted(hist.items())]})
    # Big integer pair ranking and mutually exclusive half-open intervals.
    for rank in ranks:
        i,j=pair_unrank(rank,size);assert pair_rank(i,j,size)==rank
    count=0;prior=0
    for shard in range(1_000_000):
        it=p.partition_interval(pair_count,1_000_000,shard)
        assert it.start==prior and p.partition_owner(pair_count,1_000_000,it.start)==shard
        assert p.partition_owner(pair_count,1_000_000,it.stop-1)==shard
        count+=it.size;prior=it.stop
    assert prior==pair_count and count==pair_count
    return {"analytic_supported_unordered_pair_labels":pair_count,"analytic_supported_ordered_scaled_pair_labels":18*pair_count,
            "actual_supported_pair_rank_roundtrips":len(ranks),"actual_pair_partition_boundaries":1_000_000,
            "pair_partition_overlap":0,"pair_partition_gap":0,"actual_supported_alias_owner_checks":alias_checks,
            "actual_scaled_ordered_plane_alias_checks":scale_checks,"panels":rows,
            "proof":"A two-plane over GF4 has exactly five projective directions. Intersect those with the full rank-one residual catalog; every supported pair mapping to that plane has the same intersection. The lexicographically smallest occupied pair is unique and partitions all supported pairs without omission. The same proof holds relative to any declared subset. Cardinality of labelled pairs is not cardinality of distinct supported planes."}


def verify_selected(cat,bound):
    seen={};duplicates=0;visits=0;pruned=0;hist=Counter();alias_pair_sum=0
    selected=cat.selected
    for a,b in itertools.combinations(selected,2):
        owner,active=cat.owner(a,b,selected_only=True)
        rank=plane_rank(a,b)
        if (a,b)!=owner:
            duplicates+=1;assert owner in seen and seen[owner]==rank;continue
        assert owner not in seen;seen[owner]=rank
        n=len(active);alias_pair_sum+=n*(n-1)//2
        info=bound.assess(a,b);visits+=info["external_points"];pruned+=int(info["pruned"])
        hist[(info["directions"],info["kernel_rank"],info["rank_lower_bound"])]+=1
    all_pairs=len(selected)*(len(selected)-1)//2
    assert alias_pair_sum==all_pairs and len(seen)+duplicates==all_pairs
    assert (all_pairs,len(seen),duplicates,visits)==(63903,62906,997,933781)
    digest=hashlib.sha256("\n".join(f"{a} {b} {rank}"for (a,b),rank in seen.items()).encode()).hexdigest()
    return {"selected_threshold":5,"selected_directions":len(selected),"actual_all_selected_pairs":all_pairs,
            "actual_unique_owned_planes":len(seen),"actual_duplicate_pairs_not_sent_to_solver":duplicates,
            "actual_all_external_point_visits":visits,"actual_selected_alias_pair_sum":alias_pair_sum,
            "sound_bound_pruned_planes":pruned,"remaining_for_rank_solver":len(seen)-pruned,
            "owned_plane_digest":digest,"histogram":[{"directions":k[0],"kernel_rank":k[1],"lower_bound":k[2],"count":v}for k,v in sorted(hist.items())]}


def crosscheck_geometry_lines(cat,bound,path):
    """Independently validate every selected native line and external record.

    Coordinate tags in the geometry file are relative to its two reference
    exterior lifts. Compare exactly against all actual native catalog
    buckets; then recompute owner, kernel rank and support. This does not run
    geometry's rank feasibility search.
    """
    seen=set();point_count=0;lines=0;inside=[];rankchecks=0;pruned=0
    with Path(path).open()as f:
        mode,n=f.readline().split();assert mode=="inside" and int(n)==cat.inside_count
        for i in range(int(n)):
            a,b,t,s=map(int,f.readline().split());inside.append((t,a,b,s))
        assert sorted(inside)==sorted(cat.read(i)[1:]for i in range(cat.inside_count))
        for line in f:
            if not line.strip():continue
            mode,support,n,kr,ahi,alo,bhi,blo,t0,t1=line.split()
            assert mode=="line"
            support,n,kr,t0,t1=map(int,(support,n,kr,t0,t1))
            a=cat.compress((int(ahi)<<64)|int(alo));b=cat.compress((int(bhi)<<64)|int(blo))
            owner,_=cat.owner(a,b,selected_only=True);assert owner==(a,b)
            rank=plane_rank(a,b);assert rank not in seen;seen.add(rank);lines+=1
            assert t0==cat.bucket(a)[0][0] and t1==cat.bucket(b)[0][0]
            actual=[tuple(map(int,f.readline().split()))for _ in range(n)]
            expected=[];affected=0
            for q,(alpha,beta)in projective_line(a,b).items():
                for tag,x,y,s in cat.bucket(q):
                    d=tag^sc(t0,alpha)^sc(t1,beta);affected|=d
                    expected.append((d,alpha,beta,x,y,s))
            assert sorted(actual)==sorted(expected);point_count+=n
            assert Basis(row[0]for row in actual).rank==kr
            assert sum((bool(affected&m))<<i for i,m in enumerate(bound.blocks))==support
            rankchecks+=1;pruned+=int(bound.assess(a,b)["pruned"])
    assert lines==62906 and point_count==933781 and len(seen)==lines
    return {"passed":True,"actual_verified_selected_lines":lines,"actual_verified_external_records":point_count,
            "actual_kernel_rank_and_support_checks":rankchecks,"sound_relaxation_pruned_lines":pruned,
            "scope":"Independent completeness on selected threshold5 plane ownership and all external points; no rank subset feasibility claim"}


def run_study(repos=None):
    terms,raw,sources,recovered=seed_terms(repos)
    with tempfile.TemporaryDirectory(prefix="nexus-r6-plane-")as td:
        w=Path(td);exe=w/"catalog";seed=w/"seed.txt";data=w/"catalog.bin";seed.write_bytes(raw)
        subprocess.run(["g++","-O3","-std=c++17",str(ROOT/"partition_r6_catalog.cpp"),"-o",str(exe)],check=True,capture_output=True,timeout=90)
        proc=subprocess.run([str(exe),str(seed),str(data)],check=True,capture_output=True,text=True,timeout=90)
        cat=Catalog(data);catalog=verify_catalog(cat,terms);bound=KernelBound(terms,cat)
        grass=verify_grassmannian();pairs=_audit_pairs(cat,bound);selected=verify_selected(cat,bound)
        # Compare actual geometry line artifact if supplied (separate dependent
        # handoff can run later without altering this main proof).
        cross=None
        if repos and repos.get("r6_geometry_lines"):
            cross=crosscheck_geometry_lines(cat,bound,repos["r6_geometry_lines"])
        catalog_sha=hashlib.sha256(cat.data).hexdigest()
    local=["partition_r6.py","partition_r6_catalog.cpp","outer-r5-seed.json","partition.py","geometry_r5.py","geometry_r4.py","geometry_upgrade.py"]
    sources += [{"path":"axiom_loop/nexus/"+x,"sha256":hashlib.sha256((ROOT/x).read_bytes()).hexdigest()}for x in local]
    # Explicit invalid-input controls.
    p._expect_error(plane_rank,1,1);p._expect_error(plane_unrank,grass["grassmannian_planes_analytic"])
    p._expect_error(pair_unrank,pairs["analytic_supported_unordered_pair_labels"],catalog["residual_directions"])
    p._expect_error(projective_line,1,2)
    return {"passed":True,"scope":"Exact R6 two-exterior-direction Grassmannian and supported residual-pair canonical partition; per-plane kernel lower-bound pruning",
            "actual_outer_terms":len(terms),"regenerated_pinned_outer_seed":recovered,"catalog":catalog,"catalog_sha256":catalog_sha,
            "native_catalog_log":proc.stdout.splitlines(),"grassmannian":grass,"supported_pairs":pairs,
            "selected_geometry_workflow":selected,"geometry_line_crosscheck":cross,"invalid_inputs_refused":4,
            "lower_bound_proof":"For a fixed plane choose two independent reference exterior lifts. Subtract their unique GF4 residual coefficients from every other external rank-one lift; the differences span exactly K=span(all external lifts)∩W. For any chosen exterior points E' spanning dimension2, their intersection with W lies in K. Project each target output slice onto each of eight disjoint internal blocks. Every admissible internal subset must cover these projected slices modulo projected K; exhaustive local internal subsets give a lower bound on internal term count L. Add at least 2 exterior terms. L+2>=14 rules out rank<=13 for that individual plane only. If K=0 the bound is 16. Remaining planes require actual two-direction rank feasibility; no global obstruction from sampling.",
            "limits":["Analytic plane/pair cardinalities are not executed cases or agents.",
                      "No complete enumeration of all supported two-planes or global rank14 claim.",
                      "Selected threshold5 subset is exhaustive only for pairs within that declared subset; omitted lower-multiplicity pairs remain possible.",
                      "Local kernel bound is a relaxation; nonpruned planes are not rank-reduction witnesses.",
                      "No native decoder or quantum gate improvement claimed by this partition study."],"sources":sources}


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument("--repo-root",type=Path);parser.add_argument("--geometry-lines",type=Path)
    args=parser.parse_args();repos={k:str((args.repo_root/k).resolve())for k in gu.PINS}if args.repo_root else {}
    if args.geometry_lines:repos["r6_geometry_lines"]=str(args.geometry_lines)
    print(json.dumps(run_study(repos),sort_keys=True,indent=2))
