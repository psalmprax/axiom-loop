"""Independent dense coherent HHL transfer plus matched exact frozen-R12 native replay."""
import ctypes as C, hashlib, json, pathlib, numpy as np, random, time, statistics
P=pathlib.Path(__file__).resolve().parent
lib=C.CDLL(str(P/'libhhl-r13.so'))
for fn in [lib.nx_hhl_opt,lib.nx_hhl_r12]:fn.argtypes=[C.POINTER(C.c_uint32),C.c_size_t,C.POINTER(C.c_int64)];fn.restype=C.c_uint32
lib.nx_hhl_bench.argtypes=[C.POINTER(C.c_uint32),C.c_size_t,C.c_size_t,C.c_uint32];lib.nx_hhl_bench.restype=C.c_int64
s=1/np.sqrt(2);charts=[np.eye(2,dtype=complex),s*np.array([[1,1],[1,-1]],complex),s*np.array([[1,1],[1j,-1j]],complex)];inputs=[np.array(x,complex) for x in ([1,0],[0,1],[s,s],[s,-s],[s,1j*s],[s,-1j*s])]
qft=np.exp(2j*np.pi*np.outer(np.arange(4),np.arange(4))/4)/2;h=np.array([[1,1],[1,-1]])*s;wh=np.kron(h,h);identity=np.eye(2,dtype=complex);A2=lambda x:np.kron(np.eye(2),np.kron(x,identity));cols=[0,1,8,9]
def circuits(v,l):
 a=v@np.diag(l)@v.conj().T;evals,evecs=np.linalg.eigh(a)
 phase_evolve=np.zeros((16,16),complex);e=np.zeros((16,16),complex)
 for anc in range(2):
  for clk in range(4):
   i=8*anc+2*clk;phase_evolve[i:i+2,i:i+2]=evecs@np.diag(np.exp(2j*np.pi*evals*clk/4))@evecs.conj().T
   for q in range(2):e[8*anc+2*(clk^l[q])+q,i+q]=1
 assert np.array_equal(e@e,np.eye(16))
 def rot(active):
  r=np.zeros((16,16),complex)
  for clk in range(4):
   ratio=1/clk if clk in active else 0;c=np.sqrt(1-ratio*ratio)
   for q in range(2):
    i=2*clk+q;r[i,i]=r[i+8,i+8]=c;r[i+8,i]=ratio;r[i,i+8]=-ratio
  return r
 qpe=A2(qft.conj().T)@phase_evolve@A2(wh);basis=np.kron(np.eye(8),v);enc=basis@e@basis.conj().T;r12=qpe.conj().T@rot({1,2,3})@qpe;r13=basis@e@rot(set(l))@e@basis.conj().T
 return a,qpe,enc,r12,r13

def invoke(fn,args):
 arr=(C.c_uint32*max(1,len(args)))(*args);out=(C.c_int64*16)(*([123456789]*16));r=fn(arr,len(args),out);return r,list(out)
def counts(b,l0,l1):
 # Strong QPE baseline: shared system basis change on both ends, virtual
 # wire swaps free, skip rotations on unused eigenphase labels. Native R12
 # direct dense code has those rotations too but omit for fair conservative model.
 basis_h=0 if b==0 else 2;basis_phase=2 if b==2 else 0
 prior={'H':8+basis_h,'phase':basis_phase+2*sum(bool((l0*j)%4) for j in (1,2)),'controlled_phase':2+2*sum(bool(((l1-l0)*j)%4) for j in (1,2)),'X':0,'CX':0,'SWAP':0,'controlled_reciprocal':len({l0,l1}),'ancilla':1,'clock':2,'system':1}
 new={'H':basis_h,'phase':basis_phase,'controlled_phase':0,'X':2*l0.bit_count(),'CX':2*(l0^l1).bit_count(),'SWAP':0,'controlled_reciprocal':len({l0,l1}),'ancilla':1,'clock':2,'system':1}
 def gates(x):return sum(x[k] for k in ('H','phase','controlled_phase','X','CX','SWAP','controlled_reciprocal'))
 return prior,new,gates(prior),gates(new)
rows=[];cases=[];max_error=0.;stage_gap=0.;whole_gap=0.;rand_gap=0.;gate_old=gate_new=0;all_old={};all_new={};rng=np.random.default_rng(20270101317);max_leak=0.
for bi,v in enumerate(charts):
 for l0 in range(1,4):
  for l1 in range(1,4):
   a,qpe,enc,old,new=circuits(v,[l0,l1]);stage_gap=max(stage_gap,float(np.max(abs(qpe[:,cols]-enc[:,cols]))));whole_gap=max(whole_gap,float(np.max(abs(old[:,cols]-new[:,cols]))));assert stage_gap<1e-12 and whole_gap<1e-12
   for t in range(8):
    x=rng.normal(size=4)+1j*rng.normal(size=4);x/=np.linalg.norm(x);full=np.zeros(16,complex);full[cols]=x;rand_gap=max(rand_gap,float(np.max(abs(old@full-new@full))));assert rand_gap<1e-12
   oc,nc,og,ng=counts(bi,l0,l1);assert ng<og;gate_old+=og;gate_new+=ng
   for k,vv in oc.items():all_old[k]=all_old.get(k,0)+vv
   for k,vv in nc.items():all_new[k]=all_new.get(k,0)+vv
   rows.append({'basis':bi,'eigenvalues':[l0,l1],'r12_strong_gate_model':oc,'r13_gate_model':nc,'r12_primitives':og,'r13_primitives':ng})
   for inp,b in enumerate(inputs):
    args=[bi,l0,l1,inp];r12,x12=invoke(lib.nx_hhl_r12,args);r13,x13=invoke(lib.nx_hhl_opt,args);assert r12==r13==0 and x12==x13,(args,x12,x13)
    initial=np.zeros(16,complex);initial[:2]=b;psi=old@initial;opt=new@initial;assert np.max(abs(psi-opt))<1e-12
    success=np.vdot(psi[8:],psi[8:]).real;clock=np.vdot(psi.reshape(2,4,2)[:,1:,:],psi.reshape(2,4,2)[:,1:,:]).real;max_leak=max(max_leak,clock);cond=psi[8:10]/np.sqrt(success);x=np.linalg.solve(a,b);p=np.vdot(x,x).real;x=x/np.sqrt(p)
    assert np.max(abs(x-cond))<1e-12 and abs(p-success)<1e-12
    expected=np.array([success,cond[0].real,cond[0].imag,cond[1].real,cond[1].imag,x[0].real,x[0].imag,x[1].real,x[1].imag,clock,np.max(abs(x-cond)),abs(np.vdot(psi,psi).real-1)])
    delta=float(np.max(abs(np.array(x13[4:])/1e9-expected)));assert delta<=5.0001e-10;max_error=max(max_error,delta);cases.append({'args':args,'receipt':x13})
controls=[[],[0],[0,1,2],[0,1,2,0,9],[3,1,2,0],[0,0,2,0],[0,4,2,0],[0,1,0,0],[0,1,4,0],[0,1,2,6],[4294967295,1,2,0],[0,4294967295,2,0]]
for args in controls:
 old=invoke(lib.nx_hhl_r12,args);new=invoke(lib.nx_hhl_opt,args);assert old==new and new[0]!=0 and new[1]==[123456789]*16
# matched in-process benchmark: same frozen 162 inputs, permutation each repeat,
# black-box output accumulator; alternate order to avoid systematic warm bias.
rng2=random.Random(8222027);times=[[],[]];rounds=128;hsh=[]
for rep in range(9):
 panel=[r['args'] for r in cases];rng2.shuffle(panel);flat=(C.c_uint32*(len(panel)*4))(*(x for a in panel for x in a));results={}
 for which in ([0,1] if rep%2==0 else [1,0]):
  st=time.perf_counter();val=lib.nx_hhl_bench(flat,len(panel),rounds,which);times[which].append(time.perf_counter()-st);results[which]=val
 assert results[0]==results[1];hsh.append(results[0])
med=[statistics.median(v) for v in times]
report={'schema':'nexus.r13.hhl.coherent-encoding.v1','r12_source_sha256':hashlib.sha256((P/'r12_algorithm.rs').read_bytes()).hexdigest(),'r13_source_sha256':hashlib.sha256((P/'algorithm.rs').read_bytes()).hexdigest(),'host_binary_sha256':hashlib.sha256((P/'libhhl-r13.so').read_bytes()).hexdigest(),'guest_archive_sha256':hashlib.sha256((P/'hhl-r13-guest.a').read_bytes()).hexdigest(),'exact_r12_receipts':len(cases),'exact_fields':16*len(cases),'independent_reference_fields':12*len(cases),'hostile_unchanged_refusals':len(controls),'coherent_encoder_basis_columns':27*4,'full_pipeline_basis_columns':27*4,'arbitrary_complex_reachable_states':27*8,'full_state_entries_per_basis_arm':27*4*16,'max_coherent_encoder_diff':stage_gap,'max_full_pipeline_diff':whole_gap,'max_random_full_state_diff':rand_gap,'max_clock_leak_probability':float(max_leak),'max_fixed_point_error':max_error,'gate_model_families':27,'strong_baseline_primitives':gate_old,'candidate_primitives':gate_new,'gate_count_reduction_fraction':1-gate_new/gate_old,'strong_baseline_components':all_old,'candidate_components':all_new,'benchmark':{'rounds_per_replicate':rounds,'repetitions':9,'calls_per_replicate':len(cases)*rounds,'r12_seconds':times[0],'r13_seconds':times[1],'median_r12':med[0],'median_r13':med[1],'median_speedup':med[0]/med[1],'matched_checksums':hsh},'scope':'Known exact SPD eigenphase charts; initialized zero clock + reachable subspace only; abstract gate model with common reciprocal rotations and virtual swaps. Classical CPU host timing includes verification; no hardware gate depth/T-count or generic HHL advantage.','physical_execution':False}
(P/'reference.json').write_text(json.dumps(report,indent=2)+'\n');(P/'gate-model.json').write_text(json.dumps(rows,indent=2)+'\n');(P/'cases.json').write_text(json.dumps(cases,indent=2)+'\n');print(json.dumps(report,indent=2))
