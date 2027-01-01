import json,threading,urllib.request,urllib.error
from dataclasses import replace
import numpy as np
import pytest
from axiom_loop.vqc.memory import VirtualMemory,Lease,PRODUCT,hash_file
from axiom_loop.vqc.execution import exact_job
from axiom_loop.vqc.dashboard import App,create_server
from benchmark import explicit_apply

@pytest.mark.parametrize("gate",tuple(PRODUCT))
def test_all_product_states(gate):
    m=VirtualMemory(6,page_size=2);l=m.allocate(0,6,9)
    prep=[(),("X",),("H",),("X","H"),("H","S"),("X","H","S")]
    v=np.zeros((6,2),complex);v[:,0]=1
    for i,gs in enumerate(prep):
        for g in gs:m.apply(l,g,i,1);explicit_apply(v[i:i+1],g)
    m.apply(l,gate);explicit_apply(v,gate)
    b=v[:,0].conj()*v[:,1];truth=np.stack((2*b.real,2*b.imag,abs(v[:,0])**2-abs(v[:,1])**2),axis=1)
    expected=np.array([[0,0,1],[0,0,-1],[1,0,0],[-1,0,0],[0,1,0],[0,-1,0]],float)
    assert np.allclose(truth,expected[[m.lookup_handle(l.handle(i),9)[1] for i in range(6)]])
def test_lease_boundary_atomic_and_generation():
    m=VirtualMemory(1_000_000_000,page_size=16,max_resident_bytes=9*32)
    l=m.allocate(10,9,3);assert m.active==9 and m.resident_bytes==9*32
    with pytest.raises(MemoryError):m.allocate(999_999_999,1,3)
    with pytest.raises(ValueError):m.allocate(9,2,4)
    with pytest.raises(ValueError):m.lookup_handle(l.handle(0),4)
    with pytest.raises(ValueError):m.apply(replace(l,owner=4),"H")
    with pytest.raises(ValueError):m.apply(l,"H",0,10)
    with pytest.raises(ValueError):m.release(l)
    assert m.state_counts(l)[0]==9
    m.release(l,discard=True);assert m.active==0 and m.resident_bytes==0
    n=m.allocate(10,9,3);assert l.epoch!=n.epoch
    with pytest.raises(ValueError):m.lookup_handle(l.handle(0),3)
    with pytest.raises(ValueError):m.allocate(1_000_000_000,1,1)
    m.release(n,discard=True);tail=m.allocate(999_999_999,1,4);assert m.lookup_handle(tail.handle(0),4)==(999_999_999,0)
def test_product_measurement_and_partial_range():
    m=VirtualMemory(16,page_size=4);l=m.allocate(0,16,1)
    m.apply(l,"X",4,4);m.apply(l,"H",8,8)
    r=m.measure_product_z(l,np.random.default_rng(42),0,8)
    assert r==dict(zero=4,one=4,shots=8) and m.state_counts(l)[2]==8
    rr=m.measure_product_z(l,np.random.default_rng(42),8,8)
    assert rr["zero"]+rr["one"]==8 and sum(m.state_counts(l)[2:])==0
    m.reset_product(l);m.prepare_bell(l)
    with pytest.raises(ValueError):m.measure_product_z(l,np.random.default_rng(42))
def test_fusion_and_failure_atomic():
    a=VirtualMemory(16,page_size=4);b=VirtualMemory(16,page_size=4)
    la=a.allocate(0,16,1);lb=b.allocate(0,16,1)
    rng=np.random.default_rng(42)
    for _ in range(32):
        gates=[str(rng.choice(tuple(PRODUCT))) for _ in range(15)]
        a.apply_sequence(la,gates)
        for g in gates:b.apply(lb,g)
        assert all(np.array_equal(a.pages[p].state,b.pages[p].state) for p in a.pages)
    a.reset_product(la);a.prepare_bell(la,12,4)
    snapshot=[p.state.copy() for p in a.pages.values()]
    with pytest.raises(ValueError):a.apply_sequence(la,["H","S"])
    assert all(np.array_equal(before,p.state) for before,p in zip(snapshot,a.pages.values()))
    with pytest.raises(ValueError):a.prepare_bell(la,1,2)
    with pytest.raises(ValueError):a.apply(la,"T")
    with pytest.raises(ValueError):a.apply_sequence(la,["H","T"])
def test_bell_components_and_exact_certificates():
    m=VirtualMemory(32,page_size=8);l=m.allocate(0,32,1);m.prepare_bell(l)
    for off,x,z in [(0,0,0),(8,1,0),(16,0,1),(24,1,1)]:
        if x:m.bell_pauli(l,"X",off,8)
        if z:m.bell_pauli(l,"Z",off,8)
        result=m.bell_correlations(l,off,8)
        assert result["xx_minus"]==4*z and result["zz_minus"]==4*x
        gates=[["H",0],["CX",0,1]]+([["X",0]] if x else [])+([["Z",0]] if z else [])+[["CX",0,1],["H",0]]
        r=exact_job(2,gates);assert r["basis_probabilities"][z+2*x]==pytest.approx(1)
    assert m.bell_correlations(l)["bell_counts"]==[4]*4
    a=m.measure_bell_z(l,np.random.default_rng(15))
    assert a["parity_violations"]==0 and sum(a["outcomes"])==16
    for off,x in [(0,0),(8,1),(16,0),(24,1)]:
        for i in range(off,off+8,2):assert m.lookup_handle(l.handle(i),1)[1]^m.lookup_handle(l.handle(i+1),1)[1]==x
def test_checkpoint_restore_and_tamper(tmp_path):
    m=VirtualMemory(101,page_size=8);l=m.allocate(0,20,1);m.prepare_bell(l);l2=m.allocate(99,2,2);m.apply(l2,"S")
    f=tmp_path/"checkpoint.npz";digest=m.checkpoint(f);r=VirtualMemory.restore(f,digest)
    assert r.bell_correlations(l)==m.bell_correlations(l) and r.state_counts(l2)==m.state_counts(l2)
    r.release(l,discard=True);r.release(l2,discard=True);assert r.resident_bytes==0
    with pytest.raises(ValueError):VirtualMemory.restore(f,"0"*64)
    with np.load(f,allow_pickle=False) as d:payload={k:d[k] for k in d.files}
    payload["0_state"][1]=0
    bad=tmp_path/"invalid.npz";np.savez(bad,**payload)
    with pytest.raises(ValueError):VirtualMemory.restore(bad,hash_file(bad))
def test_native_invalid_value_no_oob():
    import os
    from axiom_loop.vqc.native import NativeProduct
    if not os.environ.get("VQC_NATIVE"):pytest.skip("native library not configured")
    n=NativeProduct(os.environ["VQC_NATIVE"])
    bad=np.array([255],dtype=np.uint8)
    with pytest.raises(ValueError):n.apply_prevalidated(bad,PRODUCT["H"])
    assert bad[0]==255
def test_exact_budget_and_nonlinear():
    r=exact_job(2,[["H",0],["CX",0,1],["T",0],["CX",0,1],["H",0]])
    assert r["basis_probabilities"][0]==pytest.approx((1+2**-.5)/2)
    with pytest.raises(ValueError):exact_job(9,[])
    with pytest.raises(ValueError):exact_job(2,[["CX",1,1]])
def test_http_real_runtime():
    app=App(128);server=create_server(app);root=f"http://127.0.0.1:{server.server_port}"
    t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
    def get(path):return json.load(urllib.request.urlopen(root+path))
    def post(body,token=app.token):
        req=urllib.request.Request(root+"/api/v1/action",data=json.dumps(body).encode(),headers={"Content-Type":"application/json","X-VQC-Token":token},method="POST")
        return json.load(urllib.request.urlopen(req))
    try:
        assert get("/api/v1/status")["active"]==0
        with pytest.raises(urllib.error.HTTPError) as e:post({"action":"allocate"},"wrong")
        assert e.value.code==403
        assert post({"action":"allocate"})["status"]["active"]==128
        assert post({"action":"bell"})["result"]["pairs"]==64
        assert post({"action":"bell_z"})["result"]["xx_minus"]==64
        assert get("/api/v1/addresses?start=126&count=2")[0]["state"]=="Phi-"
        assert post({"action":"measure"})["result"]["parity_violations"]==0
        assert post({"action":"release","discard":True})["status"]["active"]==0
        assert post({"action":"exact","qubits":2,"gates":[["H",0],["CX",0,1]]})["result"]["exact_basis_certificate"]
        with pytest.raises(urllib.error.HTTPError):get("/api/v1/addresses?start=0&count=513")
    finally:server.shutdown();server.server_close();t.join()
