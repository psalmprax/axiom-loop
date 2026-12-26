"""Independent small fixtures for global clean borrow and geometric rematerialization."""
import struct, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/research'))
from omega_global_borrow import plan,verify,coverage
from omega_global_geometry_splice import load_rows,select,compile_file

def kmb(path):
    # q0 and q1 are registered. q0 is reset. A parity in q2 may be
    # deferred until q1 has changed and returned, proving more than SSA stability.
    gates=[(80,[0]),(33,[1,2]),(17,[1]),(17,[1]),(32,[2,0]),(33,[1,2]),(17,[0])]
    cols={k:bytearray() for k in range(1,12)}
    for op,q in gates:
        cols[1].append(op)
        for k,v in zip({0:[],1:[7],2:[5,6],3:[2,3,4]}[len(q)],q): cols[k].extend(struct.pack('<I',v))
        if (op&127)&64:cols[8].extend(struct.pack('<I',0))
        if op&128:cols[9].extend(struct.pack('<I',0))
    reg=struct.pack('<II',1,2)+b'a'+struct.pack('<II',0x80000000,0x80000001)
    h=bytes(16)+struct.pack('<4I9Q',2,3,1,1,len(gates),0,len(cols[5])//4,len(cols[7])//4,len(cols[8])//4,len(cols[9])//4,0,0,0)
    path.write_bytes(h+struct.pack('<QQ',0,len(reg))+reg+b''.join(struct.pack('<QQ',k,len(v))+v for k,v in cols.items()))

class TestGlobal(unittest.TestCase):
    def test_borrow(self):
        scratch=[(7,1,5,'ZERO'),(8,2,6,'HMR'),(9,7,9,'END')];gaps=[(1,0,5),(2,2,9)]
        chosen,rest=plan(scratch,gaps);self.assertEqual(verify(scratch,gaps,chosen,rest),2)
        self.assertEqual(coverage(scratch,gaps,chosen)['planned_peak'],1)
        self.assertEqual(rest,[(9,7,9,'END')])
        with self.assertRaises(ValueError):verify(scratch,gaps,chosen+[(9,7,9,'END',2,2,9)],[])
    def test_no_double_borrow(self):
        scratch=[(7,1,5,'ZERO'),(8,2,6,'ZERO')];gaps=[(1,0,7)];chosen,rest=plan(scratch,gaps)
        self.assertEqual(len(chosen),1);self.assertEqual(verify(scratch,gaps,chosen,rest),1)
        with self.assertRaises(ValueError):verify(scratch,gaps,[(7,1,5,'ZERO',1,0,7),(8,2,6,'ZERO',1,0,7)],[])
    def test_no_virtual_witness_overlap(self):
        rows=[(2,1,10,5,(3,),(1,)),(3,2,11,7,(1,),(2,))];self.assertEqual(len(select(rows,4)),1)
    def test_native_signed_replay(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);src=d/'src.kmb';kmb(src)
            for name in ('idle','rank','replay'):
                subprocess.run(['g++','-O2','-std=c++17','-I',str(ROOT.parent/'science/apedp_dyn'),str(ROOT/'scripts/native'/f'omega_global_{name}.cpp'),'-o',str(d/name)],check=True)
            subprocess.run(['g++','-O2','-std=c++17','-I',str(ROOT.parent/'science/apedp_dyn'),str(ROOT/'scripts/native'/'omega_lazy_geometry.cpp'),'-o',str(d/'geometry')],check=True)
            lif=d/'life';noop=d/'noop';idle=d/'gaps';subprocess.run([d/'idle',src,lif,noop,idle],check=True,capture_output=True)
            self.assertEqual(lif.read_text(),'2\t1\t6\tZERO\n');self.assertIn('0\t1\t4\n',idle.read_text())
            pts=d/'points';pts.write_text('1\n3\n4\n');r=subprocess.run([d/'rank',src,pts],check=True,capture_output=True,text=True)
            self.assertIn('4\t1\t1\t0',r.stdout)
            proof=d/'proof';r=subprocess.run([d/'geometry',src,lif],check=True,capture_output=True,text=True);proof.write_text(r.stdout)
            rows=load_rows(proof,3);self.assertEqual(rows,[(2,1,6,4,(1,),(1,))]);dst=d/'dst.kmb';compile_file(src,dst,rows)
            for p,out in ((src,d/'old'),(dst,d/'new')):subprocess.run([d/'replay',p,'123',out],check=True,capture_output=True)
            self.assertEqual((d/'old').read_bytes(),(d/'new').read_bytes())
            # Wrong source-prefix list must fail independently of its claimed witness.
            with self.assertRaises(ValueError):compile_file(src,d/'bad',[(2,1,6,4,(1,),(2,))])
if __name__=='__main__':unittest.main()
