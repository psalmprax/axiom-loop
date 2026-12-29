"""Dependency-light fixture and tamper controls for the native LCX rewriter."""
import itertools,random,struct,subprocess,tempfile
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
MAGIC=bytes.fromhex('d750c7d5c329d326e3cc9f6834f2b8bf')


def kmb(path,events,nq=6,nb=2):
    col={k:bytearray() for k in range(1,12)}
    def u32(k,x):col[k]+=struct.pack('<I',x)
    for op,q,bit,cond in events:
        col[1].append(op);n=(op&48)//16
        for k,v in zip({0:(),1:(7,),2:(5,6),3:(2,3,4)}[n],q,strict=True):u32(k,v)
        if op&64:u32(8,bit)
        if op&128:u32(9,cond)
    col[11]+=bytes(8)
    counts=(len(events),len(col[2])//4,len(col[5])//4,len(col[7])//4,len(col[8])//4,len(col[9])//4,0,0,0)
    with path.open('wb') as f:
        f.write(struct.pack('<16s4I9Q',MAGIC,2,nq,nb,0,*counts))
        for k,v in col.items():f.write(struct.pack('<QQ',k,len(v)));f.write(v)


def cx(a,b):return (33,(a,b),0,0)
def delta(path,windows):
    with path.open('wb') as f:
        f.write(struct.pack('<4sQ',b'LCX1',len(windows)))
        for s,e,g in windows:
            f.write(struct.pack('<QQQ',s,e,len(g)))
            for a,b in g:f.write(struct.pack('<II',a,b))


def read_delta(path):
    raw=path.read_bytes();m,n=struct.unpack_from('<4sQ',raw);assert m==b'LCX1';off=12
    result=[]
    for _ in range(n):
        s,e,c=struct.unpack_from('<QQQ',raw,off);off+=24
        g=[struct.unpack_from('<II',raw,off+8*i) for i in range(c)];off+=8*c
        result.append((s,e,g))
    assert off==len(raw);return result


def evaluate(g,x):
    for a,b in g:
        if (x>>a)&1:x^=1<<b
    return x


class TestLCX(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.d=Path(cls.tmp.name);cls.bin=cls.d/'native'
        subprocess.run(['g++','-O2','-std=c++17',str(ROOT/'scripts/native/axiom_r39plus_linear.cpp'),'-o',str(cls.bin)],check=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def native(self,*args,ok=True):
        r=subprocess.run([self.bin,*map(str,args)],capture_output=True,text=True)
        self.assertEqual(r.returncode==0,ok,r.stderr);return r
    def test_exact_and_tamper(self):
        p=self.d/'guarded.kmb';f=self.d/'guarded.lcx';o=self.d/'guarded.tsv'
        kmb(p,[(129,(),0,0),cx(0,1),cx(1,2),cx(0,1),(1,(),0,0),(80,(2,),1,0)])
        good=[(1,4,[(1,2),(0,2)])];delta(f,good);self.native('verify',p,f,o)
        self.assertEqual(o.read_text().strip(),'1\t4\t0\t2')
        # Wrong linear map, non-CX/guard crossing, or illegal self-CX.
        for bad in [[(1,4,[(0,1),(0,2)])],[(0,4,[(1,2),(0,2)])],[(1,5,[(1,2),(0,2)])],[(1,4,[(0,0)])],[(1,4,[(1,2),(0,2),(0,1)])]]:
            delta(f,bad);self.native('verify',p,f,o,ok=False)
        # An explicitly conditioned CX (opcode161), even in same enclosing frame,
        # cannot be treated as ordinary CX without a separate proof.
        p2=self.d/'explicit.kmb';kmb(p2,[cx(0,1),(161,(1,2),0,0),cx(0,1)])
        delta(f,[(0,3,[(1,2),(0,2)])]);self.native('verify',p2,f,o,ok=False)
    def test_random_basis(self):
        rng=random.Random(193);events=[];N=80
        for _ in range(N):
            g=[tuple(rng.sample(range(6),2)) for _ in range(rng.randrange(4,25))]
            # Include inverse, causing a proved empty map in some runs.
            if rng.randrange(3)==0:g+=g[::-1]
            events += [cx(a,b) for a,b in g]+[(17,(0,),0,0)]
        p=self.d/'random.kmb';f=self.d/'random.lcx';o=self.d/'random.tsv';kmb(p,events)
        self.native('propose',p,f,2);self.native('verify',p,f,o)
        windows=read_delta(f);self.assertGreater(len(windows),N//3)
        for s,e,g in windows:
            original=[q for op,q,_,_ in events[s:e] if op==33]
            self.assertLess(len(g),len(original))
            for x in range(64):self.assertEqual(evaluate(original,x),evaluate(g,x))
        # Filtering must return a subset verified by the independent replay.
        safe=self.d/'random-safe.lcx';self.native('depth-filter',p,f,safe)
        self.native('verify',p,safe,o)
        self.assertTrue(all(w in windows for w in read_delta(safe)))

if __name__=='__main__':unittest.main()
