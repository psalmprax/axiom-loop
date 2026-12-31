"""Separate APEDP normalization refinement; preserve original determinant proof."""
from lane_bound import *
FIRST=Path(__file__).parent/'receipt.json'
FIRST_SHA='8b12fd2222f86c6e9d4b8672f6407b63f482fb62104ddd34b7fba0cff16c1205'
def normalized():
    if sha(FIRST)!=FIRST_SHA:raise ValueError('parent changed')
    for path,pin in PINS.items():
        if sha(BASE/path)!=pin:raise ValueError('source changed')
    prior=json.loads(FIRST.read_text());parent=json.loads((BASE/'certificate.json').read_text())
    m=json.loads((BASE/'n511-t15-matrix.json').read_text());exp,mul,inv,powr,weights=verify_model(m)
    # B=Q/u: if two completions fit S15, their difference is a scalar
    # times monic product of (z+s). Both B have absent z14 coefficient,
    # hence nonzero sum(S) forces uniqueness. At most one extra root
    # x=Σ S14 makes S15 sum zero. Exceptional supports have ≤31
    # completions by distance packing, as in previous double count.
    exception=Fraction(1,497);miscorr=(1+30*exception)/31
    rng=random.Random(9201641);checks=0;exceptions=[]
    for _ in range(129):
        xs=rng.sample(exp,14)
        s=0
        for x in xs:s^=x
        vals=[x for x in exp if x not in xs and s^x==0]
        if len(vals)>1:raise ArithmeticError('sum-zero extension count')
        checks+=497;exceptions.append(len(vals))
    p=frac(parent['p0']);a,d=p.numerator,p.denominator;D=d**511
    def mass(w):return math.comb(511,w)*a**w*(d-a)**(511-w)
    p16=Fraction(mass(16),D);r=Fraction(D-sum(mass(w) for w in range(17)),D)
    lane={}
    # Independently derive weight16 parity count and propagate original tails.
    for b in 'xz':
        ls=[]
        for i,w in enumerate(weights[b]):
            odd=Fraction(sum(math.comb(w,j)*math.comb(511-w,16-j) for j in range(1,17,2) if j<=w and 16-j<=511-w),math.comb(511,16))
            assert odd==frac(prior['lane_bounds'][b][i]['weight16_odd_probability'])
            q=ceil(r+p16*min(Fraction(1),odd+miscorr));q1=q
            q=tail(tail(q,511,13),63,1)
            ls.append({'lane':i,'logical_weight':w,'first_upper_numerator':q1,'final_upper_numerator':q})
        lane[b]=ls
    maxs={b:Fraction(max(x['final_upper_numerator'] for x in lane[b]),S) for b in 'xz'}
    worst=parent['logical_target']*sum(maxs.values())
    sel=Fraction(0);rem=parent['logical_target'];stride=277*51
    for _ in range(parent['tiles']):
        for j in range(241):
            count=min(rem,stride);rem-=count
            sel+=Fraction(count*(lane['x'][j]['final_upper_numerator']+lane['z'][j]['final_upper_numerator']),S)
    assert rem==0 and sel<=worst
    return {'passed':worst<=Fraction(1,10**13),'problem_id':CAMPAIGN,'prior_lane_receipt_sha256':FIRST_SHA,
      'r2_parent_sha256':PINS['receipt.json'],'scope':'same fixed-duration ideal endpoint decoder and footprint, no gate fault guarantee',
      'completion_exceptional_fraction_upper':rat(exception),'weight16_miscorrection_fraction_upper':rat(miscorr),
      'actual_extension_control_count':checks,'exception_counts':exceptions,'analytical_15_subsets_covered':math.comb(511,15),
      'analytical_16_subsets_covered':math.comb(511,16),'lanes':lane,'rounding_scale':S,'joint_worst_lane_upper':rat(worst),
      'joint_selected_lane_upper':rat(sel),'joint_padded_capacity_upper':rat(parent['allocated_logical']*sum(maxs.values())),
      'physical_footprint':parent['physical'],'logical_target':parent['logical_target'],
      'prior_lane_joint_upper':prior['joint_selected_lane_upper'],'r2_joint_upper':parent['joint_upper'],
      'target':rat(Fraction(1,10**13)),'decoder_changed':False,'new_native_shots':0}
if __name__=='__main__':
    r=normalized();(Path(__file__).parent/'normalized-receipt.json').write_bytes(canon(r)+b'\n')
    print({k:float(frac(r[k])) for k in ('weight16_miscorrection_fraction_upper','joint_worst_lane_upper','joint_selected_lane_upper','joint_padded_capacity_upper')})
