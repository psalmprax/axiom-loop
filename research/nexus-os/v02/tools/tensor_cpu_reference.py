import pathlib,sys,json,random
from axiom_loop.nexusq.scientific.tensor_cpu_backend import Backend,oracle,digest
D=pathlib.Path(__file__).resolve().parents[1]
b=Backend(pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else D/'integration/libgeometry_cpu.so',pathlib.Path(sys.argv[2]).resolve() if len(sys.argv)>2 else D/'integration/geometry_cpu_base.rs');rows=[];r=random.Random(9202701)
for n in (8,16,31,64):
 for batch in (1,8,64):
  for kind in ('random','proportional','sparse'):
   m=32;w=[[r.randrange(-9,10) for j in range(n)] for i in range(m)]
   if kind=='proportional':w=[[v*(i%3+1) for v in w[i%3]] for i in range(m)]
   elif kind=='sparse':w=[[v if j==i%n else 0 for j,v in enumerate(row)] for i,row in enumerate(w)]
   x=[[r.randrange(-9,10) for j in range(n)] for i in range(batch)];params={'weights':w,'inputs':x};z=b.dispatch('gtc.matrix_exact',params,digest(params));assert z['verified'] and z['exact_result']==oracle(w,x),z;rows.append({'n':n,'b':batch,'kind':kind,'cpu_route':z['metrics']['cpu_route'],'route':z['metrics']['route'],'outputs':m*batch,'proof':z['proof']})
# Actual two-layer scientific inference against prior scalar backend + integer oracle.
w1=[[r.randrange(-5,6) for _ in range(32)] for _ in range(32)];w2=[[r.randrange(-5,6) for _ in range(32)] for _ in range(6)];x=[[r.randrange(-7,8) for _ in range(32)] for _ in range(64)];params={'weights1':w1,'weights2':w2,'inputs':x};z=b.dispatch('gtc.scientific_inference',params,digest(params));assert z['verified'];h=[[max(0,a) for a in row] for row in oracle(w1,x)];ref=oracle(w2,h);assert z['exact_result']=={'logits':ref,'classes':[row.index(max(row)) for row in ref]};assert z['metrics']['layer1']['cpu_route']==('avx2' if b.cpu_features&1 else 'incumbent_scalar');assert z['metrics']['layer2']['cpu_route']==('avx2' if b.cpu_features&1 else 'incumbent_scalar');
# Explicit malformed and forged descriptor checks.
for params in ({'weights':[[True]],'inputs':[[1]]},{'weights':[[1,2]],'inputs':[[1]]},{'weights':[[1]],'inputs':[[1000001]]}):assert not b.dispatch('gtc.matrix_exact',params,digest(params))['verified']
assert not b.dispatch('gtc.matrix_exact',{'weights':[[1]],'inputs':[[1]]},'0'*64)['verified']
report={'matrix_cases':rows,'matrix_outputs':sum(x['outputs'] for x in rows),'matrix_avx2':sum(x['cpu_route']=='avx2' for x in rows),'inference_outputs':len(ref)*len(ref[0]),'inference_metrics':z['metrics'],'inference_proof':z['proof'],'hostile_refusals':4}
(pathlib.Path(sys.argv[3]) if len(sys.argv)>3 else D/'wrapper-tests.json').write_text(json.dumps(report,indent=2));print('wrapper verified',len(rows),report['matrix_outputs'],'AVX2',report['matrix_avx2'],'inference',report['inference_outputs'])

# Refuse ambiguous request and destructive output alias before native dispatch.
import tempfile,subprocess
with tempfile.TemporaryDirectory() as td:
    request=pathlib.Path(td)/"request.json";output=pathlib.Path(td)/"output.json";params={"weights":[[1]],"inputs":[[2]]}
    request.write_text(json.dumps({"operation":"gtc.matrix_exact","params":params,"input_sha256":digest(params)}));original=request.read_bytes()
    base=[sys.executable,"-m","axiom_loop.nexusq.scientific.tensor_cpu_backend",str(request)]
    opts=["--library",str(pathlib.Path(sys.argv[1]).resolve()),"--source",str(pathlib.Path(sys.argv[2]).resolve())]
    assert subprocess.run(base+[str(request)]+opts,capture_output=True).returncode!=0 and request.read_bytes()==original
    request.write_text('{"operation":"gtc.matrix_exact","operation":"gtc.matrix_exact","params":{},"input_sha256":"x"}')
    assert subprocess.run(base+[str(output)]+opts,capture_output=True).returncode!=0 and not output.exists()
print("strict CLI duplicate/alias refusal PASS")
