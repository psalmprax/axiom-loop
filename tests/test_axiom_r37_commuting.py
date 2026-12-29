"""Independent small signed-permutation and hostile certificate controls for R37."""
import importlib.util
import random
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/research'))
from axiom_r37_commuting_splice import splice

def kmb(path, events, n=5):
    cols={i:bytearray() for i in range(1,12)}
    counts=[len(events),0,0,0,0,0,0,0,0]
    for code,qs,bit in events:
        cols[1].append(code); a=(code&48)//16
        if a:
            counts[4-a]+=1
            for col,q in zip({1:(7,),2:(5,6),3:(2,3,4)}[a],qs):
                cols[col]+=struct.pack('<I',q)
        if code&64:cols[8]+=struct.pack('<I',bit)
        if code&128:cols[9]+=struct.pack('<I',bit)
    header=bytearray(104)
    struct.pack_into('<4I9Q',header,16,2,n,2,0,*counts)
    path.write_bytes(header+b''.join(struct.pack('<QQ',i,len(v))+v for i,v in cols.items()))

def action(events, x):
    s=1
    for op,q,_ in events:
        if op in (16,32,48):
            if all(x>>i&1 for i in q):s=-s
        elif op in (17,33,49):
            if all(x>>i&1 for i in q[:-1]):x^=1<<q[-1]
        elif op in (34,50):
            if op==34 or x>>q[0]&1:
                if (x>>q[-2])%2!=(x>>q[-1])%2:x^=(1<<q[-2])|(1<<q[-1])
        else:raise AssertionError(op)
    return x,s

def e(code,*qs):return code,qs,0

class FullProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.base=Path(cls.tmp.name)
        cls.bin=cls.base/'check'
        subprocess.run(['g++','-std=c++17','-O2',str(ROOT/'scripts/native/axiom_r37_commuting_pairs.cpp'),'-o',str(cls.bin)],check=True)

    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def control(self,events,proof=None,valid=True):
        with tempfile.TemporaryDirectory(dir=self.base) as t:
            tmp=Path(t);src=tmp/'in';deletions=tmp/'drop';dst=tmp/'out';p=tmp/'proof'
            kmb(src,events)
            if proof is None:
                subprocess.run([self.bin,'propose',src,p],check=True,capture_output=True)
            else:p.write_text(proof)
            proc=subprocess.run([self.bin,'verify',src,p,deletions],capture_output=True)
            self.assertEqual(proc.returncode==0,valid,proc.stderr)
            if valid:
                rows=deletions.read_text().splitlines();drops={int(row.split()[0]) for row in rows}
                if drops:
                    result=splice(src,dst,deletions)
                    self.assertEqual(result['saved'],len(drops))
                    self.assertEqual(result['candidate_operations'],len(events)-len(drops))
                return drops

    def test_commuting_shared_target_and_swaps(self):
        for events,expected in [
            ([e(33,0,2),e(17,2),e(33,0,2)],{0,2}),
            ([e(34,0,1),e(33,2,3),e(34,1,0)],{0,2}),
            ([e(48,0,1,2),e(16,2),e(48,2,1,0)],{0,2})]:
            self.assertEqual(self.control(events),expected)

    def test_signed_phase_noncommutation(self):
        self.control([e(17,0),e(16,0),e(17,0)],'0 2 17 1 0\n',False)
        self.control([e(33,0,1),e(17,0),e(33,0,1)],'0 2 33 2 0 1\n',False)

    def test_guard_and_measurement(self):
        events=[e(17,0),e(129),e(128+33,2,3),e(80,4),e(1),e(17,0)]
        self.assertEqual(self.control(events),{0,5})
        self.control([e(17,0),e(80,0),e(17,0)],'0 2 17 1 0\n',False)
        self.control([e(129),e(17,0),e(17,0),e(1)],'1 2 17 1 0\n',False)

    def test_corrupt_proofs(self):
        ev=[e(17,0)]*4
        for p in ['0 1 17 1 0\n0 2 17 1 0\n','0 1 17 1 0\n2','0 1 17 1 0 bogus\n','0 1 16 1 0\n','0 5 17 1 0\n','0 1 17 1 1\n']:
            self.control(ev,p,False)

    def test_random_basis_all_states(self):
        rng=random.Random(8781)
        for _ in range(40):
            ops=[16,17,32,33,34,48,49,50]
            gates=[e(op,*rng.sample(range(5),(op&48)//16)) for op in rng.choices(ops,k=20)]
            for j in range(0,15,3):gates.insert(j+1,gates[j])
            drops=self.control(gates)
            kept=[v for i,v in enumerate(gates) if i not in drops]
            for x in range(32):self.assertEqual(action(gates,x),action(kept,x))
