"""Independent dense 16-dimensional HHL transfer and classical solve oracle."""
import ctypes as C, hashlib, json, pathlib, numpy as np
P=pathlib.Path(__file__).resolve().parent
lib=C.CDLL(str(P/'libhhl.so'));lib.nx_hhl_test.argtypes=[C.POINTER(C.c_uint32),C.c_size_t,C.POINTER(C.c_int64)];lib.nx_hhl_test.restype=C.c_uint32
s=1/np.sqrt(2);charts=[np.eye(2,dtype=complex),s*np.array([[1,1],[1,-1]],complex),s*np.array([[1,1],[1j,-1j]],complex)];inputs=[np.array(x,complex) for x in ([1,0],[0,1],[s,s],[s,-s],[s,1j*s],[s,-1j*s])]
qft=np.exp(2j*np.pi*np.outer(np.arange(4),np.arange(4))/4)/2
h=np.array([[1,1],[1,-1]])*s;wh=np.kron(h,h)
identity=np.eye(2,dtype=complex)
A2=lambda x:np.kron(np.eye(2),np.kron(x,identity))
def dense(v,l,b):
 a=v@np.diag(l)@v.conj().T
 evals,evecs=np.linalg.eigh(a)
 init=np.zeros(16,complex);init[:2]=b
 phase_evolve=np.zeros((16,16),complex)
 for anc in range(2):
  for clk in range(4):
   # independent joint evolution U^clock through eigensystem (not individual controlled powers)
   u=evecs@np.diag(np.exp(2j*np.pi*evals*clk/4))@evecs.conj().T;i=8*anc+2*clk;phase_evolve[i:i+2,i:i+2]=u
 ang=np.zeros((16,16),complex)
 for clk in range(4):
  ratio=0 if clk==0 else 1/clk;c=np.sqrt(1-ratio*ratio)
  for q in range(2):
   i=2*clk+q;ang[i,i]=ang[i+8,i+8]=c;ang[i+8,i]=ratio;ang[i,i+8]=-ratio
 qpe=A2(qft.conj().T)@phase_evolve@A2(wh)
 psi=qpe.conj().T@ang@qpe@init
 success=np.vdot(psi[8:],psi[8:]).real;clock=np.vdot(psi.reshape(2,4,2)[:,1:,:],psi.reshape(2,4,2)[:,1:,:]).real
 cond=psi[8:10]/np.sqrt(success);x=np.linalg.solve(a,b);p=np.vdot(x,x).real;x=x/np.sqrt(p)
 assert np.max(np.abs(x-cond))<1e-12 and abs(p-success)<1e-12 and clock<1e-12
 return [success,cond[0].real,cond[0].imag,cond[1].real,cond[1].imag,x[0].real,x[0].imag,x[1].real,x[1].imag,clock,np.max(abs(x-cond)),abs(np.vdot(psi,psi).real-1)]
def invoke(args):
 arr=(C.c_uint32*max(1,len(args)))(*args);out=(C.c_int64*16)(*([123456789]*16));r=lib.nx_hhl_test(arr,len(args),out);return r,list(out)
count=0;worst=0.;rows=[]
for bi,v in enumerate(charts):
 for l0 in range(1,4):
  for l1 in range(1,4):
   for i,b in enumerate(inputs):
    a=[bi,l0,l1,i];r,o=invoke(a);assert r==0 and o[:4]==a
    expected=np.array(dense(v,[l0,l1],b));delta=np.max(abs(np.array(o[4:])/1e9-expected));assert delta<=5.0001e-10,(a,delta,o,expected)
    worst=max(worst,float(delta));count+=1
    if a in ([0,1,2,2],[1,1,2,0],[2,1,3,4]):rows.append({'args':a,'out':o})
controls=[[],[0],[0,1,2],[0,1,2,0,9],[3,1,2,0],[0,0,2,0],[0,4,2,0],[0,1,0,0],[0,1,4,0],[0,1,2,6],[4294967295,1,2,0],[0,4294967295,2,0]]
for args in controls:
 r,o=invoke(args);assert r and o==[123456789]*16
receipt={'schema':'nexus.r12.hhl.reference.v1','source_sha256':hashlib.sha256((P/'algorithm.rs').read_bytes()).hexdigest(),'host_binary_sha256':hashlib.sha256((P/'libhhl.so').read_bytes()).hexdigest(),'guest_archive_sha256':hashlib.sha256((P/'hhl-guest.a').read_bytes()).hexdigest(),'fresh_cases':count,'independent_dense_state_dimension':16,'joint_conditional_real_fields':12*count,'max_fixed_point_error':worst,'hostile_refusals_unchanged_output':len(controls),'representative_results':rows,'physical_execution':False}
(P/'reference.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
