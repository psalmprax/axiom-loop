"""Algebraic controls for conservative R50 screens, independent of DQI samples."""
from pathlib import Path
import shutil
import subprocess
import unittest

NATIVE=Path(__file__).resolve().parents[1]/'scripts/native'

CONTROLS=[
 ('global_product_span',r'''
 V a=atom(),b=atom(),c=atom();
 assert(prod(a,xorf(a,b))==xorf(prod(a,b),a));
 assert(prod(xorf(a,ONE()),b)==xorf(prod(a,b),b));
 assert(prod(xorf(a,b),c)==xorf(prod(a,c),prod(b,c)));
 vector<V> v{a,b,c,prod(a,b),xorf(prod(a,b),c)};
 auto [ok,mask]=represent(v,prod(a,b),3);assert(ok);
 V z;for(int j=0;j<5;j++)if(mask[j])z=xorf(z,v[j]);if(mask[5])z=xorf(z,ONE());
 assert(z==prod(a,b));
 assert(!represent(vector<V>{a,b,c},prod(a,b),-1).first);
 assert(prod(a,xorf(a,ONE())).zero());
 '''),
 ('exact_guard_factor',r'''
 V a=atom(),b=atom(),c=atom();
 auto p=andf(a,b),q=andf(a,c);assert(factors(p).count(a));
 V s=xorf(p,q);assert(factors(s).count(a));assert(!factors(s).count(b));
 assert(!factors(xorf(p,c)).count(a));assert(factors(ONE()).empty());
 '''),
 ('classical_occupancy',r'''
 V a=atom(),b=atom(true),c=atom(true);assert(!classical(a));assert(classical(b));
 assert(classical(andf(b,c)));assert(!classical(andf(a,b)));
 assert(classical(xorf(a,a)));assert(classical(xorf(b,c)));
 '''),
 ('affine_rank_gaps',r'''
 Constraints a(4,vector<bool>{true,true,false,false});assert(a.rank==2);
 a.toggle(2,0);assert(a.rank==2);a.clear(2);assert(a.rank==1);
 a.reset(2);assert(a.rank==2);assert(a.constant(2)==0);
 a.ccx(0,1,2);assert(a.rank==1);a.ccx(0,1,3);assert(a.rank==0);
 ''')]

def check_control(scan,body,tmp_path):
 cxx=shutil.which('g++')
 if not cxx:raise unittest.SkipTest('g++ unavailable')
 source=(NATIVE/f'axiom_r50_{scan}.cpp').read_text().replace('int main(int argc,char**argv)', 'int scanner_main(int argc,char**argv)')
 p=tmp_path/'control.cpp';p.write_text(source+'\n#include <cassert>\nint main(){'+body+'}\n')
 exe=tmp_path/'control'
 subprocess.run([cxx,'-std=c++17','-O1','-I',str(NATIVE),str(p),'-o',str(exe)],check=True)
 subprocess.run([str(exe)],check=True)

class TestExactScreens(unittest.TestCase):
    def test_controls(self):
        import tempfile
        for scan,body in CONTROLS:
            with self.subTest(scan=scan), tempfile.TemporaryDirectory() as d:
                check_control(scan,body,Path(d))

if __name__=="__main__":unittest.main()
