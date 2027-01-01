"""Actual native frontend + source-pinned APEDP host verification tests."""
import ctypes
import json
import os
from pathlib import Path
import random

import pytest

from axiom_loop.nexusq.language import Program
from axiom_loop.nexusq import discover as d

pytestmark=pytest.mark.skipif(not os.environ.get("NEXUS_DISCOVER_LIBRARY"),reason="native objective library and pinned APEDP not configured")
LIB=Path(os.environ.get("NEXUS_DISCOVER_LIBRARY","missing-native-library")).resolve()
POLICY=b"""discover fn optimize_circuit(circuit: Circuit) {
  objective { minimize toffoli_count; minimize peak_workspace; minimize execution_cost; }
  constraints { preserve mathematical_equivalence; preserve quantum_phase; preserve output_contract; }
  search budget = 32; verify using APEDP; return best_verified_candidate;
}"""
CIRCUIT=b"""quantum fn sample()->bits[4]{ q=qubits[4]();
CCX(q[0],q[1],q[2]); Z(q[3]); CCX(q[1],q[0],q[2]); H(q[0]); Z(q[3]); H(q[0]);
X(q[2]); X(q[2]); T(q[1]); T(q[1]); return measure(q);}"""

def budget(n):return POLICY.replace(b"= 32;",f"= {n};".encode())

def test_complete_objective():
    result=d.discover(POLICY,CIRCUIT,LIB)
    assert result["status"]=="PROMOTED"
    assert result["baseline_metrics"]=={"toffoli_count":2,"peak_workspace":4,"execution_cost":10,"ccz_count":0}
    assert result["selected_metrics"]=={"toffoli_count":0,"peak_workspace":4,"execution_cost":1,"ccz_count":0}
    assert result["evaluated"]==32
    assert result["selected"]["gates"]==[["S",1]]
    assert result["native_proposal_evaluated"]
    assert result["contract"]["apedp_sources"]["commit"] in d.APEDP_PINS.values()
    assert all(x["proof"]["status"]=="CERTIFIED" and x["proof"]["apedp"]["columns"]==16 for x in result["history"])
    assert result["history"][0]["origin"]=="baseline"

def test_objective_is_executable_not_decoration():
    workspace_only=POLICY.replace(b"minimize toffoli_count; ",b"").replace(b" minimize execution_cost;",b"")
    r=d.discover(workspace_only,CIRCUIT,LIB)
    assert r["status"]=="RETAINED_BASELINE"
    assert r["baseline_metrics"]==r["selected_metrics"]
    assert all(not x["promoted"] for x in r["history"][1:])
    assert any(x["metrics"]["execution_cost"]<r["baseline_metrics"]["execution_cost"] for x in r["history"][1:])
    one=d.discover(budget(1),CIRCUIT,LIB)
    assert one["evaluated"]==1 and one["status"]=="RETAINED_BASELINE" and one["native_proposal_sha256"] is None

def test_checkpoint_continuation_and_corruption(tmp_path):
    ck=tmp_path/"checkpoint.json"
    previous=d.discover(budget(2),CIRCUIT,LIB,checkpoint=ck)
    assert previous["evaluated"]==2 and ck.is_file()
    resumed=d.discover(POLICY,CIRCUIT,LIB,checkpoint=ck)
    independent=d.discover(POLICY,CIRCUIT,LIB)
    assert resumed["replayed_evaluations"]==2 and resumed["fresh_evaluations"]==30
    assert resumed["history"]==independent["history"] and resumed["selected"]==independent["selected"]
    again=d.discover(POLICY,CIRCUIT,LIB,checkpoint=ck)
    assert again["fresh_evaluations"]==0 and again["replayed_evaluations"]==32
    unmodified=ck.read_bytes()
    with pytest.raises(d.DiscoveryError):d.discover(budget(1),CIRCUIT,LIB,checkpoint=ck)
    with pytest.raises(d.DiscoveryError):d.discover(POLICY,CIRCUIT.replace(b"H(q[0]);",b"X(q[0]);",1),LIB,checkpoint=ck)
    assert ck.read_bytes()==unmodified
    mutant=json.loads(unmodified);mutant["history"][0]["promoted"]=1 # bool vs int, strict JSON replay
    forged=tmp_path/"forged.json";forged.write_text(json.dumps(mutant));before=forged.read_bytes()
    with pytest.raises(d.DiscoveryError):d.discover(POLICY,CIRCUIT,LIB,checkpoint=forged)
    assert forged.read_bytes()==before

@pytest.mark.parametrize("old,new",[
    (b"minimize toffoli_count",b"maximize toffoli_count"),
    (b"peak_workspace",b"toffoli_count"),
    (b"preserve quantum_phase;",b""),
    (b"preserve output_contract;",b"preserve mathematical_equivalence;"),
    (b"preserve output_contract;",b"preserve arbitrary_host_side_effect;"),
    (b"= 32;",b"= 0;"),(b"= 32;",b"= 129;"),(b"= 32;",b"= 999999999999999999;"),
    (b"= 32;",b"= 1.0;"),(b"= 32;",b"= 1__0;"),
    (b"verify using APEDP;",b"verify using python;"),
    (b"return best_verified_candidate;",b"return first_candidate;"),
    (b"circuit: Circuit",b"circuit: Any"),
    (b"}",b"};"),
    (b"search budget",b"import os; search budget"),
])
def test_bad_policy(old,new):
    with pytest.raises(d.DiscoveryError):d.native_compile(POLICY.replace(old,new),CIRCUIT,LIB)

def test_fail_closed_bounds_and_pin(monkeypatch):
    width7=b"quantum fn wide()->bits[7]{q=qubits[7](); H(q[0]); return measure(q);}"
    with pytest.raises(d.DiscoveryError):d.discover(POLICY,width7,LIB)
    with pytest.raises(d.DiscoveryError):d.native_compile(POLICY,CIRCUIT+b"import os;",LIB)
    with pytest.raises(d.DiscoveryError):d.native_compile(POLICY+b"\x00",CIRCUIT,LIB)
    monkeypatch.setattr(d,"APEDP_PINS",{})
    with pytest.raises(d.DiscoveryError):d.discover(POLICY,CIRCUIT,LIB)

def test_native_refusal_does_not_write_output():
    lib=ctypes.CDLL(str(LIB));f=lib.nx_discover_compile
    f.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32,ctypes.POINTER(d.NativeDiscovery)]
    f.restype=ctypes.c_int32
    out=d.NativeDiscovery();ctypes.memset(ctypes.byref(out),0xab,ctypes.sizeof(out))
    before=bytes(out)
    bad=POLICY.replace(b"APEDP",b"untrusted")
    assert f(bad,len(bad),CIRCUIT,len(CIRCUIT),ctypes.byref(out))==2
    assert bytes(out)==before
    assert f(POLICY,len(POLICY),b"bad",3,ctypes.byref(out))==3
    assert bytes(out)==before

def test_apedp_rejects_phase_and_contract_mutants():
    mod,_=d._apedp()
    # Same |0> terminal Z distribution, different full unitary.
    original=Program("phase",1,(("Z",0),))
    for mutant in (Program("phase",1,()),Program("phase",1,(("S",0),)),Program("phase",1,(("Z",0),),copies=2)):
        with pytest.raises(ValueError):d.verify_apedp(original,mutant,mod)
    # This gate list exercises the exact APEDP native decomposition of all
    # supported nonnative gates, including their phase and arbitrary basis inputs.
    p=Program("complete",3,(("Y",0),("CZ",0,1),("SWAP",1,2),("CCX",0,1,2),("CCZ",0,1,2)))
    cert=d.verify_apedp(p,p,mod)
    assert cert["apedp"]["columns"]==8 and cert["status"]=="CERTIFIED"

def test_fresh_mixed_circuit_controls():
    r=random.Random(20270102)
    for case in range(24):
        gates=[]
        for _ in range(8):
            op=r.choice(["X","Y","H","Z","S","T","TDG","CX","CZ","SWAP","CCX","CCZ"])
            wires=r.sample(range(3),d.ARITY[op]);gates.append((op,*wires))
        # Independently add a valid exact involution pair.
        gates.extend([("CCX",0,1,2),("CCX",1,0,2)])
        src=("quantum fn fresh()->bits[3]{ q=qubits[3](); "+" ".join(g[0]+"("+",".join(f"q[{i}]" for i in g[1:])+");" for g in gates)+" return measure(q);}").encode()
        result=d.discover(budget(12),src,LIB)
        assert result["status"]=="PROMOTED" and result["selected_metrics"]["toffoli_count"]<=result["baseline_metrics"]["toffoli_count"]-2
        assert all(result["selected_metrics"][k]<=result["baseline_metrics"][k] for k in result["baseline_metrics"])
        assert all(x["proof"]["status"]=="CERTIFIED" for x in result["history"])

FIELD=b"discover fn field_multiply(a: GF<4096>, b: GF<4096>) -> GF<4096> { ensure result == a * b; minimize { quantum_gates, ancilla_qubits, computational_cost } certify exact; }"

def test_field_typed_exact_signature():
    assert d.parse_field(FIELD,LIB)==d.FIELD_SIGNATURE
    for old,new in ((b"4096",b"256"),(b"a * b",b"a + b"),(b"certify exact",b"certify approx"),
                    (b"ancilla_qubits",b"peak_workspace"),(b"==",b"="),(b"field_multiply",b"arbitrary")):
        with pytest.raises(d.DiscoveryError):d.parse_field(FIELD.replace(old,new),LIB)
    with pytest.raises(d.DiscoveryError):d.parse_field(FIELD+b" import evil",LIB)

def test_field_dispatch_real(tmp_path):
    root=os.environ.get("NEXUS_FIELD_REPO")
    binary=os.environ.get("NEXUS_FIELD_BINARY")
    if not root or not binary:pytest.skip("field adapter executable/repo not supplied")
    ck=tmp_path/"field.json"
    r=d.discover_field(FIELD,LIB,repo_root=root,checkpoint=ck,binary=binary,trials=100,rounds=1)
    assert r["generation"]==1 and r["verification"]["boolean_anf_exact"]
    assert r["verification"]["fresh_dirty_state_checks"]==256 and r["pure_output_initial_target"]==0
    assert r["selected_cost"]["ccx"]==42 and r["selected_cost"]["wires"]==36
    prior=ck.read_bytes()
    with pytest.raises(d.DiscoveryError):
        d.discover_field(FIELD.replace(b"a * b",b"a + b"),LIB,repo_root=root,checkpoint=ck,binary=binary,trials=100,rounds=1)
    assert ck.read_bytes()==prior
    again=d.discover_field(FIELD,LIB,repo_root=root,checkpoint=ck,binary=binary,trials=100,rounds=1)
    assert again["generation"]==2 and again["history"][0]==r["history"][0]

def test_unplanted_fresh_objectives():
    r=random.Random(2027010314);rows=[]
    for case in range(20):
        gates=[]
        for _ in range(r.randrange(6,13)):
            op=r.choice(["X","Y","H","Z","S","T","TDG","CX","CZ","SWAP","CCX","CCZ"])
            gates.append((op,*r.sample(range(3),d.ARITY[op])))
        src=("quantum fn fresh()->bits[3]{ q=qubits[3](); "+" ".join(g[0]+"("+",".join(f"q[{i}]" for i in g[1:])+");" for g in gates)+" return measure(q);}").encode()
        result=d.discover(budget(12),src,LIB)
        assert all(result["selected_metrics"][k]<=result["baseline_metrics"][k] for k in result["baseline_metrics"])
        assert all(x["proof"]["status"]=="CERTIFIED" for x in result["history"])
        rows.append({"case":case,"status":result["status"],"before":result["baseline_metrics"],"after":result["selected_metrics"],"native_incumbent":result["native_proposal_metrics"],"evaluated":result["evaluated"]})
    assert any(x["status"]=="RETAINED_BASELINE" for x in rows)
    # No planted cancellation and no required win count.
    receipts=os.environ.get("NEXUS_FRESH_RECEIPT")
    if receipts:Path(receipts).write_text(json.dumps({"seed":2027010314,"planted":False,"rows":rows},indent=2)+"\n")
