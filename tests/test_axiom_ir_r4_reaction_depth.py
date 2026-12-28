"""Small self-contained native reaction-depth checks (no Kickmix dependency)."""
import json
from pathlib import Path
import shutil
import struct
import subprocess
import pytest

ROOT=Path(__file__).resolve().parents[1]
MAGIC=bytes.fromhex('d750c7d5c329d326e3cc9f6834f2b8bf')


def fixture(rows,nq,nb):
    columns={k:bytearray() for k in range(1,12)}
    counts=[len(rows),0,0,0,0,0,0,0,0]
    for op,qs,bit,cond in rows:
        columns[1].append(op)
        qn=(op>>4)&3
        assert len(qs)==qn
        if qn:
            counts[4-qn]+=1
            base={3:2,2:5,1:7}[qn]
            for i,q in enumerate(qs):columns[base+i]+=struct.pack('<I',q)
        if op&64:
            counts[4]+=1
            columns[8]+=struct.pack('<I',bit)
        if op&128:
            counts[5]+=1
            columns[9]+=struct.pack('<I',cond)
    columns[11]+=struct.pack('<Q',0)
    return MAGIC+struct.pack('<4I9Q',2,nq,nb,0,*counts)+b''.join(
        struct.pack('<QQ',k,len(v))+v for k,v in columns.items())


@pytest.fixture(scope='module')
def native(tmp_path_factory):
    cxx=shutil.which('g++')
    if not cxx:pytest.skip('g++ unavailable')
    tmp=tmp_path_factory.mktemp('reaction_depth')
    exe=tmp/'depth'
    subprocess.run([cxx,'-std=c++17','-O2',str(ROOT/'scripts/native/axiom_ir_r4_reaction_depth.cpp'),'-o',str(exe)],check=True)
    return exe


def run(native,tmp_path,rows,nq,nb):
    p=tmp_path/'fixture.kmb';p.write_bytes(fixture(rows,nq,nb))
    return json.loads(subprocess.check_output([native,p],text=True))


def op(code,*q,bit=0,cond=0):
    return code,q,bit,cond


def test_independent_and_serial_reactions(native,tmp_path):
    a=run(native,tmp_path,[op(49,0,1,2),op(49,3,4,5)],6,0)
    b=run(native,tmp_path,[op(49,0,1,2),op(49,2,3,4)],5,0)
    assert a['reaction_depth']==1 and b['reaction_depth']==2


def test_terminal_depth_not_historical_max(native,tmp_path):
    a=run(native,tmp_path,[op(80,0,bit=0),op(64,bit=0)],1,1)
    assert a['reaction_depth']==0
    b=run(native,tmp_path,[op(80,0,bit=0),op(129,cond=0),op(17,1),op(1)],2,1)
    assert b['reaction_depth']==1 and b['max_guard_depth']==1


def test_conditional_swap_preserves_guard_dependency(native,tmp_path):
    a=run(native,tmp_path,[op(49,0,1,2),op(80,0,bit=0),op(162,2,3,cond=0),op(80,3,bit=1)],4,2)
    assert a['reaction_depth']==3


@pytest.mark.parametrize('mutator',[
    lambda data:data[:-1],
    lambda data:bytes([0])+data[1:],
    lambda data:data[:120]+bytes([33])+data[121:]
])
def test_bad_stream_rejected(native,tmp_path,mutator):
    p=tmp_path/'invalid.kmb'
    p.write_bytes(mutator(fixture([op(17,0)],1,0)))
    got=subprocess.run([native,p],capture_output=True)
    assert got.returncode!=0 and not got.stdout
