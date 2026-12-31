"""Independent proof and exact category-tail audit; no producer code imported."""
from verify_baseline import *
from core import comb,rank,reduce as reduce_row,css,mul,out
from collections import Counter
def affine_roots(d):
    n=d['n'];m=d['m'];t=d['t']
    roots=set(d['bch_root_exponents_covered'])
    expected={i*2**j%n for i in range(1,2*t+1)for j in range(m)}
    req(roots==expected,'actual root set differs')
    hb=rank([int(v,0)for v in d['H']]);pts=d['alpha_powers']
    for e in roots:
        for i in range(m):
            row=sum(((pts[j*e%n]>>i)&1)<<j for j in range(n))
            req(not reduce_row(row,hb),'declared root absent')
    # Lucas in characteristic2: all bit-subsets of an exponent j must be
    # roots or zero. p0=0 after parity extension. Translation preserves entire code.
    cnt=0
    for e in roots:
        s=e
        while True:
            req(s==0 or s in roots,'affine submask closure')
            cnt+=1
            if not s:break
            s=(s-1)&e
    return {'distinct_roots':len(roots),'actual_root_coordinate_rows':len(roots)*m,'submask_closure_checks':cnt}
def misc_factors(d):
    n,t=d['n'],d['t'];minimum=2*t+1
    # Every t+1 accepted error points to one weight d kernel support.
    # For t+2, d or d+1, disjoint corrections only. Translation-invariant
    # parity extension even d+1 gives count A_(d+1)/A_d=(n-d)/(d+1).
    ratio=Fraction(n-minimum,minimum+1)
    first=Fraction(comb(minimum,t+1),comb(n,t+1))
    second=(comb(minimum,t+2)+ratio*comb(minimum+1,t+2))/comb(n,t+2)
    req(first==second,'incidence ratios')
    # Normalized B (degree t) constrained by extra power sum. t15:
    # p33=e2*p31 => coefficient degree14 zero. At most1 completion except
    # XOR-zero S, at most1 extension out of n-t+1; distance packing.
    # t6: p17=(e2^2+e4)p13 => B4*B6=B5^2. Given fixed6 S, quadratic
    # in λ has leading s2+s1². At most2 completions unless all coefficients
    # vanish. For fixed5 subset and extra x, leading zero requires roots
    # of x²+s1*x+(s2+s1²), at most2/(n-t+1). Distance packing.
    singular=Fraction(1 if t==15 else 2,n-t+1)
    nonexceptional=1 if t==15 else 2
    max_exceptional=(n-t)//(t+1)
    factor=(nonexceptional+(max_exceptional-nonexceptional)*singular)*Fraction(t+1,n-t)
    return ratio,factor
def mass_tail(n,t,p,f,scale):
    a,d=p.numerator,p.denominator;b=d-a;den=d**n
    masses=[comb(n,k)*a**k*b**(n-k)for k in range(t+3)]
    total=Fraction(den-sum(masses[:t+1]),den)
    silent=Fraction(den-sum(masses),den)+f*Fraction(sum(masses[t+1:]),den)
    return out(total,scale),out(silent,scale)
def categorical(n,t,total,silent,scale):
    # Independent grouping by number of bad children K; conditional on K,
    # choose silent E ≤ 2t−K. Unlike producer multinomial grouping by E.
    A=(1-total)*scale;B=(total-silent)*scale;C=silent*scale
    req(A.denominator==B.denominator==C.denominator==1,'scaled probabilities')
    a,b,c=int(A),int(B),int(C);w=2*t
    complement=0
    for k in range(w+1):
        good_inside=sum(comb(k,e)*c**e*b**(k-e)for e in range(min(k,w-k)+1))
        complement+=comb(n,k)*good_inside*a**(w-k)
    denominator=scale**n;low=complement*a**(n-w)
    req(0<=low<=denominator,'probability proper')
    return out(Fraction(denominator-low,denominator),scale)
def main():
 d=ROOT/'qos-nexus-qec-r4/erasure';f=d/'bound.json';r=json.loads(f.read_text());base=ROOT/'qos-nexus-qec-r3/block';prev=json.loads((base/'certificate.json').read_text())
 for p,h in r['source_pins'].items():req(sha(base/p)==h,'source pin '+p)
 req(r['r3_lane_sha256']==sha(ROOT/'qos-nexus-qec-r3/lane/normalized-receipt.json'),'R3 lane pin')
 req(r['parent_sha256']==sha(base/'receipt.json'),'R3 parent')
 req(F(prev['p0'])==P,'endpoint probability')
 scale=r['scale'];joint=Fraction(0);rows=[]
 exp=Counter(tuple(c['tag']for c in t['components'])for t in prev['tiles'])
 for c in r['rows']:
    i,o=c['inner'],c['outer'];p=base/(i['tag']+'-matrix.json');g=base/(o['tag']+'-matrix.json')
    im=matrix(p);om=matrix(g);dd=json.loads(p.read_text());dr=json.loads(g.read_text())
    req(all(im[k]==i[k] and om[k]==o[k]for k in ('n','k','t')),'code metadata')
    req(exp[(i['tag'],o['tag'])]==c['multiplicity'],'tile multiplicity')
    # Actual extra root certification and full parent translation closure.
    inner_closure=affine_roots(dd);ratio,fac=misc_factors(dd)
    req((ratio,fac)==(F(c['weight_d1_to_d_count_ratio']),F(c['weight_t1_t2_miscorr_upper'])),'miscorrection exact bound')
    extra=33 if i['t']==15 else 17
    req(extra in dd['bch_root_exponents_covered'],'extra root missing')
    q,s=mass_tail(i['n'],i['t'],P,fac,scale)
    req(q==F(c['inner_any_bad_upper']) and s==F(c['inner_silent_upper']),'category marginals')
    w=categorical(o['n'],o['t'],q,s,scale)
    req(w==F(c['outer_block_bad_upper']),'category total tail')
    v=2*c['multiplicity']*w
    req(v==F(c['both_basis_contribution']),'tile probability')
    req(comb(i['n'],i['t']+1)==c['analytic_weight_t1_subsets'] and comb(i['n'],i['t']+2)==c['analytic_weight_t2_subsets'],'analytic subsets')
    joint+=v
    rows.append(dict(inner=im,outer=om,affine_root_proof=inner_closure,miscorr_upper=fac,weight_count_ratio=ratio,any_bad_upper=q,silent_upper=s,outer_joint_contribution=v))
 req(joint==F(r['joint_upper']) and joint<=TARGET and F(r['target'])==TARGET,'R4 target')
 req(r['allocated_logical']==prev['allocated_logical']and r['logical_target']==N and r['physical_footprint']==prev['physical']==BASELINE,'resource same')
 outv=dict(passed=True,producer_receipt_sha256=sha(f),joint_upper=joint,physical=BASELINE,relative_improvement=F(r['previous_joint_upper'])/joint,rows=rows,scope='Same fixed ideal destructive endpoint. Exact miscorrection probability bound requires observed inner BDD rejection flags (not latent truth). Child cost0/1/2 is dominated by independent categorical probability with P>=1 and P>=2 bounds. Outer correct whenever 2e+s<=2t, contingent on actual erasure decoder implementation. No active circuit/hardware guarantee.')
 (HERE/'erasure-bound-independent.json').write_text(json.dumps(enc(outv),indent=2));print(json.dumps(enc(outv),indent=2))
if __name__=='__main__':main()
