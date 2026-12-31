"""Dependent R4 decomposition-geometry transfer audit.

Recompute stabilizers for changed factor lists, never inherit an incumbent
quotient. Complete transporter search distinguishes new chart orbits from
relabelled decompositions. Exact orbit membership does not automatically
merge physical compiler states.
"""
from __future__ import annotations
import hashlib
import itertools
import json
from pathlib import Path
import random
from . import partition_r4 as r
from . import geometry_r3 as g
from . import geometry_upgrade as gu

ROOT=Path(__file__).resolve().parent


def transporters(source,target):
    """Complete search for source·g=target, at most N*target-rank candidates."""
    s=r.validate_terms(source);t=r.validate_terms(target)
    if len(s)!=len(t):
        return (),{"rank_mismatch":True,"anchor_pairs_checked":0,"compatible":0}
    l,h,o=s[0];found=set();compatible=0
    for k in range(r.N):
        q=1<<k;qi=pow(q,-1,r.F)
        for L,H,O in t:
            a=(q*L-l)%r.F;b=(q*H-h)%r.F
            if qi*(o-a-b)%r.F!=O:continue
            compatible+=1
            if r.transform_log(s,(a,b,k))==t:found.add((a,b,k))
    return tuple(sorted(found)),{"rank_mismatch":False,"anchor_pairs_checked":r.N*len(t),"compatible":compatible}


def audit_candidates(candidates):
    """Input is named exact factor lists with fixture label and optional final status.

    All tensors are independently reconstructed against the frozen physical
    targets before any stabilizer or transporter certificate is admitted.
    """
    base=g.fixture()["rows"]
    if not isinstance(candidates,list) or not candidates:raise ValueError("nonempty candidate list")
    items=[];checked=[]
    for label,row in enumerate(base):
        old=row["payload"]
        items.append({"label":label,"name":f"baseline-{label}","terms":old["terms"],"selected":False})
    items+=candidates
    seen=set()
    for item in items:
        label=item["label"];name=item["name"]
        if type(label)is not int or label not in (0,1) or type(name)is not str or name in seen:
            raise ValueError("invalid or duplicate candidate identity")
        seen.add(name)
        terms=item["terms"];old=base[label]["payload"];cols=old["field"]["left_to_poly"]
        if r.tensor_from_terms(terms)!=old["source_tensor"]:
            raise ValueError("candidate factor list does not reconstruct pinned target tensor")
        logs=r.terms_to_log(terms,cols)
        H,counts=r.exact_stabilizer(logs)
        try:
            space=r.OrbitSpace(H)
        except ValueError:
            space=None
        raw=len(terms);rank_coverage=0;direct_checks=0;alias_checks=0
        seed=int.from_bytes(hashlib.sha256(name.encode()).digest()[:8],"big")
        rng=random.Random(seed)
        samples={(rng.randrange(r.F),rng.randrange(r.F),rng.randrange(r.N))for _ in range(128)}
        assert len(samples)==128
        # Independently test transformed physical masks and reconstructed tensor.
        for chart in sorted(samples):
            t=r.terms_from_log(r.transform_log(logs,chart),cols)
            if t!=r._direct_transform(terms,cols,chart) or r.tensor_from_terms(t)!=old["source_tensor"]:
                raise AssertionError("independent actual-factor transformation failed")
            direct_checks+=1
            if space is not None:
                rank=space.rank(chart);rep=space.unrank(rank)
                if chart not in space.aliases(rank) or r.transform_log(logs,rep)!=r.transform_log(logs,chart):
                    raise AssertionError("quotient representative differs from raw candidate")
                alias_checks+=1
        if space is not None:
            ranks={0,space.size-1}
            while len(ranks)<10000:ranks.add(rng.randrange(space.size))
            for rank in ranks:
                for q in space.aliases(rank):
                    assert space.rank(q)==rank and r.transform_log(logs,q)==r.transform_log(logs,space.unrank(rank))
                rank_coverage+=1
        # A nonmember assertion cannot be accepted as a stabilizer.
        incorrect=next(x for x in sorted(samples)if x not in H)
        assert r.transform_log(logs,incorrect)!=logs
        # For a candidate whose old chart stabilizer no longer holds, prove
        # the previous nonidentity element actually yields a different multiset.
        stale_stabilizer=[]
        if label==1:
            for h in ((1365,1365,0),(2730,2730,0)):
                stale_stabilizer.append({"element":list(h),"equal":r.transform_log(logs,h)==logs})
        # Scope: real factor count may be below or above incumbent; rank is
        # independent of chart action and never inferred from gate count.
        receipt={"name":name,"label":label,"selected":bool(item.get("selected",False)),
                 "terms": [list(x)for x in terms],"term_count":raw,"sha256":gu.digest([list(x)for x in terms]),
                 "exact_source_tensor":True,"stabilizer":[list(x)for x in H],"stabilizer_order":len(H),"stabilizer_checks":counts,
                 "analytic_orbit_size":r.ORDER//len(H),"supported_rank_space":space is not None,
                 "actual_rank_roundtrips":rank_coverage,"actual_direct_mask_transform_checks":direct_checks,
                 "actual_alias_tensor_checks":alias_checks,"stale_incumbent_members":stale_stabilizer,
                 "nonmember_rejected":True}
        checked.append((receipt,logs))
    # Compare every polynomial-coordinate pair across both physical labels.
    # A same-orbit witness merges only an exhaustive orbit *search plan*,
    # never physical cost states with differing chart or transformed terms.
    edges=[];classes=[]
    for (a,A),(b,B) in itertools.combinations(checked,2):
        T,counts=transporters(A,B)
        if T:
            assert len(T)==a["stabilizer_order"]==b["stabilizer_order"]
            for x in T:assert r.transform_log(A,x)==B
        edges.append({"first":a["name"],"second":b["name"],"same_orbit":bool(T),
                      "same_physical_label":a["label"]==b["label"],"transporters":[list(x)for x in T],**counts})
    for a,A in checked:
        for cls in classes:
            T,_=transporters(A,cls[0][1])
            if T:cls.append((a,A));break
        else:classes.append([(a,A)])
    group_receipts=[]
    for cls in classes:
        first=cls[0][0];size=first["analytic_orbit_size"]
        assert all(x[0]["analytic_orbit_size"]==size for x in cls)
        group_receipts.append({"members":[x[0]["name"]for x in cls],"analytic_orbit_size":size})
    # Reject corrupt actual coefficient with independent tensor check.
    first=candidates[0];bad=[list(x)for x in first["terms"]]
    bad[0][2]^=1
    assert r.tensor_from_terms(bad)!=base[first["label"]]["payload"]["source_tensor"]
    return {"passed":True,"scope":"Dependent actual factor-list stabilizer and exhaustive transporter audit",
            "rows":[x[0]for x in checked],"pair_audits":edges,"orbit_classes":group_receipts,
            "actual_candidate_count":len(candidates),"actual_pair_audits":len(edges),
            "actual_anchor_pairs_checked":sum(x["anchor_pairs_checked"]for x in edges),
            "distinct_orbit_classes":len(group_receipts),
            "distinct_analytic_orbit_union_size":sum(x["analytic_orbit_size"]for x in group_receipts),
            "changed_factor_tamper_refused":True,
            "limits":["Exact source tensor and decomposition orbit claims only; no physical cost equivalence from orbit membership.",
                      "Recompute stabilizer on every new factor list; old nontrivial stabilizer cannot be assumed.",
                      "Analytic orbit sizes are not executed transformations."],
            "sources":[{"path":"axiom_loop/nexus/"+x,"sha256":hashlib.sha256((ROOT/x).read_bytes()).hexdigest()}
                       for x in ("partition_r4_transfer.py","partition_r4.py","geometry-r2-baseline.json","geometry_r3.py","geometry_upgrade.py")]}


def run_study(repos):
    """Pass actual factor lists from admitted geometry receipt, not invented labels.

    Coordinator may provide r4_geometry_candidates as a list, or a JSON file
    under r4_geometry_candidates_path with that exact list.
    """
    if "r4_geometry_candidates" in repos:candidates=repos["r4_geometry_candidates"]
    else:candidates=json.loads(Path(repos["r4_geometry_candidates_path"]).read_text())
    return audit_candidates(candidates)


if __name__=="__main__":
    import sys
    print(json.dumps(run_study({"r4_geometry_candidates_path":sys.argv[1]}),sort_keys=True,indent=2))
