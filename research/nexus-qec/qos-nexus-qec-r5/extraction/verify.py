"""Frozen independent checks, fresh panels and exact double-location coefficient."""
import argparse,hashlib,json,itertools
from pathlib import Path
from fractions import Fraction as F
import numpy as np
from schedule import *
def tableau(b,d,p):
    c=ideal(b,d,(p,),False);u=stim.Circuit()
    for a in c:
        if a.name=='CX':u.append(a)
        if a.name=='MR':break
    return stim.Tableau.from_circuit(u)
def double_coefficient(c,m,ids):
    q,_,info,locs=project_locations(c);n=len(ids);assert n<32
    # actual categorical alternatives per location, collapsed only if identical signature.
    entries=[]
    for i,local in enumerate(locs):
        for (ds,l),w in local.items():
            entries.append((i,sum(1<<j for j in ds),l,w))
    a=np.array(entries,dtype=np.uint32);locations,syn,logical,w=a.T
    states=np.arange(1<<n,dtype=np.uint32)
    zz=np.ascontiguousarray(states.astype('<u4')).view(np.uint8).reshape(-1,4)
    pred=m.decode_batch(np.ascontiguousarray(zz[:,:((n+7)//8)]),bit_packed_shots=True,bit_packed_predictions=True)[:,0]
    assert not np.any(pred[syn]!=logical)
    coeff=0;bad=0;total=0
    for i in range(len(a)-1):
        keep=locations[i+1:]!=locations[i];s=syn[i]^syn[i+1:][keep];l=logical[i]^logical[i+1:][keep];fail=pred[s]!=l
        total+=len(fail);bad+=int(fail.sum());coeff+=int(np.sum(w[i]*w[i+1:][keep][fail],dtype=np.uint64))
    N=sum(info['categorical_location_counts'].values())
    exactly2=F(coeff,225)*F(1,1000)**2*F(999,1000)**(N-2)
    return dict(nonzero_signature_distinct_location_pairs=total,failed_pairs=bad,weighted_coeff_den225=coeff,exact_two_fault_event_probability_num=str(exactly2.numerator),exact_two_fault_event_probability_den=str(exactly2.denominator),exact_two_fault_event_probability=float(exactly2),scope='exactly two faulty physical locations; all other locations no fault; zero projected signature pairs cannot fail because all single faults pass')
def main(out):
    base=(0,1,2,3);reverse=(3,2,1,0);rows=[];sem=[];neg=[]
    for d in (3,5,7,9,13):
        for b in 'xz':
            a=tableau(b,d,base);rev=tableau(b,d,reverse);assert a==rev
            sem.append(dict(d=d,b=b,full_CNOT_round_tableau_equal=True,qubits=len(a),signed_tableau_sha256=sha(a)))
    # Wrong-basis omission can fool noiseless memory-state determinism.
    # Check full signed measurement Heisenberg map on arbitrary data.
    for b in 'xz':
        baseline=ideal(b,3);good=stim.Circuit();bad=stim.Circuit()
        xs={t.value for a in baseline if a.name=='H' for t in a.targets_copy()}
        for a in baseline:
            if a.name=='MR':break
            if a.name in ('H','CX'):good.append(a)
            if a.name=='CX':bad.append(a)
        g=stim.Tableau.from_circuit(good).inverse();f=stim.Tableau.from_circuit(bad).inverse()
        nn=len(g);assert len(f)==nn
        changed=0
        for q in xs:
            z=stim.PauliString(nn);z[q]=3
            changed+=g(z)!=f(z)
        assert changed==len(xs)
        neg.append(dict(basis=b,omitted_basis_conversion_refused=True,changed_signed_measurement_maps=changed))
    for d in (3,5,7,11):
        for b in 'xz':
            for j,(name,orders,direct) in enumerate((('baseline',(base,),False),('direct',(base,),True))):
                r,c,m,ids=validate(b,d,orders,direct,independent=d==3)
                assert r['graphlike_distance']>=d and not r['bad_single_signatures']
                r['arm']=name
                if d==3:r['exact_double']=double_coefficient(c,m,ids)
                samples(r,c,m,ids,200000,20270103350000+d*100+(b=='z')*10+j)
                rows.append(r);print(d,b,name,r['failures'],r.get('exact_double',{}).get('weighted_coeff_den225'),flush=True)
                out.write_text(json.dumps(dict(scope='same R4 categorical per-operation p=.001; direct assumes native RX/MRX. Independently locked fresh seed panel, not evidence for extreme-tail joint target.',tableau=sem,negative_controls=neg,rows=rows),indent=2)+'\n')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);main(a.parse_args().out)
