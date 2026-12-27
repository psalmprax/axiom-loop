"""Finite spectral overlap as a quantum-like amplitude encoding.

Numeric ideal states only, no claim of efficient state preparation, quantum
speedup or actual quantum hardware. Converts the finite zeta-zero sum to an
interference observable; distinguishes weighted prime-power counts from truth.
"""
import json,argparse,math
from pathlib import Path
import numpy as np
from zeta_experiment import explicit
def run(receipt,out):
 r=json.loads(Path(receipt).read_text());gamma=np.array(r['computed_zero_heights']);m=len(gamma);n=1<<(m-1).bit_length()
 coeff=1/(.5+1j*gamma);norm=np.linalg.norm(coeff)
 w=np.zeros(n,complex);w[:m]=np.conj(coeff)/norm
 x=np.geomspace(500,110000,512)
 vals=[];errs=[]
 for q in x:
  z=np.zeros(n,complex);z[:m]=np.exp(1j*gamma*np.log(q))/math.sqrt(m)
  assert abs(np.linalg.norm(z)-1)<1e-14 and abs(np.linalg.norm(w)-1)<1e-14
  # Ideal Hadamard interference of |0>w + |1>z. Z observation of the
  # control after H has p(0) = ||w+z||²/4, equivalent to Re overlap.
  p0=float(np.vdot(w+z,w+z).real/4)
  est=q-2*math.sqrt(q)*norm*math.sqrt(m)*(2*p0-1)-math.log(2*math.pi)-.5*math.log1p(-q**-2)
  ref=float(explicit(np.array([q]),gamma)[0]);errs.append(abs(est-ref));vals.append(p0)
 rows=[]
 for q in (500,1000,10000,100000):
  z=np.exp(1j*gamma*np.log(q))/math.sqrt(m);overlap=np.vdot(w[:m],z)
  p0=(1+overlap.real)/2
  # Bernoulli estimator of p has var p(1-p)/shots.
  # Convert back to weighted counting observable by |dψ/dp0|.
  derivative=4*math.sqrt(q)*norm*math.sqrt(m)
  rows.append({'x':q,'p0':float(p0),'shots_for_1_unit_RMSE_ideal':int(math.ceil(derivative**2*p0*(1-p0)))})
 result={'finite_spectral_modes':m,'padded_state_dimension':n,'index_qubits':n.bit_length()-1,'interference_ancilla':1,
         'normalized_amplitude_reconstruction_queries':len(x),'max_absolute_count_reconstruction_error':max(errs),
         'probability_range':[min(vals),max(vals)],'shot_audit':rows,'scope':'Numeric ideal overlap states and Hadamard interference metric; phase and state-preparation cost not compiled or benchmarked. No RH or speedup claim.'}
 Path(out).write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('receipt');p.add_argument('out');a=p.parse_args();run(a.receipt,a.out)
