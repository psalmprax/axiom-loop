"""Independent 10M all-T-target-H measurement oracle.
No MPS import; derive sequential conditional probabilities analytically.
Compare actual backend raw uint8 transcript bytes and seeded random-bit count.
"""
from pathlib import Path
import hashlib,json,time
from oracle import require
P=Path(__file__).resolve().parent
T=P.parent/'tensor'/'large10m'
MASK=(1<<64)-1
class SplitMix:
 def __init__(self,seed):
    self.state=seed&MASK;self.word=0;self.left=0;self.bits=0;self.words=0
 def bit(self):
    if not self.left:
       self.state=(self.state+0x9e3779b97f4a7c15)&MASK
       z=self.state;z=((z^(z>>30))*0xbf58476d1ce4e5b9)&MASK;z=((z^(z>>27))*0x94d049bb133111eb)&MASK
       self.word=z^(z>>31);self.left=64;self.words+=1
    v=self.word&1;self.word>>=1;self.left-=1;self.bits+=1;return v

def surd_sign(a,b):
 if a==0:return (b>0)-(b<0)
 if b==0:return (a>0)-(a<0)
 if (a>0)==(b>0):return 1 if a>0 else -1
 return ((a*a>2*b*b)-(a*a<2*b*b))*(1 if a>0 else -1)
def biased(rng,s):
 # exact threshold (2+s sqrt2)/4. Rational endpoints of a random
 # dyadic interval; comparisons use integer square sign, not floats.
 prefix=0
 for k in range(1,4097):
    prefix=prefix*2+rng.bit();d=1<<k
    if surd_sign(2*d-4*(prefix+1),s*d)>=0:return 0
    if surd_sign(2*d-4*prefix,s*d)<=0:return 1
 raise ValueError("dyadic comparator cap exceeded")
def analytic(n,seed):
 require(type(n)is int and n>=4 and n%3==1,"unsupported all-target-H chain tail")
 r=SplitMix(seed);out=bytearray(n);biased_count=0;ones=0
 for j in range(n):
    if j%3==0 and j>=3:
       s=1 if out[j-1]==out[j-2]else -1
       b=biased(r,s);biased_count+=1
    else:b=r.bit()
    out[j]=b;ones+=b
 return out,dict(width=n,seed=seed,random_bits=r.bits,random_words=r.words,conditional_nonuniform=biased_count,conditional_uniform=n-biased_count,measurement_ones=ones,sha256=hashlib.sha256(out).hexdigest())
def run():
 n=10_000_000;seed=20261231155123;t0=time.monotonic();out,met=analytic(n,seed)
 a=T/'full-measurement.bin'
 require(a.is_file()and a.stat().st_size==n,"actual 10M tensor transcript unavailable/wrong size")
 h=hashlib.sha256();offset=0
 with a.open('rb') as f:
    while v:=f.read(1<<20):
       require(v==out[offset:offset+len(v)],"actual transcript byte mismatch")
       h.update(v);offset+=len(v)
 require(offset==n and h.hexdigest()==met['sha256'],"actual transcript digest mismatch")
 met.update(passed=True,actual_bytes_verified=n,analytical_seconds=round(time.monotonic()-t0,3),
   scope="actual full 10M raw tensor measurement bytes independently reconstructed; phase target H sites nonadjacent, no terms jointly contain two H sites. Untouched marginals uniform; every H outcome before its unique unseen right neighbor is uniform by sign cancellation; right neighbors have exact conditional threshold (2+(-1)^(H_out+left) sqrt2)/4; future H outcomes integrate to one. No general arbitrary-circuit or statistical physical-noise claim")
 (P/'tensor10m-independent.json').write_text(json.dumps(met,indent=2));print(json.dumps(met),flush=True)
if __name__=="__main__":run()
