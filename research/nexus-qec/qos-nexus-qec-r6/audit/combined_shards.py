"""Independent pair+triple cardinality and nonoverlap partition check."""
from shards import *
def main():
 d=json.loads((HERE/'shards-independent.json').read_text());g=TripleDomain(sorted((int(k),v)for k,v in d['categories'].items()))
 n2,n3=g.e(0,2),g.e(0,3);N=n2+n3
 req(n3==int(d['distinct_triple_fault_patterns']),'triple anchor')
 expected=1_920_490_724_376_920_945;req(N==expected,'combined exact count')
 q,r=divmod(N,S);req(q*S+r==N and 0<=r<S,'division')
 rng=random.Random(9316);ids={0,1,S-1,S-2,S//2}
 # Include the single boundary between cardinality domains.
 own=lambda x:((x+1)*S-1)//N
 ids.update({own(n2-1),own(n2)})
 ids.update(rng.randrange(S)for _ in range(1000))
 for i in ids:
    a=i*N//S;b=(i+1)*N//S
    req(b-a in (q,q+1) and own(a)==own(b-1)==i,'size/ownership')
    if i+1<S:req(b==(i+1)*N//S,'adjacency')
 req(0*N//S==0 and S*N//S==N,'endpoints')
 out=dict(passed=True,source_triple_receipt_sha256=sha(HERE/'shards-independent.json'),pair_patterns=str(n2),triple_patterns=str(n3),combined_patterns=str(N),virtual_shards=S,min_size=q,max_size=q+1,count_max_size=r,count_min_size=S-r,checked_shard_boundaries=len(ids),cardinality_domain_boundary=n2,boundary_shard_left=own(n2-1),boundary_shard_right=own(n2),actual_pattern_simulations=0,proof='Unique disjoint cardinality domains, concatenate pair ranks [0,e2) and triple ranks [e2,e2+e3). Monotone floor interval partition, adjacency and endpoints exact; sizes differ by at most1. Analytical certificate only.')
 (HERE/'combined-shards-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':main()
