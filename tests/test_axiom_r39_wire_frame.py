"""Independent signed-branch controls for the native global/scoped frame."""
import random
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ACOLS={0:(),1:(7,),2:(5,6),3:(2,3,4)}

def kmb(path,events,n=6):
    cols={i:bytearray() for i in range(1,12)};counts=[len(events),0,0,0,0,0,0,0,0]
    for code,qs,bit,cond in events:
        cols[1].append(code);a=(code&48)//16
        if a:
            counts[4-a]+=1
            for k,q in zip(ACOLS[a],qs,strict=True):cols[k]+=struct.pack("<I",q)
        if code&64:cols[8]+=struct.pack("<I",bit);counts[4]+=1
        if code&128:cols[9]+=struct.pack("<I",cond);counts[5]+=1
    cols[11]+=bytes(8)
    h=bytearray(104);h[:16]=bytes.fromhex("d750c7d5c329d326e3cc6846fcf0fcf8")
    struct.pack_into("<4I9Q",h,16,2,n,2,0,*counts)
    path.write_bytes(h+b"".join(struct.pack("<QQ",i,len(v))+v for i,v in cols.items()))

def decode(path):
    data=path.read_bytes();p=104;cols={}
    while p<len(data):
        k,z=struct.unpack_from("<QQ",data,p);p+=16;cols[k]=data[p:p+z];p+=z
    ix=[0]*12;out=[]
    for o in cols[1]:
        a=(o&48)//16;qs=[]
        for k in ACOLS[a]:qs.append(struct.unpack_from("<I",cols[k],ix[k])[0]);ix[k]+=4
        bit=cond=None
        if o&64:bit=struct.unpack_from("<I",cols[8],ix[8])[0];ix[8]+=4
        if o&128:cond=struct.unpack_from("<I",cols[9],ix[9])[0];ix[9]+=4
        out.append((o,tuple(qs),bit,cond))
    return out,cols

def signed_action(events,x,cl,result_stream):
    # Independent state-list implementation including conditional Kraus branches.
    q=[(x>>j)&1 for j in range(6)];c=list(cl);phase=1;guards=[True];m=0
    for op,qs,bit,cond in events:
        b=op&127;active=guards[-1] and (cond is None or bool(c[cond]))
        if op==129:guards.append(active);continue
        if op==1:guards.pop();continue
        if not active:continue
        if b in (16,32,48):
            if all(q[j] for j in qs):phase=-phase
        elif b in (17,33,49):
            if all(q[j] for j in qs[:-1]):q[qs[-1]]^=1
        elif b in (34,50):
            if b==34 or q[qs[0]]:q[qs[-1]],q[qs[-2]]=q[qs[-2]],q[qs[-1]]
        elif b in (64,65,66):
            c[bit]=0 if b==64 else 1 if b==65 else c[bit]^1
        elif b==80:
            r=result_stream[m];m+=1
            if r and q[qs[0]]:phase=-phase
            q[qs[0]]=0;c[bit]=r
        elif b!=0:raise AssertionError(b)
    if len(guards)!=1:raise AssertionError("guard framing")
    return q,c,phase,m

def e(o,*qs,bit=None,cond=None):return o,qs,bit,cond

class R39Frame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.base=Path(cls.tmp.name)
        cls.compiler=cls.base/"compiler";cls.verifier=cls.base/"verifier"
        for name,dst in [("axiom_r39_wire_frame.cpp",cls.compiler),("axiom_r39_wire_frame_verify.cpp",cls.verifier)]:
            subprocess.run(["g++","-std=c++17","-O2",str(ROOT/"scripts/native"/name),str("-o"),str(dst)],check=True)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def transform(self,t,src,mode):
        p=t/"in";dst=t/"out";kmb(p,src)
        subprocess.run([self.compiler,p,dst,t/"columns",*mode],check=True,capture_output=True)
        subprocess.run([self.verifier,p,dst,*mode],check=True,capture_output=True)
        return dst,decode(dst)[0]
    def test_explicit_nested_measurement_and_swaps(self):
        src=[e(34,0,1),e(34,1,2),e(129,cond=0),e(34,2,3),e(80,4,bit=1),e(129,cond=1),e(34,3,5),e(32,5,0),e(34,3,5),e(1),e(34,2,3),e(1),e(34,1,2),e(34,0,1),e(162,4,5,cond=1)]
        for mode in ([],["scoped"]):
            with tempfile.TemporaryDirectory(dir=self.base) as d:
                _,out=self.transform(Path(d),src,mode)
                for x in range(64):
                    for c in ((0,0),(0,1),(1,0),(1,1)):
                        for outcome in ((0,),(1,)):self.assertEqual(signed_action(src,x,c,outcome),signed_action(out,x,c,outcome))
                self.assertLess(len(out),len(src))
    def test_random_signed_measurement_branches(self):
        rng=random.Random(393939)
        for _ in range(32):
            src=[e(34,*rng.sample(range(6),2)) for j in range(10)]
            src += [e(129,cond=0)]
            for j in range(16):
                op=rng.choice((16,17,32,33,34,48,49,50,80,65,66))
                src.append(e(op,*rng.sample(range(6),(op&48)//16),bit=rng.randrange(2) if op&64 else None))
            src += [e(1),e(80,0,bit=0),e(34,1,2)]
            with tempfile.TemporaryDirectory(dir=self.base) as d:
                _,out=self.transform(Path(d),src,["scoped"])
                outcomes=[rng.randrange(2) for _ in range(32)]
                for x in range(64):
                    for c in ((0,0),(0,1),(1,0),(1,1)):
                        self.assertEqual(signed_action(src,x,c,outcomes),signed_action(out,x,c,outcomes))
    def test_tampered_output_refused(self):
        src=[e(34,0,1),e(33,0,2),e(129,cond=0),e(34,2,4),e(33,4,5),e(1),e(80,0,bit=1)]
        with tempfile.TemporaryDirectory(dir=self.base) as d:
            t=Path(d);dst,out=self.transform(t,src,["scoped"])
            self.assertGreater(len(out),0)
            for i,op in enumerate(out):
                if op[0] in (33,34):break
            old=out[i];out[i]=(old[0],tuple(reversed(old[1])),old[2],old[3])
            # Ensure corruption changes semantics, not just SWAP operand order.
            for j,op in enumerate(out):
                if op[0]==33:
                    out[j]=(33,((op[1][0]+1)%6,op[1][1]),None,None)
                    if out[j][1][0]==out[j][1][1]:out[j]=(33,((op[1][0]+2)%6,op[1][1]),None,None)
                    break
            bad=t/"bad";kmb(bad,out)
            self.assertNotEqual(subprocess.run([self.verifier,t/"in",bad,"scoped"],capture_output=True).returncode,0)
            bad2=t/"bad2";kmb(bad2,out[:-1]);self.assertNotEqual(subprocess.run([self.verifier,t/"in",bad2,"scoped"],capture_output=True).returncode,0)

if __name__=="__main__":unittest.main()
