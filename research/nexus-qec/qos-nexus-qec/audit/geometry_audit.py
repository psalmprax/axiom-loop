"""Geometry candidate matrix, logical pairing, independent distance and ideal
concatenation probability audit. No producer numerical search imported."""
from pathlib import Path
import math,json,hashlib,itertools
from fractions import Fraction
from css_verify import P,ROOT,COMMIT,apedp,reduce_rows,member,orth,verify,digest,require
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pairs(r):
    n,k=r['n'],r['k'];hx,hz,lx,lz=(r[x]for x in('sx','sz','lx','lz'));ap=apedp()
    for H in(hx,hz,lx,lz):require(all(type(q)is int and 0<q<1<<n for q in H),'strict row mask')
    bx,bz=reduce_rows(hx),reduce_rows(hz)
    require(len(bx)==len(ap.basis(hx))and len(bz)==len(ap.basis(hz))and n-len(bx)-len(bz)==k,'rank dimension')
    require(all(orth(x,hz)and all(not ap.symplectic(n,x,z<<n)for z in hz)for x in hx),'CSS commutation')
    require(len(lx)==len(lz)==k and all(orth(x,hz)for x in lx)and all(orth(z,hx)for z in lz),'logical normalizer')
    for i,x in enumerate(lx):
        for j,z in enumerate(lz):require(((x&z).bit_count()%2)==(i==j)and ap.symplectic(n,x,z<<n)==(i==j),'bad pairing')
    require(len(reduce_rows(hx+lx))==len(bx)+k and len(reduce_rows(hz+lz))==len(bz)+k,'logical quotient basis')
    return dict(n=n,k=k,ranks=[len(bx),len(bz)],pair_checks=k*k,check_commutations=len(hx)*len(hz),matrix_sha256=digest([hx,hz,lx,lz]))
def lower_mitm(n,opposite,same,half):
    # All masks of weight<=half; collision with nontrivial residual modulo
    # stabilizer iff a nontrivial logical has weight<=2*half.
    cols=[sum(((r>>j)&1)<<i for i,r in enumerate(opposite))for j in range(n)]
    B=reduce_rows(same);seen={};count=0
    for w in range(half+1):
        for supp in itertools.combinations(range(n),w):
            syn=0;mask=0
            for q in supp:syn^=cols[q];mask|=1<<q
            count+=1
            if syn in seen:
                delta=mask^seen[syn]
                require(member(delta,B),'nontrivial low-weight logical collision')
            else:seen[syn]=mask
    require(count==sum(math.comb(n,w)for w in range(half+1)),'incomplete half enumeration')
    return dict(lower=2*half+1,patterns_examined=count,distinct_syndromes=len(seen))
def audit_search(path,base):
    s=json.loads(Path(path).read_text());q=s['selected'];seq=q['sequence'];scale=s['scale'];w=s['logical_target'];p=Fraction(s['physical_probability'])
    require(w==10000000 and s['joint_target']=='1/2000','model scope')
    initial=(1-Fraction(998,1000)**14)/2 if s['mode']=='14_accumulated'else Fraction(1,1000)
    require(p==initial,'noise input probability wrong')
    # Exact unrounded first-layer binomial tail followed by rigorous moment
    # union P[>=t+1] <= choose(n,t+1) q^(t+1), exact Fraction recurrence.
    # This applies to failure of *any* logical output per block per axis:
    # independent inner blocks; no independence assumed within one block.
    px=p;pz=p;N=K=1;D=[1,1]
    layer=[]
    for i,name in enumerate(seq):
        code=base[name];n,k=code['n'],code['k'];tx,tz=[(d-1)//2 for d in code['distance_lower']]
        def tail(p,t):
            return sum(math.comb(n,j)*p**j*(1-p)**(n-j)for j in range(t+1,n+1))if i==0 and n<=128 else min(Fraction(1),math.comb(n,t+1)*p**(t+1))
        px,pz=tail(px,tx),tail(pz,tz);N*=n;K*=k;D[0]*=2*tx+1;D[1]*=2*tz+1
        layer.append(dict(code=name,n=n,k=k,t_x=tx,t_z=tz))
    blocks=(w+K-1)//K;data=N*blocks;anc=(N-K)*blocks
    upper=blocks*(px+pz);claimed=Fraction(q['joint_error_upper_scaled'],scale)
    require(upper<=claimed<Fraction(1,2000),'recursive bound false or above target')
    require(px<=Fraction(q['axis_upper_scaled'][0],scale)and pz<=Fraction(q['axis_upper_scaled'][1],scale),'claimed axis upper too small')
    require([N,K,blocks,data,anc,data+anc,D]==[q['block_data'],q['block_logical'],q['blocks'],q['data'],q['independent_stabilizer_ancillas'],q['total'],q['distance_lower']],'construction footprint/distance mismatch')
    return dict(mode=s['mode'],source_raw_sha256=sha(path),layers=layer,logical_width=w,allocated_logical=blocks*K,code_block_data=N,code_block_logical=K,blocks=blocks,data=data,one_ancilla_per_independent_check=anc,total=data+anc,distance_lower=D,claimed_joint_upper=str(claimed),independently_exact_moment_upper_decimal=f'{float(upper):.17g}',scope='ideal final recovery, perfect independent data errors; optional accumulated14 final flip model; not R3 noisy repeated syndrome extraction or same-round decoder')
def main():
    q=P.parent/'geometry/matrices.json';r=json.loads(q.read_text());require(sha(q)=='ff89e1e4711f544c05956bf5f844c344e3e7fb1462d22daa14fa3dfe73c214be','geometry source hash mismatch')
    base=r['base'];rows=[]
    for name,m in base.items():
        a=pairs(m);n=m['n'];hx=m['sx'];hz=m['sz']
        if name=='GTC-k16':
            x=lower_mitm(n,hz,hx,4);z=lower_mitm(n,hx,hz,3);v=m['distance_Z']['witness'];require(type(v)is int and v.bit_count()==7 and orth(v,hx) and not member(v,reduce_rows(hz)),'invalid GTC Z witness')
            a.update(x_distance=x,z_distance=dict(z,exact=7,witness=v))
        else:
            ss=verify(n,hx,hz,m['k'],3);a.update(distance=ss['distance'],apedp_full=ss['apedp_full_pauli_verification']is not None)
        rows.append(dict(name=name,**a))
    combos=[pairs(x)for x in r['explicit_small_combinations']]
    searches=[audit_search(P.parent/'geometry'/f,base)for f in ('search.json','search-14.json')]
    out=dict(passed=True,problem_id='6fa10691fe752b40795db1d7ead602083f68a7482a00b4fe6475e68b9015d116',apedp_commit=COMMIT,geometry_matrix_raw_sha256=sha(q),base_codes=rows,explicit_small_compositions=combos,recursive_alternatives=searches)
    (P/'geometry-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(searches))
if __name__=='__main__':main()
