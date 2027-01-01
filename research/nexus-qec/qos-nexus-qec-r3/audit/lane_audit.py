from baseline import *
def verify(path):
 d=ROOT/'qos-nexus-qec-r3'/'lane'; base=ROOT/'qos-nexus-qec-r2'/'extended'
 r=json.loads(path.read_bytes());p=json.loads((base/'certificate.json').read_text())
 for f,h in r['r2_source_pins'].items(): req(sha(base/f)==h,'lane source pin')
 req(r['r2_parent_sha256']==sha(base/'receipt.json'),'R2 receipt pin')
 m=json.loads((base/'n511-t15-matrix.json').read_text())
 a=matrix(base/'n511-t15-matrix.json');req((a['n'],a['k'],a['t'])==(511,241,15),'lane matrix')
 # Extra Frobenius root exponent 33 from 17*2^5 mod511. Derive and check
 # actual exponent coordinates independently from irreducibility-tested field.
 pts=m['alpha_powers'];h=[int(v,0)for v in m['H']];hb=rank(h)
 req(17*32%511==33,'Frobenius root')
 for i in range(9): req(not reduce(sum(((pts[j*33%511]>>i)&1)<<j for j in range(511)),hb),'extra root row')
 req(F(r['p0'])==P,'noise contract')
 # For weight16 accepted <=15 correction, min distance31 forces disjoint
 # 15 correction and union valid weight31 kernel word. Independent root proof:
 # Newton identities p1..30=0 imply odd elementary coeffs e1,e3,...e29=0.
 # p33=e2*p31 and p31=e31 !=0 (nonzero support roots), so e2=0.
 # F_S(z)=z A(z)^2+c, deg A=15, coefficient z^14 absent. Normalize by
 # sqrt(c); B_S(z)=z^(-1/2) for roots. If two completions share 15-set U,
 # two distinct B differ λ prod_{u∈U}(z+u), degree14 coeff zero forces XOR(U)=0.
 # For any fixed14 choices, at most one remaining element can make XOR zero.
 # Double count incidence of 15/16 subsets per 31-word. At most31 completions
 # for any fixed15 subset because min-distance31 => other16 supports disjoint.
 # Thus fraction of weight16 errors with an accepted correction ≤(1+30/497)/31.
 # Older 13/497 certificate is conservative and independently admitted as well.
 singular=F(r['singular_15_subset_fraction_upper']);misc=F(r['weight16_miscorrection_fraction_upper'])
 req(singular>=Fraction(1,497) and misc>=(1+30*singular)/31,'miscorrection upper')
 req(int(r['analytical_15_subsets_covered'])==comb(511,15)and int(r['analytical_16_subsets_covered'])==comb(511,16),'analytical counts')
 witness=r['fiber_replay'];support=witness['adverse_weight31_support'];e=witness['adverse_weight16_error'];c=witness['adverse_weight15_correction']
 req(len(set(support))==31 and len(set(e))==16 and len(set(c))==15 and set(support)==set(e)|set(c)and not set(e)&set(c),'witness support')
 w=sum(1<<j for j in support);req(not any(dot(v,w)for v in h),'adverse kernel word')
 pa,pd=P.numerator,P.denominator;den=pd**511; pn=pd-pa
 p16=Fraction(comb(511,16)*pa**16*pn**495,den);residual=Fraction(den-sum(comb(511,j)*pa**j*pn**(511-j)for j in range(17)),den)
 scale=r['rounding_scale'];req(out(p16,scale)==F(r['weight16_probability_rounded_upper'])and out(residual,scale)==F(r['weight17plus_tail_rounded_upper']),'noise tail')
 qs={};q1s={};lanec=0;scale=r['rounding_scale']
 for b,name in [('x','logical_X'),('z','logical_Z')]:
    qs[b]=[];q1s[b]=[]
    for i,(l,v) in enumerate(zip(r['lane_bounds'][b],m[name])):
        w=int(v,0).bit_count();odd=Fraction(sum(comb(w,j)*comb(511-w,16-j)for j in range(1,17,2)if j<=w and 16-j<=511-w),comb(511,16))
        req(l['lane']==i and l['logical_weight']==w and F(l['weight16_odd_probability'])==odd,'lane hypergeometric')
        q1=residual+p16*min(Fraction(1),odd+misc)
        q=out(q1,scale);req(q==F(l['first_rounded_upper']),'lane first bound');qq=[q]
        for n,t in ((511,13),(63,1)): q=tail(n,t,q,scale);qq.append(q)
        req([x*scale for x in qq]==l['rounded_upper_numerators'] and q==F(l['final_upper']),'lane recursion')
        qs[b].append(q);q1s[b].append(qq[0]);lanec+=1
    req(i==240 and len(r['lane_bounds'][b])==241,'lane count')
    req(max(q1s[b])==F(r['worst_first_marginals'][b]),'worst first bound')
 worst=sum(max(v)for v in qs.values())*NLOGICAL;cap=p['allocated_logical'];full=sum(max(v)for v in qs.values())*cap
 rem=NLOGICAL;target=Fraction(0);per=[]
 for _ in range(p['tiles']):
    for j in range(241):
        u=min(277*51,rem);rem-=u
        target+=u*(qs['x'][j]+qs['z'][j]);per.append(u)
 req(rem==0 and target==F(r['joint_selected_lane_upper'])and worst==F(r['joint_worst_lane_upper'])and full==F(r['joint_padded_capacity_upper']),'lane target order')
 req(target<=TARGET and r['physical_footprint']==BASELINE_PHYSICAL and not r['decoder_changed'] and r['new_native_shots']==0,'scope')
 result=dict(passed=True,producer_receipt_sha256=sha(path),independent_adverse_weight31_witness=True,independent_15_subset_singularity_upper=Fraction(1,497),actual_claimed_singularity_upper=singular,actual_claimed_miscorrection_upper=misc,lanes_checked=lanec,physical=BASELINE_PHYSICAL,target_upper=target,worst_lane_upper=worst,full_padded_upper=full,scope='Proof tightening of unchanged ideal destructive R2 decoder. GF(512) roots, Newton identities and double-counted distinct support incidence; 482 exact lane hypergeometric tails; independent joint bound preserving actual prefix ordering. Not new native sampling, decoder improvement or live-state reliability.')
 return result
def main():
 d=ROOT/'qos-nexus-qec-r3'/'lane';r=verify(d/'receipt.json');(HERE/'lane-independent.json').write_text(json.dumps(enc(r),indent=2));print(json.dumps(enc(r),indent=2))
if __name__=='__main__':main()
