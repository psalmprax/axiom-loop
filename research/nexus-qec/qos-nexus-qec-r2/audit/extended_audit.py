"""Independent APEDP BCH-field/matrix proof and exact endpoint recurrence
for root's frozen selected extended sequence. No optimization search.
"""
from pathlib import Path
import sys,json,hashlib,math
from fractions import Fraction
from baseline import P,ROOT,sha,require,F,fixed_tail
sys.path.insert(0,str(ROOT/'qos-nexus-qec/audit'))
from bch_audit import verify_matrix
def main():
    directory=P.parent/'extended';source=directory/'certificate.json';r=json.loads(source.read_text())
    require(r['input_reference_sha256']=='60087e7d47d051f2bd434d2d884393835df4adaa951499c2bc8287e22cd41967','R1 parent pin')
    p=(1-Fraction(998,1000)**14)/2;require(p==F(r['p0'])and (p.numerator*(1<<64))//p.denominator==r['native_threshold'],'effective data/readout parity')
    scale=r['rounded_scale'];q=p;N=K=D=1;rows=[]
    for c,patterns in zip(r['components'],r['analytic_correctable_patterns_by_component']):
        path=directory/(c['tag']+'-matrix.json');require(sha(path)==c['matrix_sha256'],'matrix artifact hash mismatch')
        z=verify_matrix(path);n,k,t=(z[j]for j in('n','k','t'))
        require([n,k,t,2*t+1]==[c['n'],c['k'],c['t'],c['distance_lower']],'matrix exact identity mismatch')
        require(int(patterns)==sum(math.comb(n,w)for w in range(t+1)),'analytic support count mismatch')
        N*=n;K*=k;D*=2*t+1
        require(N==c['n_product']and K==c['k_product'] and N-K==c['independent_checks'],'component packing mismatch')
        require(q==F(c['input_upper']),'recursive input mismatch')
        q=fixed_tail(n,t,q,scale);require(q==F(c['output_upper']),'independent exact binomial upper tail mismatch')
        rows.append(dict(**z,output_upper=str(q),analytically_covered_correctable_supports=patterns,executed_support_enumeration=0))
    width=r['logical_target'];tiles=(width+K-1)//K;data=tiles*N;anc=tiles*(N-K);physical=data+anc;target=Fraction(1,10**8)
    joint=2*width*q;full=2*tiles*K*q
    require(width==10_000_000 and tiles==r['tiles']and data==r['data']and anc==r['ancillas']and physical==r['physical']and tiles*K==r['allocated_logical']and D==r['distance_lower'],'exact packing')
    require(joint==F(r['joint_upper'])and full==F(r['full_padded_upper'])and joint<=target and full<=target,'exact joint upper mismatch')
    out=dict(passed=True,schema='qos.nexus.qec.r2.audit-extended.v1',producer_receipt_sha256=sha(source),admission_rows=[dict(label='extended_bch_511_511_63',physical=physical,data=data,one_ancilla_per_check=anc,logical_capacity=tiles*K,padding=tiles*K-width,joint_upper=str(joint),joint_upper_rational=r['joint_upper'],joint_upper_decimal=f'{float(joint):.17g}',full_padded_upper=str(full),distance_product_lower=D,below_target=True)],code_proofs=rows,scope='same 13 independent data-noise windows and terminal readout, ideal destructive separate X/Z endpoint; BCH exact designed distance lower (no exact minimum witness), per-lane union without independence assumption among outputs; correctable supports analytically proved, not enumerated; no general live-state/gate fault guarantee')
    (P/'extended-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out['admission_rows']))
if __name__=='__main__':main()
