"""Independent exact rank/unrank of distinct-location triple Pauli faults.
Analytical partition only; neither shard nor fault domain is enumerated.
"""
from pathlib import Path
from bisect import bisect_right
from fractions import Fraction
import hashlib,json,random,sys,argparse
HERE=Path(__file__).parent;ROOT=HERE.parents[1]
S=10_000_000_000_000
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,msg):
    if not v:raise ValueError(msg)
class TripleDomain:
    def __init__(self,groups):
        req(type(groups)is list and groups and all(type(a)is int and type(n)is int and a>0 and n>=0 for a,n in groups),'positive alternative counts')
        self.groups=groups;self.starts=[0]
        for a,n in groups:self.starts.append(self.starts[-1]+n)
        self.n=self.starts[-1]
        self.total=self.e(0,3)
    def domain(self,i):
        req(type(i)is int and 0<=i<self.n,'location index')
        return self.groups[bisect_right(self.starts,i)-1][0]
    def e(self,i,k):
        req(type(i)is int and 0<=i<=self.n and k in (1,2,3),'suffix')
        p=[0,0,0]
        for j,(a,n)in enumerate(self.groups):
            z=max(0,self.starts[j+1]-max(i,self.starts[j]))
            for t in (1,2,3):p[t-1]+=z*a**t
        if k==1:return p[0]
        if k==2:return (p[0]**2-p[1])//2
        return (p[0]**3-3*p[0]*p[1]+2*p[2])//6
    def rank(self,pattern):
        req(type(pattern)in (list,tuple)and len(pattern)==3,'triple')
        (i,a),(j,b),(k,c)=pattern
        req(all(type(v)is int for v in (i,a,j,b,k,c))and 0<=i<j<k<self.n,'distinct sorted locations')
        req(0<=a<self.domain(i)and 0<=b<self.domain(j)and 0<=c<self.domain(k),'local alternatives')
        return (self.e(0,3)-self.e(i,3))+a*self.e(i+1,2)+(self.e(i+1,2)-self.e(j,2))+b*self.e(j+1,1)+(self.e(j+1,1)-self.e(k,1))+c
    def unrank(self,r):
        req(type(r)is int and 0<=r<self.total,'rank domain')
        out=[];start=0
        for k in (3,2,1):
            init=self.e(start,k);lo=start;hi=self.n
            # Cumulative ranks before each candidate location.
            while lo+1<hi:
                m=(lo+hi)//2
                if init-self.e(m,k)<=r:lo=m
                else:hi=m
            i=lo;rem=r-(init-self.e(i,k));suffix=self.e(i+1,k-1)if k>1 else 1
            alt,r=divmod(rem,suffix);req(0<=alt<self.domain(i),'rank block')
            out.append((i,alt));start=i+1
        req(r==0,'rank residue');return tuple(out)
    def interval(self,index,shards=S):
        req(type(shards)is int and 0<shards<=self.total,'shard count')
        req(type(index)is int and 0<=index<shards,'shard index')
        return index*self.total//shards,(index+1)*self.total//shards
    def owner(self,r,shards=S):
        req(type(r)is int and 0<=r<self.total,'rank')
        req(type(shards)is int and 0<shards<=self.total,'shard count')
        # Find interval i with floor(iN/S)<=r<floor((i+1)N/S).
        return ((r+1)*shards-1)//self.total
def actual_locations():
    # Bind abstract category-group order to actual flattened physical location
    # list. Stream hash: no materialization of fault patterns.
    sys.path.insert(0,str(ROOT/'qos-nexus-qec-r5/audit'))
    from model import construct
    c,counts=construct('x',31);h=hashlib.sha256();groups={1:0,3:0,15:0}
    matching={'X_ERROR':1,'Z_ERROR':1,'DEPOLARIZE1':3,'DEPOLARIZE2':15}
    for domain in (1,3,15):
      for i,op in enumerate(c):
        if matching.get(op.name)!=domain:continue
        targets=[x.value for x in op.targets_copy()];width=2 if domain==15 else 1
        for j in range(0,len(targets),width):
          # alternatives: domain1 declared Pauli; domain3 X,Z,Y; domain15
          # lex Cartesian ordering I,X,Z,Y on two qubits except II.
          rec=(domain,groups[domain],i,j,op.name,targets[j:j+width])
          h.update((json.dumps(rec,separators=(',',':'))+'\n').encode());groups[domain]+=1
    return hashlib.sha256(str(c).encode()).hexdigest(),groups,h.hexdigest()
def main():
    p=ROOT/'qos-nexus-qec-r5/core/coverage.json';r=json.loads(p.read_text())
    csha,counts,location_hash=actual_locations()
    req(csha==r['prior_circuit_sha256'] and {str(k):v for k,v in counts.items()}==r['categorical_location_counts'],'actual fault model pins')
    domain=TripleDomain(sorted(counts.items()));N=domain.total
    req(N==int(r['exact_distinct_patterns_by_number_of_faulty_locations']['3']),'exact cardinality')
    rng=random.Random(2027010607);q,rem=divmod(N,S);checks=[];seen=set()
    # Deterministic edge and fresh random shard boundaries; proof for all
    # intervals is analytic floor monotonicity and telescoping, not sampling.
    shards={0,1,S//2,S-2,S-1}|{rng.randrange(S)for _ in range(1000)}
    for sh in sorted(shards):
      a,b=domain.interval(sh);req(b-a in (q,q+1)and domain.owner(a)==domain.owner(b-1)==sh,'partition range')
      if sh+1<S:req(b==domain.interval(sh+1)[0],'adjacency')
      for i in {a,b-1,rng.randrange(a,b)}:
        pattern=domain.unrank(i);req(domain.rank(pattern)==i,'rank inverse');seen.add(i)
    for _ in range(2000):
      rnk=rng.randrange(N);pattern=domain.unrank(rnk);req(domain.rank(pattern)==rnk,'rank inverse')
      sh=domain.owner(rnk);a,b=domain.interval(sh);req(a<=rnk<b,'owner');seen.add(rnk)
    out=dict(passed=True,source_coverage_sha256=sha(p),prior_circuit_sha256=csha,actual_ordered_location_stream_sha256=location_hash,locations=sum(counts.values()),categories={str(k):v for k,v in counts.items()},distinct_triple_fault_patterns=str(N),virtual_shards=S,min_shard_patterns=q,max_shard_patterns=q+1,shards_of_max_size=rem,shards_of_min_size=S-rem,checked_shard_intervals=len(shards),actual_rank_inverse_controls=len(seen),actual_full_fault_pattern_simulations=0,proof='N=e3(a_i)=(p1^3−3p1*p2+2p3)/6. Ordered triple rank/unrank bijective by nested disjoint prefix blocks. I_i=[floor(iN/S),floor((i+1)N/S)); adjacent exactly, first0 lastN, all widths floor/ceil(N/S), owner floor(((r+1)S−1)/N). Every triple selects exactly three distinct physical categorical locations, one Pauli alternative each. No enumeration all patterns/shards and no virtual shard claimed executed.',scope='Actual prior X d31 independent categorical Pauli fault domain; partition rank space only. Distinct from six actual agents or simulated patterns; no additional reliability proof.')
    (HERE/'shards-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':main()
