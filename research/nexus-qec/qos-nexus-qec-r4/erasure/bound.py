"""Rigorous errors-and-erasures upper bound for fixed R3 heterogeneous profile."""
import hashlib,json,math,collections
from pathlib import Path
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[2];BASE=ROOT/'qos-nexus-qec-r3/block';OUT=Path(__file__).parent
PINS={'decode.cpp':'7b6d38477571d0222f67fa9f56256cc9dd8c4802cf4a3a7a8b5b281a66fc24d8',
'certificate.json':'f76cc488df575f2c4ef8e35e9765535cbbde3f8859a972f96d9a813d989c65c1','receipt.json':'698ea11505392a1d1a0e9db125233ce353de20b5c32328fef9334c5bb517b0e4',
'n127-t6-matrix.json':'76e09407210f30b75a787de980667e73860fc77dbe4f868d03bc1c0ef8131a8a','n511-t15-matrix.json':'3230b43406fb7986bbae791e48ebfb6d5e23a8304dd76b38a0c30cd4bac2803a',
'n2047-t31-matrix.json':'b34b9d3f759d62de1f171b0da7632b6a26bb00e8f7ebbeae15c7eb1a4a60511b','n2047-t29-matrix.json':'1db11da4ac876f7b18322afe0012f662449a01fc453c16819e1383debc57c50a',
'n127-t6-decoder.txt':'98534742f1ad7782285defcfb11f8f9786d615184aac917c0fcf3ced47e88b2c','n511-t15-decoder.txt':'e86156cfc5125312cc40b19cdf337bb69cc4c5071933cc466bcb72bdebe6c1ba',
'n2047-t31-decoder.txt':'21d9b0cdc48e3a6d445b0e4a292c4cb9b96778f6125cdac04476a0c8a68e6457','n2047-t29-decoder.txt':'d76f6af9d6ed7b2fcecd90d406177213bea2a3f3df9781351189a485f982bb77'}
LANE=ROOT/'qos-nexus-qec-r3/lane/normalized-receipt.json';LANE_SHA='40b0d8fdb683890c2b3bc675a50dfd4325031fad81f92c6d31c1a4ccb28ee780'
S=10**50
CAMPAIGN='b1f6415c6dd91f52c1754d85baa402defb389dda36a4a821666e0aac3bc8b19d'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def frac(v):return F(v['numerator'],v['denominator'])
def rat(x):return {'numerator':x.numerator,'denominator':x.denominator}
def ceil(q):return (q.numerator*S+q.denominator-1)//q.denominator
def root_verify(tag,required):
    m=json.loads((BASE/(tag+'-matrix.json')).read_text());n,t=m['n'],m['t'];H=[int(v,16) for v in m['H']]
    piv={}
    def reduce(v):
        while v and (idx:=v.bit_length()-1) in piv:v^=piv[idx]
        return v
    for v in H:
        r=reduce(v)
        if r:piv[r.bit_length()-1]=r
    if len(piv)!=m['rank_H']:raise ValueError('bad rank')
    exp=m['alpha_powers'];x=1;given=[]
    for i in range(n):
        given.append(x);x<<=1
        if x>>m['m']:x^=m['primitive_polynomial']
    if given!=exp or x!=1 or len(set(exp))!=n:raise ValueError('field chart')
    for j in required:
        for bit in range(m['m']):
            row=sum(((exp[i*j%n]>>bit)&1)<<i for i in range(n))
            if reduce(row):raise ValueError('missing BCH root')
    return {'tag':tag,'n':n,'t':t,'k':m['k'],'roots_checked':required,'field_nonzero':n}
def prior_factors(n,t):
    # Translation-invariant parity extension: each weight2t+2 extended
    # support includes zero in fraction (2t+2)/(n+1), giving A_{2t+2}
    # = (n-2t-1)/(2t+2) A_{2t+1}. Leading and next-weight miscorr
    # probabilities identical by binomial ratio.
    d=2*t+1;ratio=F(n-d,d+1)
    first=F(math.comb(d,t+1),math.comb(n,t+1))
    second=(math.comb(d,t+2)+ratio*math.comb(d+1,t+2))/math.comb(n,t+2)
    if first!=second:raise ValueError('next-weight identity')
    return ratio
def probs(n,t,p,f):
    a,d=p.numerator,p.denominator;D=d**n
    masses=[math.comb(n,w)*a**w*(d-a)**(n-w) for w in range(t+3)]
    total=F(D-sum(masses[:t+1]),D)
    leading=F(masses[t+1]+masses[t+2],D);upper_silent=total-leading+f*leading
    return ceil(total),ceil(upper_silent)
def outer_tail(n,t,total,silent):
    # Dominating independent cost variable 0/1/2:
    # P(X>=1)<=total/S, P(X>=2)<=silent/S. Choose exact category probs.
    if not 0<=silent<=total<=S:raise ValueError('bad cost tail')
    a=S-total;b=total-silent;c=silent;w=2*t
    # exact complement factored by a^(n-w), avoids big powers per term.
    low=0
    for e in range(t+1):
        for s in range(w-2*e+1):
            low+=math.comb(n,e)*math.comb(n-e,s)*c**e*b**s*a**(w-e-s)
    den=S**n;upper=den-low*a**(n-w)
    if not 0<=upper<=den:raise ValueError('invalid probability')
    return (upper*S+den-1)//den
def compute():
    if json.loads((ROOT/'qos-nexus-qec-r4/campaign.json').read_text())['problem_id']!=CAMPAIGN:raise ValueError('campaign mismatch')
    for path,pin in PINS.items():
        if sha(BASE/path)!=pin:raise ValueError('source changed')
    if sha(LANE)!=LANE_SHA:raise ValueError('lane certificate changed')
    parent=json.loads((BASE/'certificate.json').read_text());p=frac(parent['p0'])
    specs=[(511,15,31,F(17,497),30),(127,6,29,F(959,7381),3)]
    rows=[]
    for n,t,out_t,f,multiplicity in specs:
        field=root_verify(f'n{n}-t{t}',list(range(1,2*t+1))+[33 if t==15 else 17])
        outer=root_verify(f'n2047-t{out_t}',list(range(1,2*out_t+1)))
        total,silent=probs(n,t,p,f);q=outer_tail(2047,out_t,total,silent)
        rows.append({'inner':field,'outer':outer,'multiplicity':multiplicity,'weight_t1_t2_miscorr_upper':rat(f),
          'weight_d1_to_d_count_ratio':rat(prior_factors(n,t)),'inner_any_bad_upper':rat(F(total,S)),
          'inner_silent_upper':rat(F(silent,S)),'outer_block_bad_upper':rat(F(q,S)),'both_basis_contribution':rat(F(2*multiplicity*q,S)),
          'analytic_weight_t1_subsets':math.comb(n,t+1),'analytic_weight_t2_subsets':math.comb(n,t+2)})
    expected=collections.Counter(tuple(c['tag'] for c in x['components']) for x in parent['tiles'])
    if expected!=collections.Counter({('n511-t15','n2047-t31'):30,('n127-t6','n2047-t29'):3}):raise ValueError('profile differs')
    bound=sum(frac(x['both_basis_contribution']) for x in rows)
    out={'passed':bound<=F(1,10**23),'scope':'same ideal 13-round + final readout endpoint mixture; modified outer decoder consumes actual inner BDD rejection flags. Erasure metadata classical, no new modeled qubits. No physical gate-noise guarantee.',
      'problem_id':CAMPAIGN,'parent_sha256':PINS['receipt.json'],'source_pins':PINS,'r3_lane_sha256':LANE_SHA,'rows':rows,
      'physical_footprint':parent['physical'],'logical_target':parent['target_logical'],'allocated_logical':parent['allocated_logical'],
      'joint_upper':rat(bound),'target':rat(F(1,10**23)),'scale':S,'previous_joint_upper':parent['joint_upper']}
    return out
def run():
    out=compute();rows=out['rows']
    (OUT/'bound.json').write_bytes(canon(out)+b'\n')
    print({k:float(frac(out[k])) for k in ('joint_upper','target','previous_joint_upper')})
    for x in rows:print(x['inner']['tag'],float(frac(x['inner_any_bad_upper'])),float(frac(x['inner_silent_upper'])),float(frac(x['outer_block_bad_upper'])))
    return out
if __name__=='__main__':run()
