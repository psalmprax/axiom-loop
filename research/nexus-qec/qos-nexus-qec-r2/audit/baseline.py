"""Frozen R1 endpoint baseline and probability-unit conversion."""
from pathlib import Path
import hashlib,json,math
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(x,msg):
    if not x:raise ValueError(msg)
def F(x):return Fraction(x['numerator'],x['denominator'])
def fixed_tail(n,t,p,scale):
    a,b=p.numerator,p.denominator
    num=sum(math.comb(n,j)*a**j*(b-a)**(n-j)for j in range(t+1,n+1));den=b**n
    return Fraction((num*scale+den-1)//den,scale)
def main():
    q=ROOT/'qos-nexus-qec';r=q/'rate-bound/output/rate-bound-receipt.json';i=q/'audit/rate-independent.json';a=q/'results/admission.json'
    require(sha(r)=='60087e7d47d051f2bd434d2d884393835df4adaa951499c2bc8287e22cd41967' and sha(i)=='4b6a5372dfb5ddc68f663d081d256b51e84be49647dc0901b193e24b45e82156' and sha(a)=='2a506c14df9ed06680b39e37b753b3b6962f4bdf21c21616034eda68ae7d5d30','frozen R1 pins')
    rr=json.loads(r.read_text());ii=json.loads(i.read_text());aa=json.loads(a.read_text())
    require(rr['passed']is True and ii['passed']is True and aa['passed']is True and ii['producer_receipt_sha256']==sha(r),'R1 admission proof pin')
    prof=next(x for x in rr['profiles']if x['name']==rr['selected_profile']);row=next(x for x in ii['admission_rows']if x['label']==prof['name'])
    q=(1-Fraction(998,1000)**14)/2;N=K=1;D=1;trace=[]
    for tag,l in zip(prof['tags'],prof['levels']):
        c=rr['code_certs'][tag];n,k,t=(c[x]for x in('n','k','t'))
        require(q==F(l['input_marginal_upper']),'baseline recursion input')
        q=fixed_tail(n,t,q,rr['rounding_scale']);require(q==F(l['output_marginal_upper']),'baseline exact tail')
        N*=n;K*=k;D*=2*t+1;trace.append(dict(n=n,k=k,t=t,output_upper=str(q)))
    width=10_000_000;tiles=(width+K-1)//K;physical=tiles*(2*N-K);joint=2*width*q
    require(physical==row['physical']==prof['modeled_data_and_syndrome_qubits']and joint==Fraction(row['joint_upper'])==F(prof['both_basis_target_union_upper']),'baseline result')
    target=Fraction(1,10**8);per_basis=target/(2*width)
    out=dict(passed=True,schema='qos.nexus.qec.r2.audit-baseline.v1',r1_receipt_sha256=sha(r),r1_independent_receipt_sha256=sha(i),r1_admission_sha256=sha(a),old_problem_id=rr['problem_id'],label=prof['name'],old_physical=physical,old_joint_upper=str(joint),old_joint_upper_decimal=f'{float(joint):.17g}',target_joint_upper=str(target),target_percent='0.000001%',target_per_logical_per_basis=str(per_basis),required_bound_reduction_factor=f'{float(joint/target):.17g}',old_proof_layers=trace,old_padding=tiles*K-width,scope='same 13-round independent data and final readout effective parity, ideal destructive separate X/Z endpoint; 1e-8 is dimensionless joint probability, not percentage or per-logical rate')
    (P/'baseline-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':main()
