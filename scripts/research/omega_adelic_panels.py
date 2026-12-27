"""Exploratory finite models, connected trace, legal support and arithmetic panels."""
import argparse,json,random,time,itertools,math,platform
from pathlib import Path
from axiom_loop.research.omega_adelic import certify_mixed,compile_frobenius_multiply,recover_support
from axiom_gtc.omega_adelic import rational_places,witt_combine,optimize_square_chain,gauss_basis
from apedp_dyn.omega_adelic_arithmetic import *
from apedp_dyn.omega_qdc_trace import mixed_trace_equal
from scientia_x.omega_adelic_discovery import counterexample_refine
from omega.omega_adelic_dynamics import gauge_trajectory
def trace_panel():
    rows=[]
    for n in (8,16,24,32,48,64):
        # Connected, constant-depth mixed circuit; commuting nearest-neighbor
        # CZ edges are reordered, but H and T layers create genuinely mixed paths.
        start=[('H',i) for i in range(n)]+[('T',i) for i in range(0,n,2)]
        mid=[('CZ',i,i+1) for i in range(n-1)]
        tail=[('H',i) for i in range(n)]+[('T',i) for i in range(1,n,2)]
        a=start+mid+tail;b=start+mid[::-1]+tail;clock=time.process_time_ns()
        try:cert=certify_mixed(n,a,b,cap=14,work_cap=5_000_000)
        except ValueError as ex:rows.append({'n':n,'status':'UNPROVED','reason':str(ex)});continue
        elapsed=time.process_time_ns()-clock
        try:mixed_trace_equal(n,a,b);prior='CERTIFIED'
        except ValueError as ex:prior=str(ex)
        try:certify_mixed(n,a,b+[('T',0)]);raise RuntimeError('mutation accepted')
        except ValueError as ex:
            if 'residue mismatch' not in str(ex):raise
        rows.append({'n':n,'source':a,'candidate':b,'certificate':cert,'prior':prior,'cpu_ns':elapsed,'mutation_rejected':True})
        print('trace',n,cert['peak_factor_variables'],len(cert['residues']),cert['work'],prior,flush=True)
    return rows
def arithmetic_panel():
    rng=random.Random(13874);out={'places':[],'flags':[],'witt':[],'rank':[],'squaring':[],'fused':[],'definitions':[],'dynamics':[],'short_bases':[]}
    for _ in range(40):
        a,b=rng.randint(1,100000),rng.randint(1,100000);ps=rational_places(a,b);out['places'].append([a,b,ps,check_places(a,b,ps)])
    for d in (2,3,4,5,6):
        for j in range(4):
            a=[[0]*d for _ in range(d)]
            for i in range(d):a[i][i]=rng.choice((2,3,5,6,10));a[i][:i]=[rng.randint(-5,5) for _ in range(i)]
            out['flags'].append([a,lattice_flag(a,[2,3,5])])
    for p in (2,3,5):
        for op in ('add','mul'):
            for _ in range(20):
                a=[rng.randint(-3,3) for _ in range(3)];b=[rng.randint(-3,3) for _ in range(3)];c=witt_combine(a,b,p,op);out['witt'].append([a,b,p,op,c,verify_witt(a,b,p,op,c)])
    # Nontrivial known low-rank and nearby high-rank matrices, bound only from
    # low rank congruence + row norms; independently compute exact rational rank.
    for d in (4,8,12,16):
        for j in range(8):
            u=[rng.randint(-3,3) for _ in range(d)];v=[rng.randint(-3,3) for _ in range(d)];A=[[x*y for y in v] for x in u];q=2**(12+j);T=[r.copy() for r in A]
            if j%2:T[j%d][j%d]+=q
            c=rank_obstruction(T,A,2,12+j);actual=rank_q(T)
            if actual>c['rank_upper']:raise RuntimeError('unsound bound')
            out['rank'].append([T,A,2,12+j,c,actual])
    for p in (7,11,19,67,4179):
        n=p.bit_length()-1;r=optimize_square_chain(p,[1,2,3]);out['squaring'].append([r,verify_square_chain(r)])
    for k in range(1,12):
        r=compile_frobenius_multiply(4179,k);out['fused'].append(r)
        print('fused',k,r['baseline_certificate']['cx'],r['certificate']['cx'],flush=True)
    # CEGIS discovers hidden degree-two WT carry and random nonlinear definitions.
    for n in (4,6,8,10):
        for j in range(4):
            terms=sorted(rng.sample([sum(1<<i for i in q) for k in (0,1,2) for q in itertools.combinations(range(n),k)],min(n+2,1+n+n*(n-1)//2)))
            oracle=lambda x:sum(x&m==m for m in terms)%2
            r=counterexample_refine(n,[0,1,2],oracle);out['definitions'].append([n,terms,r,verify_definition(n,terms,r['terms'])])
    # Witt carry: w_1(a+b)=w_1(a)+w_1(b)-a0*b0 for p=2;
    # over GF(2), carry is exactly AND. Recover it as a hidden definition.
    for n in (4,6,8):
        def oracle(x):return witt_combine([x&1,(x>>2)&1],[(x>>1)&1,(x>>3)&1],2,'add')[1]%2
        r=counterexample_refine(n,[0,1,2],oracle);out['definitions'].append([n,[3,4,8],r,verify_definition(n,[3,4,8],r['terms'])])
    for d in (2,3,4,5):
        a=[[rng.randint(-2,2) for _ in range(d)] for _ in range(d)];b=[[int(i==j) if j>=i else rng.randint(-3,3) for j in range(d)] for i in range(d)]
        r=gauge_trajectory(a,b,[rng.randint(-5,5) for _ in range(d)],24);out['dynamics'].append([r,verify_dynamics(r,[2,3,5,7])])
    for _ in range(40):
        a=[rng.randint(-8,8),rng.randint(-8,8)];b=[rng.randint(-8,8),rng.randint(-8,8)]
        if a[0]*b[1]==a[1]*b[0]:continue
        b=[y+37*x for x,y in zip(a,b)];r=gauss_basis(a,b);out['short_bases'].append([[a,b],r,verify_short_basis([a,b],r)])
    return out
def support_panel():
    rng=random.Random(104749);rows=[]
    for p,t in [(11,2),(19,3),(67,5),(4179,35)]:
        n=p.bit_length()-1;m=(1<<n)-1
        for w in sorted(set([0,1,t//2,t])):
            for _ in range(3):
                q=[[x,rng.randrange(1,m+1)] for x in rng.sample(range(1,m+1),w)]
                syn=[0]*(2*t)
                for x,y in q:
                    z=y
                    for j in range(len(syn)):z=product(z,x,p);syn[j]^=z
                clock=time.process_time_ns();r=recover_support(p,syn,t);elapsed=time.process_time_ns()-clock
                if sorted(q)!=sorted(r['result']['support']):raise RuntimeError('support mismatch')
                mask={x:rng.randrange(1<<n) for x in range(1,m+1)}
                expected=sum((v&mask[x]).bit_count() for x,v in q)%2
                actual=sum((v&mask[x]).bit_count() for x,v in r['result']['support'])%2
                if m<=15:
                    # Explicitly enumerate the original inclusion-exclusion parity of
                    # supersets with c_k; do not enumerate full competition supports.
                    S={x for x,v in q};z=0
                    for k in range(1,t+1):
                        coef=math.comb(m-k-1,t-k)%2
                        if coef:
                            for J in itertools.combinations(range(1,m+1),k):
                                if S.issubset(J):z^=expected
                    if z!=actual:raise RuntimeError('support sum mismatch')
                if expected!=actual:raise RuntimeError('phase mismatch')
                rows.append({'reference':q,'receipt':r,'phase':actual,'support_masks':[[x,mask[x]] for x,v in q],'cpu_ns':elapsed,'support_count':sum(math.comb(m,k) for k in range(1,t+1) if math.comb(m-k-1,t-k)%2)})
        print('support',n,t,'completed',flush=True)
    return rows
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('panel',choices=['trace','arithmetic','support']);p.add_argument('output',type=Path);a=p.parse_args()
    d={'trace':trace_panel,'arithmetic':arithmetic_panel,'support':support_panel}[a.panel]();a.output.write_text(json.dumps(d,separators=(',',':'))+'\n')
