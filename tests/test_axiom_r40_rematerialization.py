import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts/research"))
from axiom_r40_emit_rematerialized import read_proofs
from axiom_r40_unified_idle import combine
from test_axiom_r39_wire_frame import kmb, e, signed_action

def registered_kmb(path,events):
    kmb(path,events);data=bytearray(path.read_bytes());struct.pack_into("<I",data,28,1)
    body=struct.pack("<II",1,4)+b"R"+struct.pack("<4I",*[0x80000000+i for i in range(4)])
    path.write_bytes(data[:104]+struct.pack("<QQ",0,len(body))+body+data[104:])

class R40(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.base=Path(cls.temp.name)
        cls.replay=cls.base/"row";cls.gap=cls.base/"gap"
        for name,dst in (("axiom_r40_affine_replay.cpp",cls.replay),("axiom_r40_rematerialization_replay.cpp",cls.gap)):
            subprocess.run(["g++","-std=c++17","-O2",str(ROOT/"scripts/native"/name),"-o",str(dst)],check=True)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def test_signed_gap_and_independent_native_equation(self):
        src=[e(33,0,4),e(33,1,0),e(80,2,bit=0),e(16,3),e(33,1,0),e(33,4,5)]
        new=src[:1]+[e(33,0,4)]+src[1:5]+[e(33,0,4)]+src[5:]
        with tempfile.TemporaryDirectory(dir=self.base) as d:
            t=Path(d);a=t/"a";b=t/"b";registered_kmb(a,src);registered_kmb(b,new)
            proof=t/"proof";proof.write_text("1 4 2 0 4\n5 4 2 0 4\n")
            self.assertEqual(subprocess.run([self.replay,a,proof],capture_output=True).returncode,0)
            plan=t/"plan";plan.write_text("0 4 1 5 1 0 1 0\n")
            self.assertEqual(subprocess.run([self.gap,a,b,plan],capture_output=True).returncode,0)
            for x in range(16):
                for cl in ((0,0),(0,1),(1,0),(1,1)):
                    for m in ((0,),(1,)):self.assertEqual(signed_action(src,x,cl,m),signed_action(new,x,cl,m))
            proof.write_text("1 4 2 1 4\n5 4 2 0 4\n")
            self.assertNotEqual(subprocess.run([self.replay,a,proof],capture_output=True).returncode,0)
            bad=t/"bad";registered_kmb(bad,new[:-1]);self.assertNotEqual(subprocess.run([self.gap,a,bad,plan],capture_output=True).returncode,0)
    def test_proof_binding_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p=[Path(d)/str(i) for i in range(4)]
            for f,s in zip(p,["4 2 2 1 2\n","4 2 1 2\n","5 4 2 0 2 1 2\n","P 4 5 2 1 1\n"]):f.write_text(s)
            r=read_proofs(*p)
            self.assertEqual(r["row"][4,2],frozenset({1,2}))
            self.assertEqual(r["symbolic"][5,2],frozenset({1,2}))
            p[1].write_text("4 2 1 3\n")
            with self.assertRaises(ValueError):read_proofs(*p)
    def test_union_capacity(self):
        L=[(2,1,8,"HMR"),(3,3,7,"ZERO")];F=[(0,4,5)]
        A=[(1,3,4),(1,5,7)]
        M,z,occ=combine(L,F,A,width=4,fixed=2,n=9)
        self.assertEqual(z,[])
        self.assertLessEqual(max(occ),3)
        _,z0,o0=combine(L,F,[],width=4,fixed=2,n=9)
        self.assertEqual(z0,[[3,4],[5,7]]);self.assertEqual(max(o0),4)
if __name__=="__main__":unittest.main()
