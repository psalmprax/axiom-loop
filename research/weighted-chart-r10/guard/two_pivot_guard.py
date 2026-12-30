"""R10 exact coherent first-two-pivot predicate, 889Q; no field inversions.
Actual public GF4096 chart residue maps and rank42 native arithmetic.
"""
from pathlib import Path
import argparse,json,random
from collections import Counter
import numpy as np
import kickmix as km
from chart_admission import U,qpoly,divmodp,product,keyG,moments,generate,prescribed,true_locator,chart_status,add,kdiv
from orbit_transfer import mul, sq
from joint_pivot import optimize
from field_tensor import multiplication_tensor,accumulate_product,tensor_value
from verify_selector import mul as gf

def matrix(j):
    q=qpoly(j);p=[1];pow=[]
    for i in range(68):pow.append((p+[0,0])[:2]);p=divmodp([0]+p,q)[1]
    C=[]
    for k in range(1,69):
        a=b=0
        for i in range(69-k):a^=mul(U[i+k],pow[i][0]);b^=mul(U[i+k],pow[i][1])
        C.append((a,b))
    C += [(0,0)]*2
    return [mul(a,1<<i)|(mul(b,1<<i)<<12)for a,b in C for i in range(12)]
def act(cols,ss):
    a=0
    for k,w in enumerate(ss):
        for i in range(12):
            if w>>i&1:a^=cols[k*12+i]
    return a

def direct_formula(z0,z1):
    a,b=z0&4095,z0>>12;c,d=z1&4095,z1>>12;k0=qpoly(0)[0];k1=qpoly(1)[0]
    nu=gf(a,a)^gf(a,b)^gf(k0,gf(b,b))
    u=nu^gf(a^b,c)^gf(k1,gf(b,d));v=gf(a,d)^gf(b,c)
    return u|(v<<12)
def apply_linear(b,src,dst,fun):
    for i in range(12):
        v=fun(1<<i)
        for j in range(12):
            if v>>j&1:b.cx(src[i],dst[j])
def product_both(b,x,y,t,u,v):
    # One rank42 product contributing to two disjoint target words via weights.
    # For semantics, fold into a single 24-bit target; align each rank-one output.
    for a,c,w in t:
        i=(a&-a).bit_length()-1;j=(c&-c).bit_length()-1;xs=[k for k in range(12)if k!=i and a>>k&1];ys=[k for k in range(12)if k!=j and c>>k&1]
        for k in xs:b.cx(x[k],x[i])
        for k in ys:b.cx(y[k],y[j])
        ww=(gf(w,u)if u else 0)|((gf(w,v)if v else 0)<<12);assert ww
        l=(ww&-ww).bit_length()-1;out=[k for k in range(24)if k!=l and ww>>k&1]
        for k in out:b.cx(P_TARGET[l],P_TARGET[k])
        b.ccx(x[i],y[j],P_TARGET[l])
        for k in reversed(out):b.cx(P_TARGET[l],P_TARGET[k])
        for k in reversed(ys):b.cx(y[k],y[j])
        for k in reversed(xs):b.cx(x[k],x[i])
# Actual P1 formula uses a*b, (a+b)*c, b*d, and a*d + b*c.
# Merge b*c contributions through Karatsuba on a+b and c+d:
# (a+b)(c+d) + a*c + b*d = a*d+b*c.
# u = nu + a*c + b*c + k1*b*d = nu + (a+b)*c + k1*b*d.
# Use a+b and c+d multiplication and a*d etc to get chosen four products:
# x=a*c, y=b*d, z=(a+b)(c+d); standard product of (a+b)+b*t and c+d*t
# q: t^2=t+k1, yields u=x+bc+k1*y; v=z+x+y.
# Simpler standard product of hbar(a+b,b), (c,d): p=(a+b)c, r=b*d,
# t=(a+b+b)(c+d)=a(c+d); v=t+p (because r cancels in characteristic2).
# Thus products: ab, (a+b)c, b*d, a(c+d), output weights (1,0),(1,1),(k1,0),(0,1).
def add_P(b,coords,target,terms):
    global P_TARGET;P_TARGET=target
    a,bb,c,d=(coords[12*j:12*j+12]for j in range(4));k0=qpoly(0)[0];k1=qpoly(1)[0]
    apply_linear(b,a,target[:12],sq);apply_linear(b,bb,target[:12],lambda x:mul(k0,sq(x)))
    product_both(b,a,bb,terms,1,0)
    for j in range(12):b.cx(bb[j],a[j])
    product_both(b,a,c,terms,1,1)
    for j in reversed(range(12)):b.cx(bb[j],a[j])
    product_both(b,bb,d,terms,k1,0)
    for j in range(12):b.cx(d[j],c[j])
    product_both(b,a,c,terms,0,1)
    for j in reversed(range(12)):b.cx(d[j],c[j])

def and_prefix(b,w,chain):
    for x in w:b.x(x)
    b.ccx(w[0],w[1],chain[0])
    for j in range(1,22):b.ccx(chain[j-1],w[j+1],chain[j])
def and_cleanup(b,w,chain,m):
    for j in reversed(range(1,22)):b.hmr(chain[j],m);b.ccz(chain[j-1],w[j+1],m);b.bit_store(m,False)
    b.hmr(chain[0],m);b.ccz(w[0],w[1],m);b.bit_store(m,False)
    for x in w:b.x(x)
def flag_compute(b,w,chain,m,f):
    and_prefix(b,w,chain);b.ccx(chain[-1],w[-1],f);and_cleanup(b,w,chain,m)
def flag_erase(b,w,chain,m,f):
    and_prefix(b,w,chain);b.hmr(f,m);b.ccz(chain[-1],w[-1],m);b.bit_store(m,False);and_cleanup(b,w,chain,m)
def guard(b,q,s,target,chain,f0,f1,m,cert,terms):
    for i,j in cert['ops']:b.cx(q[j],q[i])
    p=[q[j]for j in cert['positions']]
    for i,j in cert['normalization_ops']:b.cx(p[i],p[j])
    flag_compute(b,p[:24],chain,m,f0)
    add_P(b,p,target,terms)
    # Keep second ladder controls to clear the second flag without recomputing.
    and_prefix(b,target,chain);b.ccx(chain[-1],target[-1],f1)
    b.x(s);b.cx(f0,s);b.cx(f1,s);b.ccx(f0,f1,s)
    b.hmr(f1,m);b.ccz(chain[-1],target[-1],m);b.bit_store(m,False);and_cleanup(b,target,chain,m)
    add_P(b,p,target,terms);flag_erase(b,p[:24],chain,m,f0)
    for i,j in reversed(cert['normalization_ops']):b.cx(p[i],p[j])
    for i,j in reversed(cert['ops']):b.cx(q[j],q[i])
def build(cert,terms,rt):
    b=km.CircuitBuilder();q=b.create_quantum_register(840,'syndrome');s=b.create_quantum_register(1,'selector')[0];m=b.alloc_bits(1)[0];mask=b.create_classical_register(1,'phase_mask')[0]
    target=b.alloc_qubits(24);chain=b.alloc_qubits(22);f0,f1=b.alloc_qubits(2)
    guard(b,q,s,target,chain,f0,f1,m,cert,terms);b.cz(mask,s)
    if rt:guard(b,q,s,target,chain,f0,f1,m,cert,terms)
    return b.finish_circuit(),q,s,[*target,*chain,f0,f1],m,mask

def native_test(c,q,s,junk,m,mask,words,exp,rt,seed):
    inp=((words[:,:,None]>>np.arange(12)[None,None,:])&1).reshape(len(words),840).T.astype(bool);rng=np.random.default_rng(seed+300);init=rng.integers(0,2,size=len(words)).astype(bool);ma=rng.integers(0,2,size=len(words)).astype(bool)
    sim=km.Simulator(batch_size=len(words),seed=seed,debug_print=False,counting_operations=True);sim.use_same_registers_as(c);sim.write_across_shots(q,inp);sim.write_across_shots(km.array([s]),init[None,:]);sim.write_across_shots(km.array([mask]),ma[None,:]);sim.do(c)
    err={'value':int(np.any(sim.read_across_shots(q)!=inp,axis=0).sum()),'selector':int((sim.read_across_shots(km.array([s]))[0]!=(init if rt else init^exp)).sum()),'scratch':int(sim.read_across_shots(km.array(junk)).any(axis=0).sum()),'mbit':int(sim.read_across_shots(km.array([m])).sum()),'mask':int((sim.read_across_shots(km.array([mask]))[0]!=ma).sum()),'phase':int((sim.read_phase_flipped_across_shots()!=(ma&(init^exp))).sum())};assert not any(err.values()),err;return {'seed':seed,'errors':err,'active_T':sim.operation_statistics().num_toffoli_like/len(words)}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('out',type=Path);p=ap.parse_args().out;rng=np.random.default_rng(10071501);M0=matrix(0);M1=matrix(1);joint=[a|(b<<24)for a,b in zip(M0,M1)];cert=json.loads((p/'two-pivot-certificate.json').read_text())['matrix'] if (p/'two-pivot-certificate.json').exists() else optimize(joint,rng);terms=multiplication_tensor()
    assert all(tensor_value(terms,1<<i,1<<j)==gf(1<<i,1<<j)for i in range(12)for j in range(12))
    (p/'two-pivot-certificate.json').write_text(json.dumps({'matrix':cert,'terms':terms},indent=2)+'\n')
    # Independent legal words from prior generator, plus purpose-built regular h1=0 controls.
    rg=random.Random(10071503);legal=generate(10071505)+[('zero_head1_regular',prescribed(rg,35,[(1,1)]))for _ in range(24)]
    words=[];exp=[];meta=[];headzero=0;later=0
    for family,e in legal:
        ss=moments(e);z0=act(M0,ss);z1=act(M1,ss);g=keyG(ss);ref0=divmodp(g,qpoly(0))[1];ref1=divmodp(g,qpoly(1))[1];assert z0==((ref0+[0,0])[0]|((ref0+[0,0])[1]<<12)) and z1==((ref1+[0,0])[0]|((ref1+[0,0])[1]<<12));D=true_locator(e);N=divmodp(product(g,D),U)[1]
        # True legal D,N recurrence; no oracle derived from this guard formula.
        first=divmodp(N,qpoly(0))[1];good=False;hz=False
        if first:
            h=kdiv(divmodp(D,qpoly(0))[1],first,qpoly(0)[0]);Np,r=divmodp(add(D,product(h,N)),qpoly(0));assert not r
            second=divmodp(Np,qpoly(1))[1];good=bool(second);hz=good and not divmodp(N,qpoly(1))[1]
        got=bool(z0 and direct_formula(z0,z1));assert got==good;headzero+=hz
        status=chart_status(ss,D);later+=good and status['code'].startswith('zero_pivot_') and status['pivots']>=2
        words.append(ss);exp.append(got);meta.append({'family':family,'weight':len(e),'first':bool(z0),'second_admitted':got,'regular':status['code']=='regular','first_failed_pivot':status['pivots'],'valid_zero_second_head':bool(hz)})
    # Construct exact local G0,G1 values by solving public stacked GF2 matrix, including P1=0.
    from verify_r9 import solve_basis,solve,apply
    solver=solve_basis(joint)
    bins=Counter()
    for case in range(4):
        for _ in range(128):
            z0=0 if case==0 else rg.randrange(1,1<<24);a,b=z0&4095,z0>>12;k0=qpoly(0)[0];k1=qpoly(1)[0];nu=gf(a,a)^gf(a,b)^gf(k0,gf(b,b))
            if case==1:
                # hbar at q1 is nonzero (translation of nonzero linear polynomial).
                # Set G1 = nu / hbar, causing genuine second-pivot singularity.
                h=kdiv([nu],[a^b,b],k1);z1=(h+[0,0])[0]|((h+[0,0])[1]<<12)
                assert not direct_formula(z0,z1)
            elif case==2:z1=0
            else:z1=rg.randrange(1,1<<24)
            y=z0|(z1<<24);x=rg.getrandbits(840);x^=solve(solver,y^apply(joint,x));ss=[(x>>(12*i))&4095 for i in range(70)];got=bool(z0 and direct_formula(z0,z1));assert act(M0,ss)==z0 and act(M1,ss)==z1;words.append(ss);exp.append(got);bins[str(case)]+=1
    words=np.array(words,np.int64);exp=np.array(exp,bool);out=[]
    for rt in (False,True):
        c,q,s,j,m,mask=build(cert,terms,rt);path=p/f'two-pivot-{ "roundtrip" if rt else "forward"}.kmx';c.to_file(str(path),format='kmx');hist=Counter(l.split()[0]for l in path.read_text().splitlines()if l and not l.startswith(('REGISTER','APPEND_TO_REGISTER','INFO_TAG')))
        tests=[native_test(c,q,s,j,m,mask,words,exp,rt,seed)for seed in (10071507,10071509,10071511)];rec={'roundtrip':rt,'shots_each':len(words),'admitted_each':int(exp.sum()),'qubits':c.num_qubits,'instructions':len(c),'static_T':c.operation_statistics().num_toffoli_like,'hist':dict(hist),'tests':tests};out.append(rec);print(rec,flush=True)
    (p/'two-pivot-native.json').write_text(json.dumps({'records':out,'legal_words':len(legal),'legal_valid_zero_head1':headzero,'legal_later_pivot_counterexamples':later,'arbitrary_bins':bins,'legal_meta':meta,'rank42_basis_checks':144},indent=2)+'\n')
if __name__=='__main__':main()
