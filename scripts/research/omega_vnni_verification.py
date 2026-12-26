import json,statistics,time,hashlib,os,torch
from pathlib import Path
from axiom_gtc.mixed_precision import MixedLinear
from axiom_gtc.residual_int8 import ResidualInt8
from axiom_gtc.packed_prefill import PackedPrefill
torch.set_num_threads(1);torch.set_float32_matmul_precision('highest');torch.manual_seed(77)
lib=os.environ['GTC_NATIVE_LIBRARY']; rows=[]
for n,o in ((256,256),(1024,1024),(2048,1024)):
 w=torch.randn(o,n)*.02; a,b=torch.randn(8,n),torch.randn(9,n); p=MixedLinear(w,a,b,atol=.03,rtol=.03)
 native=ResidualInt8(p,lib,activation_atol=.02,min_rows=1); packed=PackedPrefill(p,lib)
 for r in (1,16,32,63):
  x=torch.randn(r,n); ref=p.apply(x); full=x@w.T; y,info=native.apply_with_report(x)
  assert info.get('isa')=='avx512vnni',info
  torch.testing.assert_close(y,ref,rtol=0,atol=info['real_residual_bound']+2e-5)
  torch.testing.assert_close(packed.apply(x),ref,atol=2e-4,rtol=3e-4)
  f={'native':native.apply_with_report,'packed':packed.apply,'reference':p.apply,'original_dense':lambda x:x@w.T};ts={k:[] for k in f};keys=list(f)
  for fn in f.values():
   for _ in range(3):fn(x)
  for i in range(31):
   for k in keys[i%len(keys):]+keys[:i%len(keys)]:
    start=time.perf_counter_ns();z=f[k](x);ts[k].append(time.perf_counter_ns()-start)
    if k=='native':
     yy,route=z;assert route.get('isa')=='avx512vnni';torch.testing.assert_close(yy,ref,rtol=0,atol=route['real_residual_bound']+2e-5)
    elif k=='original_dense':torch.testing.assert_close(z,full,atol=0,rtol=0)
    else:torch.testing.assert_close(z,ref,atol=2e-4,rtol=3e-4)
  med={k:statistics.median(v) for k,v in ts.items()};rows.append(dict(shape=[r,n,o],route=info,precision_rows=p.counts,median_ns=med,p95_ns={k:sorted(v)[29] for k,v in ts.items()},max_abs_error_vs_quantized=float((y-ref).abs().max()),max_abs_error_vs_original=float((y-full).abs().max()),samples_per_route=31,logical_weight_bytes=p.storage_bytes)); print(rows[-1],flush=True)
Path(os.environ['VNNI_REPORT']).write_text(json.dumps(dict(library_sha256=hashlib.sha256(Path(lib).read_bytes()).hexdigest(),torch=torch.__version__,amx_available=bool(native._amx()),gpu_available=torch.cuda.is_available(),cases=rows),indent=2))
