"""Weighted additive chart, restricted signed native phase cell, immutable classical source."""
from mask_transport import *
def main():
    pts=[powf(2,a)for a in range(4095)];log={x:i for i,x in enumerate(pts)};assert len(log)==4095
    rng=np.random.default_rng(101125);bshift=1;checks=0;bad=0;res=[]
    # Exhaustive address and basis checking in valid chart; omitted original point is bshift.
    for a,x in enumerate(pts):
        y=x^bshift;ga,gb,d=map(int,rng.integers(1,4096,size=3));di=powf(d,4094)
        factor=mul(mul(gb,mul(x,powf(y,4094))),di)if y else 0
        Ra,Rb=rows(lambda v:mul(v,mul(ga,di))),rows(lambda v:mul(v,factor))
        for j in range(12):
            z=mul(1<<j,di)
            assert Rb[j]==(mul(gb,mul(x,mul(z,powf(y,4094)))) if y else 0)
            if y:
                e=mul(z,mul(x,powf(y,4094)));ep=mul(e,mul(y,powf(x,4094)))
                # Reverse applied physical transformation e'=e*y/x (old y, new x)
                ep_check=mul(e,mul(y,powf(x,4094)));assert ep==ep_check==z
                bad+=int(mul(z,mul(y,powf(x,4094)))!=e)
            checks+=1
        if a not in [0,1,65,273,585,1365]:continue
        prev=log[y]if y else None
        c,L,V,s,M,Q,C=build(a,ga,gb,d,(prev,Ra,Rb));p=P/f'additive-cell-{a}.kmx';c.to_file(str(p),format='kmx')
        n=512;l=rng.integers(1,4096,size=n);l[:n//2]=0;v=rng.integers(0,4096,size=n);ss=np.arange(n)%2==1
        if prev is None:l[(ss)&(l==0)]=1 # chart guard excludes this root; no claim for invalid chart
        ma=rng.integers(0,4096,size=n);mb=rng.integers(0,4096,size=n)
        inputs=np.zeros((49140,n),dtype=bool);inputs[a*12:a*12+12]=tobits(ma)
        if prev is not None:inputs[prev*12:prev*12+12]=tobits(mb)
        xphase=np.array([dot(int(m0),mul(ga,mul(int(z),di))) if not s0 else (dot(int(m1),mul(gb,mul(mul(int(z),di),mul(x,powf(y,4094))))) if y else 0)for z,s0,m0,m1 in zip(v,ss,ma,mb)],bool)&(l==0)
        sim=km.Simulator(batch_size=n,debug_print=False,counting_operations=True,seed=101127);sim.use_same_registers_as(c)
        sim.write_across_shots(L,tobits(l));sim.write_across_shots(V,tobits(v));sim.write_across_shots(km.array([s]),ss[None,:]);sim.write_across_shots(M,inputs);sim.do(c)
        assert np.array_equal(sim.read_across_shots(L),tobits(l)) and np.array_equal(sim.read_across_shots(V),tobits(v))
        assert np.array_equal(sim.read_across_shots(km.array([s])),ss[None,:]) and np.array_equal(sim.read_across_shots(M),inputs)
        assert not sim.read_across_shots(km.array(Q)).any() and not sim.read_across_shots(km.array(C)).any()
        assert np.array_equal(sim.read_phase_flipped_across_shots().reshape(-1),xphase)
        result={'row':a,'point':x,'prev':prev,'shots':n,'root_shots':int((l==0).sum()),'qubits':c.num_qubits,'classical_bits':c.num_bits,'static_T_like':c.operation_statistics().num_toffoli_like,'errors':0}
        res.append(result);print(result,flush=True)
    assert bad>0
    (P/'additive-tests.json').write_text(json.dumps({'native':res,'host_basis_checks':checks,'wrong_multiplier_rejections':bad,'scope':'weighted translation b=1; actual mask register width, synthetic public scaling factors; omitted chart root guarded out; no full decoder'},indent=2)+'\n')
if __name__=='__main__':main()
