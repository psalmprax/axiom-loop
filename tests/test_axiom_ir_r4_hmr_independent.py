"""Independent native replay must reject altered quantum/bit order."""
import json,shutil,subprocess
from pathlib import Path
import pytest
from test_axiom_ir_r4_hmr import _fixture

ROOT=Path(__file__).resolve().parents[1]
@pytest.fixture(scope='module')
def replay(tmp_path_factory):
 cxx=shutil.which('g++')
 if not cxx:pytest.skip('g++ unavailable')
 exe=tmp_path_factory.mktemp('hmr-replay')/'replay'
 subprocess.run([cxx,'-std=c++17','-O2',str(ROOT/'scripts/native/axiom_ir_r4_hmr_independent_replay.cpp'),'-o',str(exe)],check=True)
 return exe

def op(code,*q,bit=None,cond=None):return code,q,bit,cond
@pytest.mark.parametrize('middle,accept',[(op(17,1),True),(op(17,0),False),(op(145,1,cond=0),False),(op(66,bit=0),False)])
def test_native_independent_replay(replay,tmp_path,middle,accept):
 first=op(17,0); moved=op(80,0,bit=0); tail=op(17,2)
 src=tmp_path/'src.kmb';dst=tmp_path/'dst.kmb';plan=tmp_path/'plan.tsv'
 _fixture(src,[first,middle,moved,tail]);_fixture(dst,[first,moved,middle,tail]);plan.write_text('2\t1\t0\t0\n')
 result=subprocess.run([replay,src,dst,plan],capture_output=True,text=True)
 if accept:assert result.returncode==0 and json.loads(result.stdout)['moves']==1
 else:assert result.returncode!=0
