"""Count disjoint categorical fault patterns, not fake agent counts.
For each physical location, choose no fault or one alternative. Coefficients
of ∏(1+a_i z) give exact disjoint fault-cardinality partitions. The R4 and
R5 rigorous proofs cover all orders under their named circuit models; this
is not an enumeration and not a claim that each pattern was simulated.
"""
from pathlib import Path
import json,math
D=Path(__file__).resolve().parents[1]
def count(counts,degree=4):
 c=[1]+[0]*degree
 for a,n in sorted((int(k),int(v))for k,v in counts.items()):
  assert a>0 and n>=0
  temp=[math.comb(n,k)*a**k if k<=n else 0 for k in range(degree+1)]
  c=[sum(c[i]*temp[k-i]for i in range(k+1))for k in range(degree+1)]
 return c

def main():
 p=D.parent/'qos-nexus-qec-r4/circuit/two-triangle-x31.json';v=json.loads(p.read_text());a=v['projection']['categorical_location_counts'];c=count(a,5)
 # Independently validate the first two coefficients and a small explicit case.
 assert c[1]==sum(int(k)*v for k,v in a.items())==v['projection']['total_alternatives']
 assert c[2]==(c[1]**2-sum(int(k)**2*v for k,v in a.items()))//2
 assert count({'1':2,'3':1},3)==[1,5,7,3]
 out={'campaign_id':json.loads((D/'campaign.json').read_text())['problem_id'],'prior_circuit_sha256':v['r1_circuit_sha256'],'categorical_location_counts':a,'exact_distinct_patterns_by_number_of_faulty_locations':{str(i):str(x)for i,x in enumerate(c)},'actual_enumerated_full_fault_patterns':0,'scope':'analytical exact disjoint cardinalities; original rigorous circuit proof covers all orders, not distinct simulations or agents','specialists':6,'coordinators':1}
 (D/'core/coverage.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
