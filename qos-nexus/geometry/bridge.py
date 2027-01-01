"""Actual GTC GF8 normal-basis chart transported through LOOP NEXUS semantic checker."""
from pathlib import Path
import json,sys,hashlib,subprocess,importlib.util
P=Path(__file__).parent;R=P.parents[1];LOOP=R/'qos-repo';GTC=R/'qos-nexus/repos/axiom-gtc';T=R/'qos-r2/tensor'
PINL='1fc0192c801409d2ca037194101512ddeb427792';PING='eed94a2069f0011530ac3030bf68c30ec777ab29'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args])
def exact_source(repo,commit,path,name):
 assert git(repo,'rev-parse','HEAD').decode().strip()==commit
 assert (repo/path).read_bytes()==git(repo,'show',commit+':'+path)
 return dict(repository='psalmprax/'+name,revision=commit,path=path,sha256=sha(repo/path))
def module(repo,path,name):
 spec=importlib.util.spec_from_file_location(name,repo/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def run():
 sources=[exact_source(LOOP,PINL,x,'axiom-loop')for x in ['axiom_loop/nexus/semantic.py','axiom_loop/nexus/contract.py','axiom_loop/nexus/geometry.py','research/partial-shtuka-bridge/semilinear_equations.py']]
 sources += [exact_source(GTC,PING,x,'axiom-gtc')for x in ['src/axiom_gtc/omega_adelic.py','src/axiom_gtc/mod8_phase_certificate.py']]
 sys.path.insert(0,str(LOOP))
 from axiom_loop.nexus import semantic as sem
 from axiom_loop.nexus import geometry as geo
 g=module(GTC,'src/axiom_gtc/omega_adelic.py','gtc_adelic_pinned')
 phase=module(GTC,'src/axiom_gtc/mod8_phase_certificate.py','gtc_mod8_pinned')
 # Verify exact original local phase c XOR ab +4(ab+bc+pa)
 # against its idempotent expansion; c XOR ab = c + ab -2abc.
 l=lambda i:[(1<<i,0,0)]
 p,a,b,c=map(l,range(4))
 xor_terms=[(1,c),(1,a+b),(-2,a+b+c)]
 phase_terms=xor_terms+[(4,a+b),(4,b+c),(4,p+a)]
 # Direct normal form after combining coefficients on ab.
 combined=[(1,c),(5,a+b),(6,a+b+c),(4,b+c),(4,p+a)]
 ok,work=phase.verify_mod8_phase_expansion(phase_terms,combined);assert ok
 bad,_=phase.verify_mod8_phase_expansion(phase_terms,combined[:-1]);assert not bad
 for v in range(16):
  z=[(v>>i)&1 for i in range(4)];p,a,b,c=z
  assert ((c^(a*b))+4*(a*b+b*c+p*a))%8==(c+5*a*b+6*a*b*c+4*b*c+4*p*a)%8
 # A finite chart addressing the three repeating tensor positions. Both
 # degree-3 irreducible binary polynomials, all nonzero normal generator
 # candidates, exact GF2 coordinate chart comparison plus independent
 # dual-vector / action checks using the existing LOOP geometry helpers.
 f=sem._Field(2,[1,1,0,1]);eye=[[(int(i==j),0,0)for j in range(3)]for i in range(3)]
 def matrix(cols):return [[((cols[j]>>i)&1,0,0)for j in range(3)]for i in range(3)]
 rot=[2,4,1];rows=[];cases=0;badcases=0;chosen=None
 for q in (0b1011,0b1101):
  F=[geo.powers(1<<i,1,q)for i in range(3)]
  opts=list(g.normal_basis_candidates(q));assert len(opts)==3
  for normal in opts:
   B=normal['columns'];src=sem._finite_problem(f,matrix(F),eye,eye,['x0','x1','x2'],['y0','y1','y2'],sources[2])
   dst=sem._finite_problem(f,matrix(rot),matrix(B),matrix(B),['x0','x1','x2'],['y0','y1','y2'],sources[4])
   verdict=sem.compare(src,dst);assert verdict['status']=='EXACT_EQUIVALENT'
   poison=sem._finite_problem(f,matrix([4,1,2]),matrix(B),matrix(B),['x0','x1','x2'],['y0','y1','y2'],sources[4])
   assert sem.compare(src,poison)['status']=='NOT_EQUIVALENT_IN_CONTRACT';badcases+=1
   for x in range(8):
    y=geo.linear(B,x);assert g.apply(B,x)==y
    assert geo.linear(B,geo.linear(rot,x))==geo.powers(y,1,q)
    assert geo.linear(B,geo.linear([4,1,2],x))==geo.powers(y,2,q)
    for m in range(8):
     md=sum(geo.dot(m,v)<<i for i,v in enumerate(B))
     assert geo.dot(md,x)==geo.dot(m,y);cases+=1
   r=dict(polynomial=q,generator=normal['generator'],columns=B,rotation=rot,exact_semantic_receipt=verdict,from_normal_cx=len(normal['from_normal']))
   rows.append(r)
 chosen=min(rows,key=lambda x:(x['from_normal_cx'],x['polynomial'],x['generator']))
 # Existing scoped absolute-shtuka semilinear gauge identity on address
 # metadata. F(v)=sigma(v); scale the first coordinate by selected normal
 # generator. C=B^-1 sigma(B) is its exact finite gauge, not an amplitude map.
 sl=module(LOOP,'research/partial-shtuka-bridge/semilinear_equations.py','loop_shtuka_pinned')
 q=chosen['polynomial'];alpha=chosen['generator'];B=((alpha,0),(0,1));Id=((1,0),(0,1))
 Binv=sl.inv(B,3,q);C=sl.mm(Binv,sl.frob(B,3,q),3,q)
 assert sl.monodromy(C,3,q)==Id
 gauge_checks=0
 for x in range(8):
  for y in range(8):
   v=(x,y);wv=(g.gf_mul(alpha,x,q),y)
   left=(g.gf_mul(C[0][0],g.gf_mul(x,x,q),q),g.gf_mul(y,y,q))
   right=(g.gf_mul(Binv[0][0],g.gf_mul(wv[0],wv[0],q),q),g.gf_mul(wv[1],wv[1],q))
   assert left==right;gauge_checks+=1
 orbit=[1,2,4];poly_orbit=[g.apply(chosen['columns'],x)for x in orbit]
 assert [geo.powers(x,1,chosen['polynomial'])for x in poly_orbit]==poly_orbit[1:]+poly_orbit[:1]
 (P/'chart.txt').write_text(' '.join(map(str,orbit))+'\n')
 campaign=json.loads((R/'qos-nexus/campaign.json').read_text());assert sem.content_id(campaign['problem'])==campaign['problem_id']
 receipt=dict(passed=True,campaign_file_sha256=sha(R/'qos-nexus/campaign.json'),campaign_id='dea7b8386f11fca637b6f82559c279273157a7432e8396e21fb9b89d354c68c8',sources=sources,actual_nonzero_generators_covered=14,actual_normal_bases=6,actual_dual_checks=cases,actual_scoped_semilinear_gauge_checks=gauge_checks,scoped_semilinear_gauge_matrix=C,scoped_semilinear_monodromy_identity=True,wrong_orientation_rejections=badcases,mod8_local_exact=ok,mod8_symbolic_work=work,mod8_omission_rejected=not bad,independent_truth_assignments=16,selected_chart=chosen,normal_orbit=orbit,polynomial_orbit=poly_orbit,all_normal_bases=rows,source_rank2_receipt_sha256=sha(T/'receipt-rank2.json'),scope='Exact GF8 Frobenius chart for periodic tensor-address metadata, not amplitude field; GTC mod8 exact local amplitude phase checked independently; no general absolute-shtuka or arbitrary quantum claim.')
 (P/'bridge-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(chosen['polynomial'],chosen['generator'],chosen['columns'],cases)
if __name__=='__main__':run()
