import json
from pathlib import Path
import pytest
from tile_program import run

def src(path,c):
    path.write_text(json.dumps(c));return path
def c(n):
    return {"version":"qos.circuit.v1","qubits":n,"gates":[["CCX",0,1,2],["CCX",0,1,2]],"measure":[2,0]}
def test_layout_reuse_resume(tmp_path):
    a=src(tmp_path/"a.json",c(3));b=src(tmp_path/"b.json",c(4))
    db=tmp_path/"ref.sqlite"
    r=run([a,b,a],[0,1,2],3,db,tmp_path/"out",max_new_passes=1)
    assert r["layout"]["qubits"]==30 and r["independently_optimized_templates"]==2
    assert [t["offset"] for t in r["tiles"]]==[0,3,7,10,13,17,20,23,27]
    s=run([a,b,a],[0,1,2],3,db,tmp_path/"out",max_new_passes=10)
    assert s["program_sha256"]==r["program_sha256"] and s["metrics"]["after"]["gates"]==0 and s["metrics"]["before"]["gates"]==18
    t=run([a,b,a],[0,1,2],3,db,tmp_path/"out",max_new_passes=10)
    assert t["metrics"]==s["metrics"] and t["tiles"]==s["tiles"]
def test_refusals(tmp_path):
    a=src(tmp_path/"a.json",c(3));db=tmp_path/"ref.sqlite"
    for pat,n in [([],1),([1],1),([0],0),([0],100001)]:
        with pytest.raises(ValueError):run([a],pat,n,db,tmp_path/"out")

def test_resume_without_source_file(tmp_path):
    from resume_existing import resume
    a=src(tmp_path/"a.json",c(3));db=tmp_path/"ref.sqlite"
    r=run([a],[0],1,db,tmp_path/"out",max_new_passes=1)
    a.unlink()
    s=resume(db,max_new_passes=8)
    assert s["receipt"]["source_sha256"]==r["templates"][0]["source_sha256"]
    assert s["receipt"]["records"][:len(r["templates"][0]["checkpoint_receipt"]["records"])]==r["templates"][0]["checkpoint_receipt"]["records"]
    assert s["circuit"]["gates"]==[]
