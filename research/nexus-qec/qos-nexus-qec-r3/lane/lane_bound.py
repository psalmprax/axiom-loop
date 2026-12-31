"""Rigorous single-leading-weight per-lane bound for frozen n511/t15 endpoint BCH."""
import json,hashlib,math,random,itertools
from functools import lru_cache
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'qos-nexus-qec-r2/extended'
PINS={'decode.cpp':'10911b97e5ab57e534ae82f049334a8a62ed28c8f651c9a88708695e8fe061ff',
'certificate.json':'d02e105f900a8f0751f2c8b6ccc2498be9d188c708ffb52a03d8a9ae7efbba42',
'receipt.json':'0bcf52df330f7593e1ad47d6aedf87b465c0e8b63030ee0d80a8676309b0e79f',
'n511-t15-matrix.json':'3230b43406fb7986bbae791e48ebfb6d5e23a8304dd76b38a0c30cd4bac2803a',
'n511-t15-decoder.txt':'e86156cfc5125312cc40b19cdf337bb69cc4c5071933cc466bcb72bdebe6c1ba',
'n511-t13-matrix.json':'9e3e80f02ffa3fe902db679efd5f3b30e2f10b9ddc92cd61177451956050ecc8',
'n63-t1-matrix.json':'75134a65344ce124e5f067491ffb2ac7a818e0934c5f61be0fee16212dc676c8'}
S=10**100;N=511;T=15
CAMPAIGN='c4fcff248e1556737a49b9c2fec4b21dc46d56c57b142f15199d270af68b3339'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def rat(x):return {'numerator':x.numerator,'denominator':x.denominator}
def frac(x):return Fraction(x['numerator'],x['denominator'])
def ceil(q):return (q.numerator*S+q.denominator-1)//q.denominator
@lru_cache(maxsize=256)
def tail(q,n,t):
    den=S**n;num=den-sum(math.comb(n,w)*q**w*(S-q)**(n-w) for w in range(t+1))
    return (num*S+den-1)//den
def make_field(poly):
    exp=[];x=1
    for _ in range(511):
        exp.append(x);x<<=1
        if x>>9:x^=poly
    if len(set(exp))!=511 or x!=1:raise ValueError('not primitive')
    lg={v:i for i,v in enumerate(exp)}
    def mul(a,b):return exp[(lg[a]+lg[b])%511] if a and b else 0
    def inv(a):return exp[-lg[a]%511]
    def power(a,e):return exp[(lg[a]*e)%511] if a else int(e==0)
    return exp,mul,inv,power
def basis(rows):
    out={}
    for v in rows:
        while v:
            i=v.bit_length()-1
            if i in out:v^=out[i]
            else:out[i]=v;break
    return out
def inspan(v,rows):
    while v:
        i=v.bit_length()-1
        if i not in rows:return False
        v^=rows[i]
    return True
def verify_model(m):
    if (m['n'],m['k'],m['t'],m['m'],m['rank_H'])!=(511,241,15,9,135):raise ValueError('model changed')
    exp,mul,inv,power=make_field(m['primitive_polynomial'])
    if exp!=m['alpha_powers']:raise ValueError('field chart mismatch')
    H=[int(s,16) for s in m['H']]
    hb=basis(H)
    if len(hb)!=135:raise ValueError('rank mismatch')
    # Independently derive roots directly over actual fixed field and confirm
    # every coefficient row in frozen H. In particular exponent33 is 17*2^5.
    roots=sorted({i*2**j%511 for i in range(1,31) for j in range(9)})
    if roots!=m['bch_root_exponents_covered'] or 33 not in roots or 17*32%511!=33:raise ValueError('Frobenius closure mismatch')
    for j in list(range(1,31))+[33]:
        for bit in range(9):
            row=sum(((exp[i*j%511]>>bit)&1)<<i for i in range(511))
            if not inspan(row,hb):raise ValueError('root row missing')
    # Confirm actual transposed logical masks consumed by native decoder.
    lines=(BASE/'n511-t15-decoder.txt').read_text().splitlines()
    if tuple(map(int,lines[0].split()))!=(511,241,15,9,m['primitive_polynomial']):raise ValueError('native decoder header')
    weights={}
    for b,key,offset in [('x','logical_X',1),('z','logical_Z',512)]:
        masks=[int(v,16) for v in m[key]]
        for j in range(511):
            vals=list(map(int,lines[offset+j].split()))
            if vals[0]!=len(vals[1:]) or vals[1:]!=[i for i,v in enumerate(masks) if v>>j&1]:raise ValueError('logical lane mismatch')
        weights[b]=[v.bit_count() for v in masks]
    return exp,mul,inv,power,weights
def interpolate(S,mul,inv,power):
    # Unique degree<=13 polynomial through y=x^{-1/2} (x^255).
    xs=list(S);y=[power(x,255) for x in xs]
    # Newton divided differences in characteristic 2.
    for j in range(1,len(xs)):
        for i in range(len(xs)-1,j-1,-1):
            y[i]=mul(y[i]^y[i-1],inv(xs[i]^xs[i-j]))
    coeff=[0]*len(xs);poly=[1]
    for j,a in enumerate(y):
        for i,v in enumerate(poly):coeff[i]^=mul(a,v)
        nxt=[0]*(len(poly)+1)
        for i,v in enumerate(poly):nxt[i]^=mul(v,xs[j]);nxt[i+1]^=v
        poly=nxt
    return coeff
def evaluate(coeff,x,mul):
    val=0
    for v in reversed(coeff):val=mul(val,x)^v
    return val
def actual_fiber_tests(exp,mul,inv,power):
    rng=random.Random(9201628);counts=[]
    # Distinct known fixed14 samples; exact 497 remaining choices each.
    sets=[rng.sample(exp,14) for _ in range(128)]
    sets.append(list(range(1,15)))
    for xs in sets:
        R=interpolate(xs,mul,inv,power)
        curve=[x for x in exp if mul(x,mul(evaluate(R,x,mul),evaluate(R,x,mul)))==1]
        if not set(xs).issubset(curve) or len(curve)>27:raise ValueError('polynomial fiber bound failed')
        counts.append(len(curve)-14)
    # A concrete adverse codeword: nonzero vectors of 5D binary subspace.
    loc=set(range(1,32));positions=[i for i,x in enumerate(exp) if x in loc]
    for j in list(range(1,31))+[33]:
        v=0
        for i in positions:v^=exp[i*j%511]
        if v:raise ValueError('adverse witness not a codeword')
    return {'fixed14_panels':len(sets),'actual_extensions_checked':len(sets)*497,'singular_extension_max_observed':max(counts),
      'singular_extension_counts':counts,'adverse_weight31_support':positions,'adverse_weight16_error':positions[:16],
      'adverse_weight15_correction':positions[16:]}
def cert(weights,parent,proof):
    p=frac(parent['p0'])
    a,d=p.numerator,p.denominator
    D=d**511
    def weight_mass(w):return math.comb(511,w)*a**w*(d-a)**(511-w)
    p16=Fraction(weight_mass(16),D)
    rnum=D-sum(weight_mass(w) for w in range(17))
    assert rnum==sum(weight_mass(w) for w in range(17,512))
    residual=Fraction(rnum,D)
    singular=Fraction(13,497)
    # For 15-root subset S, <=1 codeword if nonsingular, <=31 if
    # singular. Double-count S within each weight31 codeword, then within
    # weight16 errors. C(31,15)=C(31,16); C(511,15)/C(511,16)=1/31.
    miscorr=(1+30*singular)/31
    lane_bounds={}
    for b in 'xz':
        ls=[]
        for i,w in enumerate(weights[b]):
            odd=Fraction(sum(math.comb(w,j)*math.comb(511-w,16-j) for j in range(1,17,2) if j<=w and 16-j<=511-w),math.comb(511,16))
            q1=residual+p16*min(Fraction(1),odd+miscorr)
            q=[ceil(q1)]
            for nn,tt in ((511,13),(63,1)):q.append(tail(q[-1],nn,tt))
            ls.append({'lane':i,'logical_weight':w,'weight16_odd_probability':rat(odd),'first_rounded_upper':rat(Fraction(q[0],S)),'rounded_upper_numerators':q,'final_upper':rat(Fraction(q[-1],S))})
        lane_bounds[b]=ls
    worst={b:max(frac(x['final_upper']) for x in lane_bounds[b]) for b in 'xz'}
    q1worst={b:max(frac(x['first_rounded_upper']) for x in lane_bounds[b]) for b in 'xz'}
    target=parent['logical_target'];capacity=parent['allocated_logical']
    assert target==10_000_000 and parent['physical']==88489917
    # Native ordering j*k_out+l preserves first lane across following components.
    slice_size=277*51
    assert slice_size*241==parent['components'][-1]['k_product']
    remaining=target;selected=Fraction(0)
    for tile in range(parent['tiles']):
        for j in range(241):
            num=min(remaining,slice_size)
            selected+=num*sum(frac(lane_bounds[b][j]['final_upper']) for b in 'xz');remaining-=num
    assert not remaining
    old=frac(parent['joint_upper'])
    upper=target*sum(worst.values())
    return {'passed':upper<=Fraction(1,10**13),'scope':'same fixed-duration destructive endpoint decoder, unchanged matrices/resources; independent ideal 13-round data + terminal readout, no gate fault guarantee',
        'problem_id':CAMPAIGN,'r2_source_pins':PINS,'r2_parent_sha256':PINS['receipt.json'],'logical_target':target,'physical_footprint':parent['physical'],
        'p0':rat(p),'weight16_probability_rounded_upper':rat(Fraction(ceil(p16),S)),'weight17plus_tail_rounded_upper':rat(Fraction(ceil(residual),S)),
        'singular_15_subset_fraction_upper':rat(singular),'weight16_miscorrection_fraction_upper':rat(miscorr),
        'analytical_15_subsets_covered':math.comb(511,15),'analytical_16_subsets_covered':math.comb(511,16),
        'fiber_replay':proof,'lane_bounds':lane_bounds,'rounding_scale':S,'worst_first_marginals':{b:rat(v) for b,v in q1worst.items()},
        'r2_joint_upper':rat(old),'joint_worst_lane_upper':rat(upper),'joint_selected_lane_upper':rat(selected),
        'joint_padded_capacity_upper':rat(capacity*sum(worst.values())),'target':rat(Fraction(1,10**13)),
        'new_native_shots':0,'decoder_changed':False}
def recompute():
    if json.loads((ROOT/'qos-nexus-qec-r3/campaign.json').read_text())['problem_id']!=CAMPAIGN:raise ValueError('campaign mismatch')
    for path,pin in PINS.items():
        if sha(BASE/path)!=pin:raise ValueError('source changed')
    m=json.loads((BASE/'n511-t15-matrix.json').read_text())
    parent=json.loads((BASE/'certificate.json').read_text())
    exp,mul,inv,power,weights=verify_model(m)
    proof=actual_fiber_tests(exp,mul,inv,power)
    out=cert(weights,parent,proof)
    control=Path(__file__).parent/'native-control.json'
    c=json.loads(control.read_text())
    if not c['passed'] or not c['actual_weight31_witness'] or not c['adverse_weight16_miscorrected_to_weight15'] or c['observed_miscorrections']+c['observed_misses']!=1000:raise ValueError('adverse controls')
    out['native_control_sha256']=sha(control)
    return out
def verify_receipt(path):
    if json.loads(Path(path).read_text())!=recompute():raise ValueError('proof mismatch')
    return True
def run():
    out=recompute()
    p=Path(__file__).parent
    (p/'receipt.json').write_bytes(canon(out)+b'\n')
    print('passed',out['passed'])
    for k in ('r2_joint_upper','weight16_miscorrection_fraction_upper','joint_worst_lane_upper','joint_selected_lane_upper','joint_padded_capacity_upper'):
        print(k,float(frac(out[k])))
    print('first maxima',{b:float(frac(x)) for b,x in out['worst_first_marginals'].items()})
    print('observed fiber max',out['fiber_replay']['singular_extension_max_observed'])
if __name__=='__main__':run()
