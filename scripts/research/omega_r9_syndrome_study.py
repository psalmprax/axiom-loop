"""Validate the legal-syndrome representation independently, without a quantum-width claim."""
import random,json
from scientia_x.omega_syndrome_index import rank_pattern,unrank_pattern,information_bound,space
from apedp_dyn.omega_syndrome_index_certificate import small_syndromes,verify_index
def run():
    r=random.Random(926);m,q,k=4095,4096,35
    for w in (0,1,14,17,34,35):
        for _ in range(128):
            p=tuple(sorted(r.sample(range(m),w)));v=tuple(r.randrange(1,q) for _ in p)
            z=rank_pattern(m,q,k,p,v)
            if unrank_pattern(m,q,k,z)!=(p,v):raise ValueError("round trip")
    N=space(m,q,k)
    for x in (0,1,N-2,N-1):
        if rank_pattern(m,q,k,*unrank_pattern(m,q,k,x))!=x:raise ValueError("endpoint")
    return {"bound":information_bound(m,q,k),"roundtrips":768,"endpoints":4,
            "small_syndromes":small_syndromes(),"small_index":verify_index(7,8,2,rank_pattern,unrank_pattern),
            "interpretation":"Information-space bound for valid Reed-Solomon errors; no resource savings without reversible encoder/decoder and cleanup."}
if __name__=="__main__":print(json.dumps(run(),indent=2))
