import json,numpy as np
from pathlib import Path
import full_mode_narrow as f
D=Path(__file__).parent
# Independent polynomial coefficient eval vs point product.
value=np.zeros(4095,dtype=np.int64)
for c in f.B[::-1]:value=f.mul(value,f.A)^c
prod=f.A.copy()
for j in f.missing:
 if j!=2730:prod=f.mul(prod,f.A^f.A[j])
assert np.array_equal(value,prod);assert set(np.flatnonzero(value==0))==set(f.missing)-{2730}
# Check all site/value-basis/shift-basis combinations directly from syndrome basis.
checks=0
for k in range(12):
 t=f.ich[1<<k];coeff=f.mul(t,np.array(f.B[1:]));pay=f.ilt[f.D2[coeff]];rawmask=f.D2[f.mul(t,value)]
 for b in range(12):
  S=f.mul(1<<b,f.A[(np.arange(1,71)[:,None]*np.arange(4095)[None,:])%4095]);# each physical field word=L*original
  phys=np.zeros_like(S)
  for j,row in enumerate(f.LROWS):
   par=np.zeros_like(S)
   for h in range(12):
    if int(row)>>h&1:par^=(S>>h)&1
   phys|=par<<j
  got=np.zeros(4095,dtype=np.int64)
  for j in range(12):got^=np.bitwise_xor.reduce(((phys>>j)&1)*((pay[:,None]>>j)&1),axis=0)
  assert np.array_equal(got,(rawmask>>b)&1);checks+=4095
# source literal original compensation transport check all six coefficient bases.
x=np.loadtxt(D/'original6-phase.tsv',dtype=int);p=np.zeros((6,70),dtype=int)
for q,c in x[:,[2,6]]:p[49458-c,q//12]^=1<<(q%12)
for j in range(6):assert np.array_equal(p[j],f.ilt[f.D2[f.mul(f.ich[1<<j],np.array(f.B[1:]))]])
res={'passed':True,'exact_phase_basis_checks':checks,'source_original_six_bit_phase_coefficients':6*70,'analytic_bilinear_tuples':4095*4096*4096,'analytic_scope':'site×value×full12-bit shift coefficient; bilinear basis checks, not per-tuple shots','omitted_anchors_exact_zero':69,'pivot':2730};(D/'phase-certificate.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
