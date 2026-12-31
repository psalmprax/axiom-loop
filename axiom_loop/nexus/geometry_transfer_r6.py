"""Dependent R6 exact two-direction geometry-line completeness audit.

Consumes the immutable 602 partition and 603 rank-feasibility receipts and
the actual 603 two-lines artifact. Independently regenerates the seed and
full rank-one catalogue, then verifies each listed plane, all five actual
projective buckets and every external point row. Does not repeat the large
sampled partition study or rank feasibility search.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from . import partition_r6 as p6

ROOT=Path(__file__).resolve().parent


def _read_parent(path):
    raw=Path(path).read_bytes();obj=json.loads(raw)
    if type(obj)is not dict or not obj.get("result",{}).get("passed"):
        raise ValueError("unadmitted parent result")
    eid=obj.get("evidence_id")
    if type(eid)is not str or len(eid)!=64 or any(c not in "0123456789abcdef"for c in eid):
        raise ValueError("invalid parent evidence identity")
    return obj,hashlib.sha256(raw).hexdigest()


def run_study(repos):
    root=Path(repos["r6_results_dir"]).resolve()
    p602,h602=_read_parent(root/"study-602.json")
    p603,h603=_read_parent(root/"study-603.json")
    if p602.get("unit_id")!=602 or p603.get("unit_id")!=603:
        raise ValueError("unexpected parent identity")
    part=p602["result"];geo=p603["result"]
    artifact=root/"study-artifacts"/"geometry_r6"/"two-lines.txt"
    geo_out=p603.get("artifact_outputs",{})
    digest=hashlib.sha256(artifact.read_bytes()).hexdigest()
    if geo_out.get("two-lines.txt")!=digest:
        raise ValueError("geometry line artifact not bound by parent receipt")
    terms,raw,sources,recovered=p6.seed_terms(repos)
    with tempfile.TemporaryDirectory(prefix="nexus-r6-line-transfer-")as td:
        w=Path(td);exe=w/"catalog";data=w/"catalog.bin";seed=w/"seed.txt";seed.write_bytes(raw)
        subprocess.run(["g++","-O3","-std=c++17",str(ROOT/"partition_r6_catalog.cpp"),"-o",str(exe)],
                       check=True,capture_output=True,timeout=90)
        subprocess.run([str(exe),str(seed),str(data)],check=True,capture_output=True,timeout=90)
        cat=p6.Catalog(data)
        actual_sha=hashlib.sha256(cat.data).hexdigest()
        if actual_sha!=part["catalog_sha256"]:
            raise ValueError("regenerated full catalog differs from 602")
        bound=p6.KernelBound(terms,cat)
        audit=p6.crosscheck_geometry_lines(cat,bound,artifact)
        expected=part["selected_geometry_workflow"]
        # The independent 602 owner digest commits the complete sorted selected
        # plane sequence. Recompute it from actual 603 headers, not only count.
        owner_hash=hashlib.sha256();first=True
        with artifact.open()as f:
            mode,n=f.readline().split();assert mode=="inside"
            for _ in range(int(n)):next(f)
            for line in f:
                mode,support,n,kr,ahi,alo,bhi,blo,t0,t1=line.split()
                assert mode=="line"
                a=cat.compress((int(ahi)<<64)|int(alo));b=cat.compress((int(bhi)<<64)|int(blo))
                if not first:owner_hash.update(b"\n")
                first=False
                owner_hash.update(f"{a} {b} {p6.plane_rank(a,b)}".encode())
                for _ in range(int(n)):next(f)
        owner_digest=owner_hash.hexdigest()
        if owner_digest!=expected["owned_plane_digest"]:
            raise ValueError("actual 603 owner sequence differs from independent 602")
        if (audit["actual_verified_selected_lines"]!=expected["actual_unique_owned_planes"] or
            audit["actual_verified_external_records"]!=expected["actual_all_external_point_visits"] or
            audit["sound_relaxation_pruned_lines"]!=expected["sound_bound_pruned_planes"]):
            raise ValueError("actual 603 selected lines differ from independent 602 partition")
    local=["geometry_transfer_r6.py","partition_r6.py","partition_r6_catalog.cpp","outer-r5-seed.json"]
    sources += [{"path":"axiom_loop/nexus/"+x,"sha256":hashlib.sha256((ROOT/x).read_bytes()).hexdigest()}for x in local]
    return {"passed":True,"scope":"Dependent R6 actual geometry line ownership, complete external points and kernel support crosscheck",
            "parent_evidence_ids":sorted([p602["evidence_id"],p603["evidence_id"]]),
            "parent_receipt_sha256":{"602":h602,"603":h603},"geometry_line_artifact_sha256":digest,
            "regenerated_catalog_sha256":actual_sha,"regenerated_pinned_outer_seed":recovered,
            "expected_owned_lines_from_602":expected["actual_unique_owned_planes"],"actual_owner_sequence_sha256":owner_digest,
            "expected_external_records_from_602":expected["actual_all_external_point_visits"],
            "actual":audit,"sources":sources,
            "limits":["Completeness only for declared selected threshold>=5 pair domain.",
                      "No rank14 global theorem, no duplicate rank feasibility execution. Parent 603 owns rank feasibility.",
                      "Remaining lower-multiplicity supported plane pairs are not exhausted."]}
