"""Exact obstruction for unheralded detector-silent logical toggles.
A separate Bernoulli B with rate epsilon toggles one logical bit, independent
of all observed information. For any decoder g(S), error changes from r to
 epsilon + (1-2 epsilon) r. Thus, for epsilon<=1/2, even optimal decoding
 cannot certify below epsilon under this augmented model. This is a model
 limitation, not a measured physical burst rate.
"""
from fractions import Fraction
from pathlib import Path
import json
D=Path(__file__).resolve().parents[1]
def toggled_error(r,epsilon):
 r,epsilon=Fraction(r),Fraction(epsilon)
 if not 0<=r<=1 or not 0<=epsilon<=Fraction(1,2):raise ValueError('domain')
 return epsilon+(1-2*epsilon)*r
def main():
 target=Fraction(1,10**23);scenarios=[]
 for epsilon in (Fraction(1,10**3),Fraction(1,10**6),Fraction(1,10**12),Fraction(1,10**23),Fraction(1,10**24)):
  assert all(toggled_error(Fraction(i,100),epsilon)>=epsilon for i in range(101))
  scenarios.append({'hypothetical_silent_toggle_probability':str(epsilon),'minimum_error':str(epsilon),'compatible_with_target':epsilon<=target,'note':'not sufficient for success, only a necessary condition in this model'})
 result={'campaign_id':json.loads((D/'campaign.json').read_text())['problem_id'],'passed':True,'identity':'Pr(error after toggle) = epsilon + (1-2 epsilon) Pr(error before toggle)','logical_union_floor':'if this is a common mode across the workload, union risk is at least epsilon, not N*epsilon; independence cannot be inferred','conditional_model':'unobserved independent detector-silent logical toggle','target_joint':str(target),'scenarios':scenarios,'exact_checks':505}
 (D/'core/common_mode.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
