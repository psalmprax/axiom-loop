from baseline import *
def main():
 d=ROOT/'qos-nexus-qec-r3'/'geometry';f=d/'matrices.json';s=d/'search.json';r=json.loads(f.read_text());z=json.loads(s.read_text())
 req(r['source_prior_arithmetic_sha256']==sha(ROOT/'qos-nexus-qec'/'rate-bound'/'bch_codes.py'),'source pin')
 rows={}
 for name in ('base','parent'):
    a=r[name];n,k,t,h=a['n'],a['k'],a['t'],a['H']
    hb=rank(h);req(len(hb)==a['r'] and k==n-2*len(hb),'rank')
    req(not any(dot(u,v)for u in h for v in h),'self-orthogonal')
    raw=a['raw_root_rows'];req(len(rank(raw))==len(hb) and not any(reduce(x,hb)for x in raw),'raw roots in span')
    poly=a['primitive_polynomial'];alpha=a['alpha_powers'][1]
    bp=bch_distance(n,t,poly,alpha,h)
    pts=[1]
    for _ in range(n-1): pts.append(mul(pts[-1],alpha,poly))
    req(pts==a['alpha_powers'],'point order')
    req(bp['designed_distance_lower']==a['distance_lower'],'distance')
    rows[name]=bp
 a,b,c=r['base'],r['parent'],r['punctured'];nh=b['n'];ph=b['H'];hp=c['H'];mask=sum(1<<j for j in c['punctures']);req(c['punctures']==[0,1],'puncture coordinates')
 # Rank of H restriction to deleted coordinates and rank-preserved shortening.
 req(len(rank([x&mask for x in ph]))==2,'deleted parity constraints independent')
 old=rank(ph);short=c['shortened_parent_rows'];req(not any(x&mask or reduce(x,old)for x in short),'shortened source row membership')
 req(len(rank(short))==len(old)-2,'shortening full dimension')
 req([x>>2 for x in short]==hp,'projection')
 req(c['n']==nh-2 and c['n']-len(rank(hp))==nh-len(old),'kernel dimension equality')
 req(c['distance_lower']==b['distance_lower']-2 and c['t']==b['t']-1,'puncture distance loss')
 for name,p in [('base',a),('punctured',c)]:
    rows[name]=dict(**rows.get(name,{}),**css(p['n'],p['H'],p['H'],p['logical_X'],p['logical_Z']))
    req(rows[name]['k']==p['k'],'logical count')
 # If a nonzero punctured kernel word has weight<=D-3, lift by surjectivity
 # of kernel projection (injectivity from parent d>2 and equal dimensions),
 # original word adds at most 2 bits and violates d>=D.
 seq=[a,c];q=frac(z['eff_p']);req(q==globals()['P'],'effective p0')
 N=K=1
 for p in seq:
    q=tail(p['n'],p['t'],q,z['scale']);N*=p['n'];K*=p['k']
 sel=z['selected'];count=(NLOGICAL+K-1)//K
 req(sel['sequence']==[p['name']for p in seq] and (N,K,count,count*N,count*(N-K),count*(2*N-K))==tuple(sel[i]for i in ('block_n','block_k','blocks','data','ancilla','total')),'selected packing')
 upper=Fraction(sel['axis_block_upper_scaled'],z['scale']);joint=Fraction(sel['joint_scaled'],z['scale'])
 req(q<=upper and joint==2*count*upper and joint<=TARGET,'conservative tail and whole-block upper')
 result={'passed':True,'producer_matrix_sha256':sha(f),'producer_search_sha256':sha(s),'physical':count*(2*N-K),'data':count*N,'capacity':count*K,'ancillas':count*(N-K),'padding':count*K-NLOGICAL,'blocks':count,'joint_upper':joint,'independent_exact_tail_joint_upper':2*count*q,'distance_product_lower':prod(p['distance_lower']for p in seq),'code_checks':rows,'puncture_dimension':{'parent_kernel':nh-len(old),'child_kernel':c['n']-len(rank(hp)),'deleted_column_rank':2},'scope':'Whole-block bad-event induction across disjoint children of concatenated CSS; at most t failed child blocks ensures every outer logical lane correct simultaneously. Exact kernel projection and lower distance via Vandermonde and puncturing two coordinates. No full native endpoint or noisy gates claim in this mathematical audit.'}
 (HERE/'geometry-independent.json').write_text(json.dumps(enc(result),indent=2));print(json.dumps(enc(result),indent=2))
if __name__=='__main__':main()
