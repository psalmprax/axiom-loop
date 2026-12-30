"""Independent exact proof all cross-mixed marginal laws lie outside the
declared convex hull of JOINT profile laws. No inference from mere difference."""
import json,itertools
from fractions import Fraction as F
from pathlib import Path
D=Path(__file__).parent
rows=json.load(open(D/'qec-robust-receipt.json'))['rows'];w=[]
for i,row in enumerate(rows):
 p=[(list(map(F,z['data_error_pattern_probs'])),list(map(F,z['report_flip_pattern_probs'])))for z in row['noise_profiles']]
 a=[x-y for x,y in zip(p[1][0],p[0][0])];b=[x-y for x,y in zip(p[2][0],p[0][0])]
 j,k=next((j,k)for j,k in itertools.combinations(range(8),2)if a[j]*b[k]-a[k]*b[j])
 # Distinct report marginals: explicit differing entry each pair.
 diffs=[]
 for u,v in itertools.combinations(range(3),2):
  c=next(c for c in range(4)if p[u][1][c]!=p[v][1][c])
  diffs.append(dict(pair=[u,v],coordinate=c,difference=str(p[u][1][c]-p[v][1][c])))
 w.append(dict(family=i,data_affine_independence_minor=[j,k],determinant=str(a[j]*b[k]-a[k]*b[j]),report_distinct_witnesses=diffs,all_six_crossed_marginals_outside_joint_hull=True))
(D/'peer-hull.json').write_text(json.dumps(dict(families=len(w),outside_joint_hull_cross_products_certified=6*len(w),proof='Data marginals of three vertices are affinely independent; a joint convex mixture with data marginal exactly vertex i must have mixture weights e_i; hence report marginal must be vertex i, distinct from j.',rows=w),indent=2)+'\n')
