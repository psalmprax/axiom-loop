"""Positive fixture for unconditional versus guarded HMR lifetime boundaries."""
import struct,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def fixture(path):
    sec={k:bytearray() for k in range(1,12)}
    # q0 is registered; q1/q2 are scratch. Guarded HMR on q1 must
    # not release its lifetime; unguarded HMR on q2 can release it.
    gates=[(17,[1]),(17,[2]),(80,[2]),(129,[]),(80,[1]),(1,[]),(33,[0,1]),(80,[1])]
    for op,q in gates:
        sec[1].append(op)
        if q:
            for k,v in zip({1:[7],2:[5,6],3:[2,3,4]}[len(q)],q):sec[k].extend(struct.pack('<I',v))
        if (op&127)&64:sec[8].extend(struct.pack('<I',0))
        if op&128:sec[9].extend(struct.pack('<I',0))
    name=b'a';reg=struct.pack('<II',1,1)+name+struct.pack('<I',0x80000000)
    h=bytes(16)+struct.pack('<4I9Q',2,3,1,1,len(gates),0,len(sec[5])//4,len(sec[7])//4,len(sec[8])//4,len(sec[9])//4,0,0,0)
    path.write_bytes(h+struct.pack('<QQ',0,len(reg))+reg+b''.join(struct.pack('<QQ',k,len(v))+v for k,v in sec.items()))
class Native(unittest.TestCase):
    def test_guarded_reset(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);b=d/'scan';p=d/'fixture.kmb';o=d/'out.tsv';fixture(p)
            subprocess.run(['g++','-std=c++17','-O2',str(ROOT/'scripts/native/omega_scratch_lifetimes.cpp'),'-o',str(b)],check=True)
            r=subprocess.run([b,p,o],check=True,capture_output=True,text=True)
            self.assertEqual(o.read_text().splitlines(),['2\t1\t3\tHMR','1\t0\t8\tHMR'])
            self.assertIn('guarded_resets=1',r.stderr)
if __name__=="__main__":unittest.main()
