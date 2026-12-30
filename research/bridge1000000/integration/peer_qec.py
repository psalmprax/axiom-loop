"""Independent finite oracle for root QEC and density integration receipts.
No use of root QEC policy/expectation functions in quantitative verification."""
import json,itertools,ast,hashlib,math,time,sys
from fractions import Fraction as F
from pathlib import Path
D=Path(__file__).parent
YS=((0,0),(0,1),(1,0),(1,1));CMD=(0,1,2,4);STD=(0,4,1,2)
def S(e):
 # syndrome computed as parity of bit pairs, not imported model function
 return ((e&3).bit_count()%2,(e&6).bit_count()%2)
def idx(y):return 2*y[0]+y[1]
def pp(p):
 q=[F(1)]
 for x in p:
  q=[v*(1-x)for v in q]+[v*x for v in q]
 return q
def reports(q):
 # report flip labels ordered (00,01,10,11)
 return [(1-q[0])*(1-q[1]),(1-q[0])*q[1],q[0]*(1-q[1]),q[0]*q[1]]
def probability_cells(ep,fp,r):
 # Independent direct enumeration from latent data pattern, report-flip
 # pattern and recovery-noop versus applied event. Common integer scale.
 den=math.lcm(*(x.denominator for x in ep))*math.lcm(*(x.denominator for x in fp))*r.denominator
 J=[[0]*8 for _ in range(4)]
 for e,z in itertools.product(range(8),range(4)):
  y=(S(e)[0]^(z>>1),S(e)[1]^(z&1));J[idx(y)][e]+=int(ep[e]*fp[z]*den/r.denominator)
 rn,rd=r.numerator,r.denominator
 C={}
 for y in range(4):
  for cmd in CMD:
   rest=logical=0
   for e in range(8):
    w=J[y][e]
    # command0 treated as no gate; split successful and failure otherwise.
    if cmd==0:
     rest+=w*rd*int(e==0);logical+=w*rd*int(e.bit_count()>=2)
    else:
     rest+=w*(rn*int(e==0)+(rd-rn)*int(e==cmd));logical+=w*(rn*int(e.bit_count()>=2)+(rd-rn)*int((e^cmd).bit_count()>=2))
   C[y,cmd]=(rest,logical)
 assert sum(sum(x)for x in J)*r.denominator==den
 return C,den
def value(C,policy,den=None):
 a,b=(sum(C[y,c][k]for y,c in enumerate(policy))for k in range(2))
 return (a,b)if den is None else(F(a,den),F(b,den))
def decode(x):return tuple(x[str(y)]for y in YS)
def digest(path):return hashlib.file_digest(open(path,'rb'),'sha256').hexdigest()
def qec():
 src=D/'qec-receipt.json';receipt=json.load(open(src));wins=0;rest0=rest1=F(0);ideal=0
 for i,row in enumerate(receipt['rows']):
  p=list(map(F,row['physical_bit_flip']));q=list(map(F,row['syndrome_report_flip']));r=F(row['correction_gate_failure'])
  C,den=probability_cells(pp(p),reports(q),r);std=decode(row['baseline']['policy']);opt=decode(row['optimized']['policy']);assert std==STD
  a=value(C,std);b=value(C,opt)
  # Full exhaustive integer-scored policy enumeration, exact tie key.
  feasible=[]
  for cs in itertools.product(CMD,repeat=4):
   x,y=value(C,cs)
   if x>=a[0]and y<=a[1]:feasible.append((x,-y,tuple(-v for v in cs),cs))
  assert max(feasible)[3]==opt
  assert [F(a[0],den),F(a[1],den)]==[F(row['baseline']['restoration']),F(row['baseline']['logical_error'])]
  assert [F(b[0],den),F(b[1],den)]==[F(row['optimized']['restoration']),F(row['optimized']['logical_error'])]
  assert b[0]>=a[0]and b[1]<=a[1]and row['strict_restoration_win']==(b[0]>a[0])and not row['logical_error_regression']
  wins+=b[0]>a[0];rest0+=F(a[0],den);rest1+=F(b[0],den)
  if p[0]==p[1]==p[2]and not any(q)and r==0:assert F(a[1],den)==3*p[0]**2-2*p[0]**3;ideal+=1
 assert wins==receipt['strict_modeled_restoration_improvements'] and rest0/len(receipt['rows'])==F(receipt['baseline_mean_restoration'])and rest1/len(receipt['rows'])==F(receipt['optimized_mean_restoration'])
 return dict(receipt_sha256=digest(src),cases=len(receipt['rows']),policies_enumerated=len(receipt['rows'])*256,strict_restoration_wins=wins,logical_regressions=0,ideal_majority_formula_verified=ideal,all_receipt_values_exact=True)

def robust():
 src=D/'qec-robust-receipt.json';R=json.load(open(src));wins=0;rest0=rest1=F(0);mchecks=0;cross_bad=0;cross_examples=[]
 for i,row in enumerate(R['rows']):
  r=F(row['correction_failure']);ps=[(list(map(F,z['data_error_pattern_probs'])),list(map(F,z['report_flip_pattern_probs'])))for z in row['noise_profiles']]
  models=[probability_cells(e,f,r)for e,f in ps];opt=decode(row['policy']);bas=[value(C,STD,den)for C,den in models];cand=[value(C,opt,den)for C,den in models]
  assert bas==[tuple(map(F,a))for a in row['baseline_vertices']] and cand==[tuple(map(F,a))for a in row['candidate_vertices']]
  feasible=[]
  for c in itertools.product(CMD,repeat=4):
   w=[value(T,c,Z)for T,Z in models]
   if all(a>=b and x<=y for (a,x),(b,y)in zip(w,bas)):
    feasible.append((min(a for a,x in w),sum(a for a,x in w),-max(x for a,x in w),tuple(-z for z in c),c))
  assert max(feasible)[-1]==opt
  va=min(a for a,_ in bas);vb=min(a for a,_ in cand);wins+=vb>va;rest0+=va;rest1+=vb
  assert row['strict_worst_case_restoration_gain']==(vb>va)
  # Convex-hull certificate: metrics fixed-policy linear in JOINT law,
  # recovery probabilities fixed per vertex family. Check independent
  # rational barycentric weights using direct linear combination of cells.
  for weights in [(F(2,7),F(4,7),F(1,7)),(F(1,11),F(5,11),F(5,11)),(F(13,17),F(3,17),F(1,17))]:
   a=[sum(w*x[k]for w,x in zip(weights,bas))for k in range(2)];b=[sum(w*x[k]for w,x in zip(weights,cand))for k in range(2)]
   assert b[0]>=a[0]and b[1]<=a[1];mchecks+=1
  # Outside stated joint convex hull: independently choose a data marginal
  # and readout marginal from different vertices. This is NOT authorized by
  # the theorem, and actual regressions would be informative.
  for j,k in itertools.product(range(3),repeat=2):
   if j==k:continue
   C,den=probability_cells(ps[j][0],ps[k][1],r);a=value(C,STD,den);b=value(C,opt,den)
   if b[0]<a[0]or b[1]>a[1]:
    cross_bad+=1
    if len(cross_examples)<6:cross_examples.append(dict(family=i,data_vertex=j,report_vertex=k,baseline=list(map(str,a)),candidate=list(map(str,b)),scope='outside declared joint-law hull; no contradiction'))
 assert wins==R['strict_worst_case_gains'] and rest0/len(R['rows'])==F(R['baseline_mean_worst_case_restoration'])and rest1/len(R['rows'])==F(R['candidate_mean_worst_case_restoration'])
 return dict(receipt_sha256=digest(src),families=len(R['rows']),policies_enumerated=len(R['rows'])*256,vertices=3*len(R['rows']),fresh_barycentric_checks=mchecks,strict_worst_case_gains=wins,all_receipt_values_exact=True,independently_cross_mixed_marginal_tests=6*len(R['rows']),outside_hull_regressions=cross_bad,outside_hull_examples=cross_examples)

def density():
 # Root builder and exact trace engine are what is being tested; closed
 # form below is independent of root's SymPy gate/embedding oracle.
 import density_model as M
 R=json.load(open(D/'density-receipt.json'));checks=wrong_checks=0;out=[]
 for row in R['rows']:
  p=F(row['probability']);name=row['noise'];s=M.build(M.sp.Rational(p.numerator,p.denominator),name);c=M.certify_trace(s)
  assert M.verify_trace(s,c)and c['spec_sha256']==row['spec_sha256']
  # H,CX,T means (|00>+omega|11>)/sqrt2. Conditional measurement
  # and correction make each block |+> or |-> on q1. Branch weight1/2.
  def block(o,bad):
   w=1-2*p;A=[[F(0)]*4 for _ in range(4)];j=2*o
   if name=='X':
    A[j][j]=F(1,4);A[j+1][j+1]=w*w/4 if bad else F(1,4);A[j][j+1]=A[j+1][j]=w/4
   else:
    t=w*w/4 if bad and o else F(1,4);A[j][j]=A[j+1][j+1]=A[j][j+1]=A[j+1][j]=t
   return A
  def encoded(bad):
   return [[str(v),'0','0','0']for o in (0,1)for u in block(o,bad)for v in u]
  target=encoded(False);assert target==c['output']['values']
  z=M.certify_trace(M.build(M.sp.Rational(p.numerator,p.denominator),name,True));bad=encoded(True);assert z['output']['values']==bad and bad!=target
  tr=sum(block(o,False)[j][j]for o in(0,1)for j in range(4));tb=sum(block(o,True)[j][j]for o in(0,1)for j in range(4));assert tr==1 and tb<1
  checks+=32;wrong_checks+=32;out.append(dict(noise=name,p=str(p),shared_trace=str(tr),incorrect_independent_trace=str(tb),correct_entries=32,wrong_entries=32))
 return dict(receipt_sha256=digest(D/'density-receipt.json'),cases=len(out),all_correct_entries=checks,all_incorrect_model_entries_checked=wrong_checks,incorrect_model_trace_below_one=len(out),rows=out)

def main():
 t=time.time();a=qec();print('qec',a,flush=True);b=robust();print('robust',b,flush=True);c=density();print('density', {k:v for k,v in c.items()if k!='rows'},flush=True)
 (D/'peer-qec.json').write_text(json.dumps(dict(qec=a,robust=b,density=c,seconds=time.time()-t),indent=2)+'\n')
if __name__=='__main__':main()
