"""R10 strict last-pivot fallback packing, actual 852 retained data wires.
Normal branch leaves reversible remainder chart; full normal division and terminal consumer are outside scope.
"""
from pathlib import Path
import argparse,json,random
from collections import Counter
import numpy as np
import kickmix as km
from chart_admission import generate,moments,true_locator,chart_status,keyG,U,divmodp,product,add,kdiv,qpoly
from orbit_transfer import sq,M,mul
from verify_selector import mul as gf
K=qpoly(16)[0]

def zero_prefix(b,w,ch):
    n=len(w)-2
    for x in w:b.x(x)
    b.ccx(w[0],w[1],ch[0])
    for i in range(1,n):b.ccx(ch[i-1],w[i+1],ch[i])
    return ch[n-1]
def zero_cleanup(b,w,ch,m):
    n=len(w)-2
    for i in reversed(range(1,n)):b.hmr(ch[i],m);b.ccz(ch[i-1],w[i+1],m);b.bit_store(m,False)
    b.hmr(ch[0],m);b.ccz(w[0],w[1],m);b.bit_store(m,False)
    for x in w:b.x(x)
def flag_compute(b,w,ch,m,f):
    v=zero_prefix(b,w,ch);b.ccx(v,w[-1],f);zero_cleanup(b,w,ch,m)
def flag_clean(b,w,ch,m,f):
    v=zero_prefix(b,w,ch);b.hmr(f,m);b.ccz(v,w[-1],m);b.bit_store(m,False);zero_cleanup(b,w,ch,m)

def scale_xor(b,a,d,k):
    for i in range(12):
        x=gf(k,1<<i)
        for j in range(12):
            if x>>j&1:b.cx(a[i],d[j])
def rem_N(b,n):
    scale_xor(b,n[2],n[0],K);scale_xor(b,n[2],n[1],1)
def rem_D(b,d):
    scale_xor(b,d[2],d[0],K);scale_xor(b,d[3],d[0],K);scale_xor(b,d[2],d[1],1);scale_xor(b,d[3],d[1],K^1)
def guard(b,n,d,s,ch,flags,tmp,m):
    # Inputs n are already in remainder coordinates. D is restored after check.
    a,k,z=flags;rem_D(b,d);wD=[*d[0],*d[1]];wN=[*n[0],*n[1]]
    flag_compute(b,wD,ch,m,z);flag_compute(b,n[2],ch,m,k)
    v=zero_prefix(b,wN,ch);b.ccx(v,wN[-1],a)
    # s ^= a*(1+k)*(1+z) = a+a*k+a*z+a*k*z.
    b.cx(a,s);b.ccx(a,k,s);b.ccx(a,z,s);b.ccx(k,z,tmp);b.ccx(a,tmp,s)
    b.hmr(tmp,m);b.ccz(k,z,m);b.bit_store(m,False)
    b.hmr(a,m);b.ccz(v,wN[-1],m);b.bit_store(m,False);zero_cleanup(b,wN,ch,m)
    flag_clean(b,n[2],ch,m,k);flag_clean(b,wD,ch,m,z);rem_D(b,d)
def packing_ops():
    cur=list(range(7));exp=[2,3,4,5,6,0,1];ops=[]
    for i,k in enumerate(exp):
        j=cur.index(k)
        if i!=j:ops.append((i,j));cur[i],cur[j]=cur[j],cur[i]
    assert cur==exp;return ops

def pack(b,w,reverse=False):
    for i,j in reversed(packing_ops()) if reverse else packing_ops():b.swap(w[i],w[j])
def build(rt):
    b=km.CircuitBuilder();history=b.create_quantum_register(768,'32_prior_heads');q=b.create_quantum_register(84,'terminal');w=[q[12*i:12*i+12]for i in range(7)];n,d=w[:3],w[3:];s=b.create_quantum_register(1,'defect_selector')[0];mask=b.create_classical_register(85,'phase_mask');m=b.alloc_bits(1)[0];ch=b.alloc_qubits(22);flags=b.alloc_qubits(3);tmp=b.alloc_qubits(1)[0]
    rem_N(b,n);guard(b,n,d,s,ch,flags,tmp,m);pack(b,w);b.cz(mask[:84],q);b.cz(mask[84],s)
    if rt:pack(b,w,True);guard(b,n,d,s,ch,flags,tmp,m);rem_N(b,n)
    return b.finish_circuit(),history,q,s,mask,m,[*ch,*flags,tmp]

def expected(w):
    a,b,k,d0,d1,d2,d3=map(int,w);r0=a^gf(K,k);r1=b^k;s0=d0^gf(K,d2)^gf(K,d3);s1=d1^d2^gf(K^1,d3);flag=not(r0 or r1)and bool(k)and bool(s0 or s1)
    return [k,d0,d1,d2,d3,r0,r1],flag

def actual_prefix(e):
    s=moments(e);D=true_locator(e);N=divmodp(product(keyG(s),D),U)[1];heads=[]
    for j in [0]+[j for j in range(1,17)for _ in range(2)][:31]:
        q=qpoly(j);u=divmodp(N,q)[1]
        if not u:return None
        h=kdiv(divmodp(D,q)[1],u,q[0]);Np,r=divmodp(add(D,product(h,N)),q);assert not r;heads.extend((h+[0,0])[:2]);N,D=Np,N
    assert len(heads)==64 and len(N)<=3 and len(D)<=4
    w=(N+[0,0,0])[:3]+(D+[0,0,0,0])[:4];y,flag=expected(w);status=chart_status(s,true_locator(e));assert flag==(status['code']=='zero_pivot_32') if len(e)==35 else not flag
    # For defect chart, exact compression roundtrip in word coordinates.
    if flag:assert N==[gf(K,y[0]),y[0],y[0]] and y[-2:]==[0,0] and y[1:5]==(D+[0,0,0,0])[:4]
    return heads,w,flag,status['code']

def bits(a,d=12):return ((a[:,:,None]>>np.arange(d)[None,None,:])&1).reshape(len(a),-1).T.astype(bool)
def native(c,h,q,s,mask,m,junk,history,w,exp,flags,rt,seed):
    rg=np.random.default_rng(seed+100);initial=rg.integers(0,2,size=len(w)).astype(bool);ma=rg.integers(0,2,size=(85,len(w))).astype(bool);ib=bits(w);eb=bits(exp);hb=bits(history);s_out=initial^flags
    want=(np.sum(eb&ma[:84],axis=0)%2).astype(bool)^(ma[84]&s_out)
    sim=km.Simulator(batch_size=len(w),seed=seed,debug_print=False,counting_operations=True);sim.use_same_registers_as(c);sim.write_across_shots(h,hb);sim.write_across_shots(q,ib);sim.write_across_shots(km.array([s]),initial[None,:]);sim.write_across_shots(mask,ma);sim.do(c)
    errs={'history':int(np.any(sim.read_across_shots(h)!=hb,axis=0).sum()),'terminal':int(np.any(sim.read_across_shots(q)!=(ib if rt else eb),axis=0).sum()),'selector':int((sim.read_across_shots(km.array([s]))[0]!=(initial if rt else s_out)).sum()),'scratch':int(sim.read_across_shots(km.array(junk)).any(axis=0).sum()),'mbit':int(sim.read_across_shots(km.array([m])).sum()),'mask':int(np.any(sim.read_across_shots(mask)!=ma,axis=0).sum()),'phase':int((sim.read_phase_flipped_across_shots()!=want).sum())};assert not any(errs.values()),errs;return {'seed':seed,'errors':errs,'active_T':sim.operation_statistics().num_toffoli_like/len(w)}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('out',type=Path);p=ap.parse_args().out;rg=random.Random(10071601);hist=[];words=[];meta=[];refused=Counter()
    for fam,e in generate(10071603):
        if len(e)<34:continue
        for k in range(12):
            a=actual_prefix(e)
            if a:
                h,w,defect,status=a;hist.append(h);words.append(w);meta.append({'family':fam,'weight':len(e),'frob':k,'defect':defect,'status':status})
            else:refused[fam]+=1
            e={2*j%M:sq(v)for j,v in e.items()}
    legal=len(words);defects=sum(x['defect']for x in meta);assert defects>0,(legal,refused)
    # Arbitrary terminal states, matched bad-domain controls, and exact fallback payloads.
    bins=Counter()
    for j in range(5):
        for i in range(128):
            h=[rg.randrange(4096)for _ in range(64)];k=rg.randrange(1,4096);d=[rg.randrange(4096)for _ in range(4)]
            if j==0:n=[rg.randrange(4096)for _ in range(3)]
            elif j==1:n=[gf(K,k),k,k]
            elif j==2:n=[0,0,0]
            elif j==3:
                n=[gf(K,k),k,k];u,v=rg.randrange(4096),rg.randrange(4096);d=[gf(K,u),u^gf(K,v),u^v,v] # D=q*(u+v z), remainder zero
            else:n=[gf(K,k)^1,k,k]
            w=n+d;hist.append(h);words.append(w);y,f=expected(w);bins[f'{j}:{int(f)}']+=1
    history=np.array(hist,np.int64);w=np.array(words,np.int64);e,f=zip(*(expected(z)for z in w));exp=np.array(e,np.int64);flags=np.array(f,bool)
    out=[]
    for rt in (False,True):
        c,h,q,s,mask,m,j=build(rt);path=p/f'terminal-{ "roundtrip" if rt else "forward"}.kmx';c.to_file(str(path),format='kmx');hh=Counter(l.split()[0]for l in path.read_text().splitlines()if l and not l.startswith(('REGISTER','APPEND_TO_REGISTER','INFO_TAG')))
        results=[native(c,h,q,s,mask,m,j,history,w,exp,flags,rt,seed)for seed in (10071605,10071607,10071609)];record={'roundtrip':rt,'shots_each':len(w),'defects_each':int(flags.sum()),'qubits':c.num_qubits,'instructions':len(c),'static_T':c.operation_statistics().num_toffoli_like,'hist':dict(hh),'results':results};out.append(record);print(record,flush=True)
    (p/'terminal-native.json').write_text(json.dumps({'legal_preterminal_states':legal,'legal_defects':defects,'legal_meta':meta,'earlier_refusals':refused,'arbitrary_bins':bins,'kappa_const':K,'packing_ops':packing_ops(),'records':out},indent=2)+'\n')
    (p/'terminal-legal-vectors.json').write_text(json.dumps({'history':history[:legal].tolist(),'terminal':w[:legal].tolist(),'expected_defect':flags[:legal].tolist()},separators=(',',':'))+'\n')
if __name__=='__main__':main()
