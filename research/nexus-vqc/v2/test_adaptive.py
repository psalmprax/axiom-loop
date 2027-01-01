from dataclasses import replace
import numpy as np
import pytest
from axiom_loop.vqc.adaptive import AdaptiveMemory
from axiom_loop.vqc.memory import VirtualMemory,PRODUCT,hash_file
from axiom_loop.vqc.dashboard import App

def old_state(m,l):
    return np.concatenate([m.pages[p].state[s] for p,s in m._checked(l)])
def test_random_ranges_and_forced_dense():
    rng=np.random.default_rng(20270101)
    for cap in (1,5,128):
        m=AdaptiveMemory(128,max_runs=cap);l=m.allocate(0,128,1)
        v=VirtualMemory(128,page_size=16);k=v.allocate(0,128,1)
        for _ in range(500):
            a=int(rng.integers(0,128));b=int(rng.integers(a+1,129));g=[str(rng.choice(tuple(PRODUCT))) for i in range(int(rng.integers(1,8)))]
            m.apply_sequence(l,g,a,b-a);v.apply_sequence(k,g,a,b-a)
            assert np.array_equal(m.materialize(l),old_state(v,k))
            assert m.state_counts(l)==v.state_counts(k)
        assert m.stats()["dense_state_bytes"]==128 if cap==1 else True
def test_lease_ownership_and_memory():
    m=AdaptiveMemory(1_000_000_000,max_resident_bytes=4096);l=m.allocate(999_999_990,10,9)
    assert m.lookup_handle(l.handle(9),9)==(999_999_999,0)
    with pytest.raises(ValueError):m.allocate(999_999_995,2,9)
    with pytest.raises(ValueError):m.apply(replace(l,owner=1),"H")
    with pytest.raises(ValueError):m.lookup_handle(l.handle(0),1)
    assert m.inspect(999_999_990,10)[9]["state"]=="0"
    m.release(l,discard=True);assert m.resident_bytes==0
    k=m.allocate(l.start,l.count,l.owner)
    with pytest.raises(ValueError):m.lookup_handle(l.handle(0),9)
    assert k.epoch!=l.epoch
def test_bell_product_alignment_and_measure_tapes():
    m=AdaptiveMemory(100);l=m.allocate(1,80,2)
    v=VirtualMemory(100,page_size=8);k=v.allocate(1,80,2)
    for a,n,gates in [(1,10,("X",)),(13,20,("Z",)),(35,12,("X","Z"))]:
        m.prepare_bell(l,a,n);v.prepare_bell(k,a,n)
        for g in gates:m.bell_pauli(l,g,a,n);v.bell_pauli(k,g,a,n)
        assert m.bell_correlations(l,a,n)==v.bell_correlations(k,a,n)
    orig=m.materialize(l)
    assert np.array_equal(orig,old_state(v,k))
    with pytest.raises(ValueError):m.apply(l,"H",0,15)
    with pytest.raises(ValueError):m.bell_pauli(l,"X",2,4)
    assert np.array_equal(m.materialize(l),orig)
    rng=np.random.default_rng(91)
    for a,n in [(1,10),(13,20),(35,12)]:
        t=rng.integers(0,2,n//2,dtype=np.uint8);v0=orig[a:a+n:2];r=m.measure_bell_tape(l,t,a,n)
        expect=np.empty(n,dtype=np.uint8);expect[::2]=t;expect[1::2]=t^((v0-6)&1)
        assert np.array_equal(m.materialize(l,a,n),expect) and r["outcomes"]==np.bincount(2*expect[::2]+expect[1::2],minlength=4).tolist()
    m.apply(l,"H");expected=m.materialize(l);t=rng.integers(0,2,80,dtype=np.uint8)
    expected=np.where(expected<2,expected,t)
    r=m.measure_product_tape(l,t);assert np.array_equal(m.materialize(l),expected) and r["one"]==int(expected.sum())
    m.reset_product(l);assert m.stats()["dense_state_bytes"]==0 and m.stats()["runs"]==1
def test_run_bell_materialization_odd_read():
    m=AdaptiveMemory(32);l=m.allocate(0,32,1);m.prepare_bell(l);m.bell_pauli(l,"Z",4,12)
    full=m.materialize(l)
    assert np.array_equal(m.materialize(l,3,14),full[3:17])
    for i in range(32):assert m.lookup_handle(l.handle(i),1)[1]==full[i]
    t=np.zeros(16,dtype=np.uint8);r=m.measure_bell_tape(l,t);assert r["outcomes"]==[16,0,0,0]
def test_budget_rejects_dense_atomically():
    m=AdaptiveMemory(1_000_000,max_resident_bytes=4096,max_runs=2);l=m.allocate(0,1_000_000,1)
    m.apply(l,"H",0,100);before=m.state_counts(l)
    with pytest.raises(MemoryError):m.apply(l,"S",10,10)
    assert m.state_counts(l)==before
    with pytest.raises(MemoryError):m.measure_product_tape(l,np.zeros(l.count,dtype=np.uint8))
    assert m.state_counts(l)==before
def test_checkpoint_both_representations_and_tamper(tmp_path):
    m=AdaptiveMemory(128,max_runs=3);l=m.allocate(0,64,1);m.prepare_bell(l)
    k=m.allocate(64,64,2);m.apply(k,"H");m.measure_product_tape(k,np.arange(64,dtype=np.uint8)%2)
    f=tmp_path/"a.npz";digest=m.checkpoint(f);n=AdaptiveMemory.restore(f,digest)
    assert np.array_equal(n.materialize(l),m.materialize(l)) and np.array_equal(n.materialize(k),m.materialize(k))
    assert n.stats()==m.stats()
    n.release(l,discard=True);n.release(k,discard=True);assert n.resident_bytes==0
    with pytest.raises(ValueError):AdaptiveMemory.restore(f,"0"*64)
    with np.load(f,allow_pickle=False) as d:payload={key:d[key] for key in d.files}
    payload[f"s{k.epoch}"][0]=10
    bad=tmp_path/"bad.npz";np.savez(bad,**payload)
    with pytest.raises(ValueError):AdaptiveMemory.restore(bad,hash_file(bad))
def test_full_capacity_small_state_and_dense_transition():
    m=AdaptiveMemory(10_000_000);l=m.allocate(0,10_000_000,1)
    assert m.resident_bytes<4096
    m.prepare_bell(l);m.bell_pauli(l,"X");assert m.bell_correlations(l)["zz_minus"]==5_000_000
    t=np.arange(5_000_000,dtype=np.uint8)&1
    r=m.measure_bell_tape(l,t);assert r["outcomes"]==[0,2_500_000,2_500_000,0]
    v=m.materialize(l);assert np.array_equal(v[::2],t) and np.array_equal(v[1::2],t^1)
    assert m.stats()["dense_state_bytes"]==0 and m.stats()["packed_state_bytes"]==1_250_000
def test_dashboard_adapter():
    a=App(128,backend="adaptive");assert a.status()["active"]==0
    assert a.action({"action":"allocate"})["status"]["active"]==128
    assert a.action({"action":"bell"})["result"]["pairs"]==64
    assert a.action({"action":"bell_z"})["result"]["xx_minus"]==64
    assert a.action({"action":"measure"})["result"]["parity_violations"]==0
    assert a.action({"action":"release","discard":True})["status"]["active"]==0

def test_batched_range_composition_and_packed_labels():
    rng=np.random.default_rng(16)
    for cap in (2,4096):
        a=AdaptiveMemory(257,max_runs=cap);l=a.allocate(0,257,2)
        b=VirtualMemory(257,page_size=16);k=b.allocate(0,257,2)
        for _ in range(10):
            ops=[]
            for _ in range(24):
                x=int(rng.integers(0,257));y=int(rng.integers(x+1,258));gs=[str(rng.choice(tuple(PRODUCT))) for _ in range(4)]
                ops.append((x,y,gs));b.apply_sequence(k,gs,x,y-x)
            a.apply_program(l,ops);assert np.array_equal(a.materialize(l),old_state(b,k))
    a=AdaptiveMemory(257);l=a.allocate(0,257,1);a.apply(l,"H")
    t=rng.integers(0,2,257,dtype=np.uint8);a.measure_product_tape(l,t)
    assert a.stats()["packed_state_bytes"]==33
    a.apply_program(l,[(0,257,["H","S"])]);mapping=PRODUCT["S"][PRODUCT["H"]]
    assert np.array_equal(a.materialize(l),mapping[t]);assert np.array_equal(a.materialize(l,3,226),mapping[t[3:229]])
    a.apply(l,"X",17,33);expected=mapping[t];expected[17:50]=PRODUCT["X"][expected[17:50]]
    assert np.array_equal(a.materialize(l),expected)
    assert a.stats()["dense_state_bytes"]==257
def test_program_prevalidation_atomic_entanglement():
    a=AdaptiveMemory(16);l=a.allocate(0,16,1);a.prepare_bell(l,8,8)
    before=a.materialize(l)
    with pytest.raises(ValueError):a.apply_program(l,[(0,4,["H"]),(7,12,["S"])])
    assert np.array_equal(a.materialize(l),before)

def test_native_materialization_offset_and_histogram():
    import os
    from axiom_loop.vqc.native import NativeProduct
    if not os.environ.get("VQC_NATIVE"):pytest.skip("native unavailable")
    n=NativeProduct(os.environ["VQC_NATIVE"]);rng=np.random.default_rng(2027)
    a=rng.integers(0,2,1003,dtype=np.uint8);bits=np.packbits(a,bitorder="little")
    for start,count in [(0,1003),(1,1000),(7,1),(8,17),(993,10),(33,493)]:
        expected=np.array([4,3],dtype=np.uint8)[a[start:start+count]]
        assert np.array_equal(n.unpack_binary(bits,start,count,4,3),expected)
        assert n.count_labels(expected)==np.bincount(expected,minlength=11).tolist()
    ends=np.array([4,12,16,19],dtype="<u8");codes=np.array([0,8,2,1],dtype=np.uint8)
    expected=np.array([0]*4+[8,10]*4+[2]*4+[1]*3,dtype=np.uint8)
    assert np.array_equal(n.expand_runs(ends,codes,3,14),expected[3:17])
    with pytest.raises(ValueError):n.expand_runs(ends,np.array([0,11,2,1],dtype=np.uint8),0,19)
    with pytest.raises(ValueError):n.count_labels(np.array([255],dtype=np.uint8))
def test_packed_checkpoint_partial_and_bounds(tmp_path):
    a=AdaptiveMemory(257);l=a.allocate(0,257,1);a.apply(l,"H")
    t=np.arange(257,dtype=np.uint8)&1;a.measure_product_tape(l,t);a.apply(l,"S")
    f=tmp_path/"packed.npz";d=a.checkpoint(f);b=AdaptiveMemory.restore(f,d)
    assert np.array_equal(a.materialize(l),b.materialize(l));assert b.state_counts(l)==a.state_counts(l)
    with pytest.raises(ValueError):b.prepare_bell(l,0,2)
    huge=AdaptiveMemory(1_000_000_000,max_resident_bytes=4096);k=huge.allocate(0,1_000_000_000,1)
    with pytest.raises(MemoryError):huge.materialize(k)
    with pytest.raises(MemoryError):huge.measure_product_z(k,np.random.default_rng(1))
