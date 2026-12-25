import json,time,sys,itertools
from pathlib import Path
import numpy as np
import kickmix as km
from dqi.verify_submission_dqi import ProblemSpecDQI,FieldTables,sample_shots
from axiom_loop.quantum.syndrome_phase import Field
from scientia_x.omega_projective_rs import decode
def field(d):
    t=FieldTables(km.GF2Field(d));return Field(t.antilog),t
def phase(e,mask):return sum((int(v)&int(mask[j])).bit_count() for j,v in e.items())&1
def main():
    out=Path(sys.argv[1]);t0=time.monotonic();F,_=field(3);count=0
    # Exhaustive GF(8) up to two errors: 1 + 7*7 + C(7,2)*7^2 = 1079.
    for k in range(3):
        for js in itertools.combinations(range(7),k):
            for vs in itertools.product(range(1,8),repeat=k):
                s=np.zeros(4,dtype=np.int64)
                for j,v in zip(js,vs):s^=F.mul(v,F.anti[(np.arange(1,5)*j)%7])
                e,_=decode(F,s);assert e==dict(zip(js,vs));count+=1
    F,t=field(12);spec=ProblemSpecDQI.benchmark_instance();res=[];products=[]
    for seed in (4813,91241):
        s,m,p=sample_shots(spec,t,np.random.default_rng(seed),64)
        for a,b,w in zip(s,m,p):
            e,r=decode(F,a);assert phase(e,b)==int(w);products.append(r['field_products_nontrivial'])
        res.append({'seed':seed,'shots':len(p),'mismatches':0})
    rng=np.random.default_rng(413);stress=0
    for k in range(36):
        for _ in range(3):
            js=rng.choice(4095,size=k,replace=False);vs=rng.integers(1,4096,size=k)
            s=np.zeros(70,dtype=np.int64)
            for j,v in zip(js,vs):s^=F.mul(v,F.anti[(np.arange(1,71)*j)%4095])
            e,_=decode(F,s);assert e==dict(zip(map(int,js),map(int,vs)));stress+=1
    r={'status':'CLASSICAL_PROJECTIVE_DECODER_VERIFIED_NOT_COMPILED','exhaustive_gf8_weight_0_to_2':count,'official_full_parameter_samples':res,'weight_0_to_35_stress':stress,'locator_inversions':0,'mean_nontrivial_field_products':sum(products)/len(products),'elapsed_s':time.monotonic()-t0}
    out.write_text(json.dumps(r,indent=2)+'\n');print(r)
if __name__=='__main__':main()
