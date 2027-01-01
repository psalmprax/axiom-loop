from erasure_check import *
def main():
 d=ROOT/'qos-nexus-qec-r4/flagpack';f=d/'certificate.json';r=json.loads(f.read_text());e=ROOT/'qos-nexus-qec-r4/erasure';b=json.loads((e/'bound.json').read_text())
 req(sha(e/'bound.json')==r['erasure_parent_bound_sha256'] and sha(e/'bound.py')==r['bound_formula_sha256'],'erasure proof pins')
 req(sha(d/'search-small.json')==r['screen_sha256'],'search pin')
 req(r['problem_id']==json.loads((d.parent/'campaign.json').read_text())['problem_id'],'campaign')
 indep=json.loads((HERE/'erasure-bound-independent.json').read_text());req(indep['producer_receipt_sha256']==sha(e/'bound.json'),'independent parent')
 matrices=[]
 for name in ('inner','outer'):
    a=r[name];tag=f"n{a['n']}-t{a['t']}";p=d/(tag+'-matrix.json');g=d/(tag+'-decoder.txt')
    req(sha(p)==r[name+'_matrix_sha256'] and sha(g)==r[name+'_decoder_text_sha256'],'matrix/decoder pin')
    z=matrix(p);m=json.loads(p.read_text());req(all(z[j]==a[j]for j in ('n','k','t')),'matrix parameters')
    tok=iter(map(int,g.read_text().split()));req([next(tok)for i in range(5)]==[m['n'],m['k'],m['t'],m['m'],m['primitive_polynomial']],'native header')
    for axis in ('logical_X','logical_Z'):
        masks=[int(v,0)for v in m[axis]]
        for j in range(m['n']):req([next(tok)for _ in range(next(tok))]==[i for i,v in enumerate(masks)if v>>j&1],'projection')
    req(next(tok,None)is None,'decoder trailing data');matrices.append(dict(**z,native_projection_rows=2*m['n']))
 q,s=mass_tail(511,15,P,Fraction(17,497),b['scale']);req(q==F(r['any_bad_upper']) and s==F(r['silent_upper']),'category bounds')
 w=categorical(2047,28,q,s,b['scale']);req(w==F(r['outer_bad_upper']),'outer cost tail')
 n=511*2047;k=241*1431;tiles=(N+k-1)//k;cap=k*tiles;data=n*tiles;physical=2*data-cap
 req((tiles,cap,data,physical,data-cap,N)==tuple(r[v]for v in ('tiles','capacity','data','physical','ancillas','logical_target')),'allocation')
 req(2*tiles*w==F(r['joint_upper'])==F(r['full_padded_upper'])and 2*tiles*w<=TARGET and F(r['target_upper'])==TARGET and physical<BASELINE,'R4 both target and footprint')
 req(r['distance_product_lower']==31*57 and int(r['correctable_supports_outer'])==sum(comb(2047,j)for j in range(29)),'code distance/support count')
 lines=(d/'manifest.txt').read_text().splitlines();req(int(lines[0])==tiles and len(lines)==tiles+1,'manifest header')
 rem=N
 for l in lines[1:]:
    want=min(k,rem);rem-=want
    req(l==f'2 {want} n511-t15 n2047-t28','manifest tile order')
 req(not rem,'manifest target')
 result=dict(passed=True,producer_receipt_sha256=sha(f),independent_parent_bound_sha256=sha(HERE/'erasure-bound-independent.json'),problem_id=r['problem_id'],physical=physical,prior_physical=BASELINE,physical_savings=BASELINE-physical,data=data,capacity=cap,padding=cap-N,joint_upper=2*tiles*w,whole_block=True,matrices=matrices,decoder_manifest_sha256=sha(d/'manifest.txt'),scope='Exact flagged-erasure whole-block bound using actual n511 and n2047 matrices. Meanings of cost0/1/2 require actual observable rejection flag, not latent error truth. Same ideal destructive endpoint, no physical/gate-noise/live memory guarantee.')
 (HERE/'flagpack-independent.json').write_text(json.dumps(enc(result),indent=2));print(json.dumps(enc(result),indent=2))
if __name__=='__main__':main()
