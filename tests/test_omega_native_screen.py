"""Small positive/negative controls for the native source screens."""
import struct,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def fixture(path,gates):
    sec={k:bytearray() for k in range(1,12)}
    for op,q in gates:
        sec[1].append(op)
        for k,v in zip({1:[7],2:[5,6],3:[2,3,4]}[len(q)],q):
            sec[k].extend(struct.pack('<I',v))
    name=b'a'; reg=struct.pack('<II',len(name),3)+name+struct.pack('<III',*(0x80000000+i for i in range(3)))
    h=bytes(16)+struct.pack('<4I9Q',2,6,0,1,len(gates),len(sec[2])//4,len(sec[5])//4,len(sec[7])//4,0,0,0,0,0)
    path.write_bytes(h+struct.pack('<QQ',0,len(reg))+reg+b''.join(struct.pack('<QQ',k,len(v))+v for k,v in sec.items()))
class NativeScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.d=Path(cls.tmp.name)
        sources=(ROOT/'scripts/native/omega_affine_fusion.cpp',ROOT.parent/'science/apedp_dyn/omega_exact_arity.cpp')
        cls.bins=[]
        for i,s in enumerate(sources):
            b=cls.d/str(i);subprocess.run(['g++','-std=c++17','-O2',str(s),'-o',str(b)],check=True);cls.bins.append(b)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_affine_conjugate(self):
        p=self.d/'fusion.kmb';o=self.d/'fusion.tsv'
        fixture(p,[(49,[0,1,2]),(33,[0,1]),(49,[0,1,3])])
        subprocess.run([self.bins[0],p,o],check=True,capture_output=True)
        a=o.read_text().split();self.assertEqual(a[:5],['0','3','0','1','3'])
    def test_negative_fusion(self):
        p=self.d/'negative.kmb';o=self.d/'negative.tsv'
        fixture(p,[(49,[0,1,2]),(49,[0,2,3])])
        subprocess.run([self.bins[0],p,o],check=True,capture_output=True)
        self.assertEqual(o.read_text(),'')
    def test_arity(self):
        p=self.d/'arity.kmb'
        fixture(p,[(17,[3]),(49,[0,3,4]),(48,[0,1,3]),(49,[0,1,5])])
        r=subprocess.run([self.bins[1],p],check=True,capture_output=True,text=True)
        self.assertEqual(r.stdout.splitlines(),['1 33 0 4','2 32 0 1'])
if __name__=='__main__':unittest.main()
