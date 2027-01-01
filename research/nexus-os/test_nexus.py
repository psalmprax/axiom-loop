import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import threading
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import pytest
import numpy as np
from axiom_loop.nexusq import compile_source,Program,execute,certify_small,capabilities
from axiom_loop.nexusq.optimizer import optimize,verify
from axiom_loop.nexusq.studio import create_server
from axiom_loop.vqc.hybrid import compile_hybrid

HERE=Path(__file__).parent
BELL=(HERE/'examples/bell.nq').read_text()
STREAM=(HERE/'examples/stream_10m.nq').read_text()

def test_bell_compiler_roundtrip():
    p=compile_source(BELL)
    assert p.width==2 and p.gates==(('H',0),('CX',0,1))
    assert Program.from_dict(json.loads(json.dumps(p.to_dict())))==p
    assert p.digest==compile_source(BELL+' // comment').digest
    r=execute(p,shots=2048,seed=7,certify=True,batch=64)
    assert set(r['counts'])=={'0','3'} and sum(r['counts'].values())==2048
    assert r['certificate']['outcomes_verified']==4 and r['logical_slots_processed']==4096
    assert r['evidence_sha256']==execute(p,shots=2048,seed=7,certify=True,batch=64)['evidence_sha256']

@pytest.mark.parametrize('bad',[
    BELL.replace('bits[2]','bits[1]'),BELL.replace('qubits[2]','qubits[65]'),BELL.replace('q[1]','q[0]'),
    BELL.replace('q[1]','q[2]'),BELL.replace('H(q[0]);','RX(q[0]);'),BELL.replace('return measure(q);','return measure(q); H(q[0]);'),
    BELL.replace('return measure(q);','return measure(r);'),BELL.replace('H(q[0]);','measure(q);'),
    BELL.replace('H(q[0]);','for i in 0..3 { X(q[i]); }'),BELL.replace('H(q[0]);','for i in 0..2 { CX(q[i],q[i]); }'),
    BELL.replace('H(q[0]);','for i in 0..2 { for i in 0..2 { X(q[i]); } }'),BELL+' quantum fn more() {}',
    BELL.replace('H(q[0]);','H(q[0]); import(os);'),BELL.replace('qubits[2]','qubits[0]'),
    STREAM.replace('250_000','25_000_001'), STREAM.replace('execute_stream(ensemble)','execute_stream(template)'),
    STREAM.replace('repeat_independent','clone'),BELL+' '*65536, BELL.replace('q[0]','q[−1]'),
    STREAM.replace('for i in 1..40 { CX(template[0], template[i]); }','for i in 1..40 { for j in 1..40 { for k in 1..40 { X(template[k]); } } }'),
])
def test_malformed_source(bad):
    with pytest.raises(ValueError):compile_source(bad)

@pytest.mark.parametrize('key,value',[('abi','unknown'),('width',True),('gates',[['H',True]]),('gates',[['CX',0,0]]),('gates',[['CX',0,2]]),('initial_state','unknown'),('measurement','x'),('bit_order','msb'),('copies',False),('name','for'),('gates',{})])
def test_malformed_ir(key,value):
    data=compile_source(BELL).to_dict();data[key]=value
    with pytest.raises(ValueError):Program.from_dict(data)

@pytest.mark.parametrize('seed',range(12))
def test_v4_and_independent_apedp(seed):
    rng=np.random.default_rng(seed);n=4;g=[]
    for _ in range(14):
        op=str(rng.choice(['H','S','SDG','X','Y','Z','T','TDG','CX','CZ','SWAP','CCX','CCZ']))
        k=3 if op in ('CCX','CCZ') else 2 if op in ('CX','CZ','SWAP') else 1
        g.append((op,*map(int,rng.choice(n,k,replace=False))))
    source='quantum fn random_test() -> bits[4] { q = qubits[4](); '+''.join(f'{op}('+','.join(f'q[{i}]' for i in qs)+');' for op,*qs in g)+' return measure(q); }'
    p=compile_source(source);assert p.gates==tuple(g)
    assert certify_small(p)['outcomes_verified']==16
    r=execute(p,shots=128,seed=seed,batch=32)
    direct=np.concatenate(list(compile_hybrid(n,g).stream(128,np.random.default_rng(seed),batch=32)))
    expected={str(int(k)):int(v) for k,v in zip(*np.unique(direct,return_counts=True))}
    assert expected==r['counts']

def test_stream_10m():
    p=compile_source(STREAM);assert p.width==40 and len(p.gates)==42 and p.copies==250000
    r=execute(p,seed=42,batch=10000)
    assert r['logical_slots_processed']==10_000_000 and r['output_bytes_hashed']==2_000_000
    assert set(r['counts'])=={'0',str((1<<40)-1)}
    assert abs(r['counts'][str((1<<40)-1)]/p.copies-(1-2**-.5)/2)<.004
    assert r['max_output_batch_bytes']==80000 and not r['globally_entangled_across_shots']
    with pytest.raises(ValueError):execute(p,shots=1)
    with pytest.raises(ValueError):execute(p,shots=True)
    with pytest.raises(ValueError):certify_small(p)

@pytest.mark.parametrize('args',[{'shots':True},{'shots':0},{'shots':500000001},{'seed':-1},{'seed':True},{'batch':250001},{'certify':1},{'max_support':False}])
def test_bad_execution(args):
    with pytest.raises(ValueError):execute(compile_source(BELL),**args)

def test_histogram_bounded():
    p=Program('wide',20,tuple(('H',i) for i in range(20)))
    r=execute(p,shots=10000,seed=0,batch=10000)
    assert r['counts'] is None and not r['counts_complete'] and r['shots']==10000

@pytest.mark.parametrize('seed',range(10))
def test_unitary_cancel(seed):
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Operator
    from axiom_loop.nexusq.optimizer import INVERSE
    rng=np.random.default_rng(seed)
    seq=[('H',0),('T',1),('CX',0,2),('SDG',2),('SWAP',1,2),('CCX',0,1,2),('CCZ',0,1,2)]
    order=[seq[int(i)] for i in rng.permutation(len(seq))];inv=[(INVERSE[g[0]],*g[1:]) for g in reversed(order)]
    p=Program('cancel',3,tuple(order+inv+[('H',1),('CX',1,2)]));q,proof=optimize(p)
    assert len(p.gates)==16 and len(q.gates)==2 and verify(p,q,proof)['status']=='passed'
    def matrix(program):
        c=QuantumCircuit(program.width)
        for op,*qs in program.gates:getattr(c,op.lower())(*qs)
        return Operator(c).data
    np.testing.assert_allclose(matrix(p),matrix(q),atol=2e-12,rtol=0)
    bad=copy.deepcopy(proof);bad['cancelled_pairs'][0]=[0,2]
    with pytest.raises(ValueError):verify(p,q,bad)
    bad=copy.deepcopy(proof);bad['retained_indices']=[0,1]
    with pytest.raises(ValueError):verify(p,q,bad)

def test_studio_http():
    server=create_server();thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();origin=f'http://127.0.0.1:{server.server_port}'
    try:
        page=urlopen(origin+'/').read().decode();token=re.search('name="nexus-token" content="([^"]+)"',page)[1]
        assert 'NEXUS-Q Studio' in page and 'source' in page
        assert json.load(urlopen(origin+'/api/v1/capabilities'))==capabilities()
        assert urlopen(origin+'/studio.js').status==200
        def req(data,auth=True,wrong_origin=False):
            headers={'Content-Type':'application/json','Origin':('http://example.test' if wrong_origin else origin)}
            if auth:headers['X-Nexus-Token']=token
            return Request(origin+'/api/v1/job',json.dumps(data).encode(),headers=headers)
        for auth,wrong in [(False,False),(True,True)]:
            with pytest.raises(HTTPError) as err:urlopen(req({'action':'compile','source':BELL},auth,wrong))
            assert err.value.code==403
        result=json.load(urlopen(req({'action':'run','source':BELL,'shots':64,'seed':1,'certify':True})))
        assert result['shots']==64 and result['certificate']['status']=='passed'
        with pytest.raises(HTTPError) as err:urlopen(req({'action':'run','source':STREAM.replace('250_000','25_000_000')}))
        assert err.value.code==400
    finally:server.shutdown();server.server_close();thread.join()

def test_native_and_disk(tmp_path):
    import importlib.util
    spec=importlib.util.spec_from_file_location('nexus_image',HERE/'image.py');image=importlib.util.module_from_spec(spec);spec.loader.exec_module(image)
    build=tmp_path/'build'
    subprocess.run(['make','-C',str(HERE/'kernel'),f'BUILD={build}'],check=True)
    efi=(build/'BOOTX64.EFI').read_bytes();out=tmp_path/'vm';result=image.build(efi,out)
    assert result['format_verification']['primary_backup_gpt_crc'] and result['actual_vmware_boot']=='not tested'
    descriptor=(out/'NEXUS-KERNEL.vmdk').read_text()
    assert descriptor.count('RW ')==1 and '# Extent description\nRW ' in descriptor
    disk=out/'NEXUS-KERNEL-flat.vmdk'
    with disk.open('r+b') as f:f.seek(512+16);x=f.read(1);f.seek(512+16);f.write(bytes([x[0]^1]))
    with pytest.raises(ValueError,match='GPT checksum'):image.verify(disk,efi)
    subprocess.run(['cc','-std=c17','-Wall','-Wextra','-Werror',str(HERE/'kernel/test_boot.c'),'-o',str(tmp_path/'host-test')],check=True)
    subprocess.run([str(tmp_path/'host-test')],check=True)

@pytest.mark.parametrize('gate',[('Y',0),('SWAP',0,2),('CCZ',0,1,2),('CCX',0,1,2)])
def test_apedp_lowering_full_unitary(gate):
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Operator
    from axiom_loop.nexusq.runtime import _apedp_gates
    a=QuantumCircuit(3);b=QuantumCircuit(3)
    op,*qs=gate;getattr(a,op.lower())(*qs)
    for op,*qs in _apedp_gates([gate]):getattr(b,op.lower())(*qs)
    np.testing.assert_allclose(Operator(a).data,Operator(b).data,atol=2e-12,rtol=0)

@pytest.mark.parametrize('op',[('H',0),('Y',1),('CCZ',0,1,2),('CCX',0,1,2),('SWAP',2,1),('TDG',2)])
def test_qasm_roundtrip(op):
    from axiom_loop.nexusq.qasm import export_qasm,import_qasm
    from qiskit import QuantumCircuit
    from qiskit.quantum_info import Operator
    p=Program('qasm_test',3,(('H',0),op,('CX',1,2)))
    result=import_qasm(export_qasm(p))
    def matrix(x):
        qc=QuantumCircuit(x.width)
        for g,*qs in x.gates:getattr(qc,g.lower())(*qs)
        return Operator(qc).data
    np.testing.assert_allclose(matrix(p),matrix(result),atol=2e-12,rtol=0)

@pytest.mark.parametrize('transform',[lambda x:x.replace('stdgates.inc','https://bad.example/qasm'),lambda x:x.replace('h q[0]','rx(0.1) q[0]'),lambda x:x.replace('cx q[0], q[1]','cx q[0], q[0]'),lambda x:x.replace('c = measure q;','c = measure q; x q[0];')])
def test_qasm_reject(transform):
    from axiom_loop.nexusq.qasm import export_qasm,import_qasm
    with pytest.raises(ValueError):import_qasm(transform(export_qasm(compile_source(BELL))))
