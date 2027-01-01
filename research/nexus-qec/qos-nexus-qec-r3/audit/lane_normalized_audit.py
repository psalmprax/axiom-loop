from baseline import *
def main():
 d=ROOT/'qos-nexus-qec-r3'/'lane';base=ROOT/'qos-nexus-qec-r2'/'extended';f=d/'normalized-receipt.json';r=json.loads(f.read_text());p=json.loads((d/'receipt.json').read_text())
 req(sha(d/'receipt.json')==r['prior_lane_receipt_sha256'],'prior lane pin')
 req(sha(base/'receipt.json')==r['r2_parent_sha256'],'parent pin')
 req(sha(base/'n511-t15-matrix.json')==p['r2_source_pins']['n511-t15-matrix.json'],'matrix pin')
 singular=Fraction(1,497);misc=(1+30*singular)/31
 req(F(r['completion_exceptional_fraction_upper'])==singular and F(r['weight16_miscorrection_fraction_upper'])==misc,'exception bound')
 req(all(v in (0,1)for v in r['exception_counts']) and r['actual_extension_control_count']==497*len(r['exception_counts']),'producer controls')
 a,b=P.numerator,P.denominator;den=b**511;c=b-a
 p16=Fraction(comb(511,16)*a**16*c**495,den);residual=Fraction(den-sum(comb(511,j)*a**j*c**(511-j)for j in range(17)),den)
 m=json.loads((base/'n511-t15-matrix.json').read_text());scale=r['rounding_scale'];qs={}
 # Separate fresh sum-zero controls; theorem follows directly by XOR.
 import random
 rng=random.Random(30122026);fresh=[]
 for _ in range(100):
    xs=rng.sample(m['alpha_powers'],14);xor=0
    for v in xs:xor^=v
    possible=sum((xor^v)==0 for v in m['alpha_powers'] if v not in xs)
    req(possible<=1,'independent sum-zero control');fresh.append(possible)
 for axis,name in [('x','logical_X'),('z','logical_Z')]:
    qs[axis]=[]
    for i,(l,v) in enumerate(zip(r['lanes'][axis],m[name])):
        w=int(v,0).bit_count();odd=Fraction(sum(comb(w,j)*comb(511-w,16-j)for j in range(1,17,2)if j<=w and 16-j<=511-w),comb(511,16))
        req(l['lane']==i and l['logical_weight']==w,'lane identity')
        q1=out(residual+p16*min(Fraction(1),odd+misc),scale)
        q=tail(63,1,tail(511,13,q1,scale),scale)
        req(q1*scale==l['first_upper_numerator']and q*scale==l['final_upper_numerator'],'exact recurrence')
        qs[axis].append(q)
    req(len(qs[axis])==241==len(r['lanes'][axis]),'lane count')
 worst=sum(max(v)for v in qs.values())*NLOGICAL;cap=10_213_821;full=sum(max(v)for v in qs.values())*cap
 rem=NLOGICAL;sel=Fraction(0)
 for _ in range(3):
    for j in range(241):
        u=min(rem,277*51);rem-=u;sel+=u*(qs['x'][j]+qs['z'][j])
 req(rem==0 and sel==F(r['joint_selected_lane_upper'])and worst==F(r['joint_worst_lane_upper'])and full==F(r['joint_padded_capacity_upper']),'target')
 req(not r['decoder_changed'] and r['new_native_shots']==0 and r['physical_footprint']==BASELINE_PHYSICAL,'scope')
 result=dict(passed=True,producer_receipt_sha256=sha(f),prior_lane_sha256=sha(d/'receipt.json'),completion_exceptional_upper=singular,weight16_miscorrection_upper=misc,lanes_checked=482,fresh_49700_extension_controls=sum(497 for _ in fresh),fresh_exception_counts=fresh,target_upper=sel,worst_upper=worst,full_upper=full,physical=BASELINE_PHYSICAL,scope='Same source and ideal per-lane endpoint proof. Two normalized degree15 root completions differ by multiple of sharing 15-root polynomial; absent degree14 coefficient requires XOR of roots zero, at most one completion among497 for fixed14. Min-distance31 bounds 31 distinct completions in exceptional set. Independent exact lane recurrence; no new native shots or hardware claim.')
 (HERE/'lane-normalized-independent.json').write_text(json.dumps(enc(result),indent=2));print(json.dumps(enc(result)))
if __name__=='__main__':main()
