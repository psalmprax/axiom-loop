import pathlib,sys,random,json,subprocess,tempfile
from axiom_loop.nexusq.scientific.tensor_wide_backend import Backend,exact,digest
lib,src,outpath=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:]);D=outpath.parent;D.mkdir(parents=True,exist_ok=True);b=Backend(lib,src);r=random.Random(921007);rows=[]
for m,n,batch in ((8,8,2),(32,64,32),(128,95,32),(129,133,64),(256,256,16)):
 for mag in (11,2000,32768,1000000):
  w=[[r.randint(-mag,mag) for _ in range(n)] for _ in range(m)];x=[[r.randint(-mag,mag) for _ in range(n)] for _ in range(batch)];p={'weights':w,'inputs':x};z=b.dispatch('gtc.matrix_exact_wide',p,digest(p));assert z['verified'] and z['exact_result']==exact(w,x);rows.append({'m':m,'n':n,'b':batch,'mag':mag,'route':z['metrics']['route'],'outputs':m*batch,'proof':z['proof']})
w1=[[r.randint(-9,9) for _ in range(128)] for _ in range(128)];w2=[[r.randint(-9,9) for _ in range(128)] for _ in range(7)];x=[[r.randint(-9,9) for _ in range(128)] for _ in range(32)];p={'weights1':w1,'weights2':w2,'inputs':x};z=b.dispatch('gtc.scientific_inference_wide',p,digest(p));assert z['verified'];h=[[max(0,v) for v in row] for row in exact(w1,x)];ref=exact(w2,h);assert z['exact_result']=={'logits':ref,'classes':[v.index(max(v)) for v in ref]}
for p in ({'weights':[[True]],'inputs':[[1]]},{'weights':[[1,2]],'inputs':[[1]]},{'weights':[[1]],'inputs':[[1000001]]},{'weights':[[1]]*257,'inputs':[[1]]}):assert not b.dispatch('gtc.matrix_exact_wide',p,digest(p))['verified']
p={'weights1':[[1000000]],'weights2':[[1]],'inputs':[[1000000]]};assert not b.dispatch('gtc.scientific_inference_wide',p,digest(p))['verified'];assert not b.dispatch('gtc.matrix_exact_wide',{'weights':[[1]],'inputs':[[1]]},'0'*64)['verified']
# Actual CLI entrypoint on a 128×128 dense small integer request.
p={'weights':w1,'inputs':x};(D/'request.json').write_text(json.dumps({'operation':'gtc.matrix_exact_wide','params':p,'input_sha256':digest(p)}));out=D/'result.json';assert subprocess.run([sys.executable,'-m','axiom_loop.nexusq.scientific.tensor_wide_backend',str(D/'request.json'),str(out),'--library',str(lib),'--source',str(src)]).returncode==0;zcli=json.loads(out.read_text());assert zcli['verified'] and zcli['exact_result']==exact(w1,x)
report={'matrix_cases':rows,'matrix_outputs':sum(v['outputs'] for v in rows),'inference_outputs':len(ref)*len(ref[0]),'inference_metrics':z['metrics'],'inference_proof':z['proof'],'hostile_refusals':6,'cli_outputs':len(zcli['exact_result'])*len(zcli['exact_result'][0])};outpath.write_text(json.dumps(report,indent=2));print('matrix',len(rows),report['matrix_outputs'],'inference',report['inference_outputs'],'CLI',report['cli_outputs'])

# Prove destructive output aliases and duplicate keys are refused.
with tempfile.TemporaryDirectory() as td:
    request=pathlib.Path(td)/"request.json";output=pathlib.Path(td)/"output.json";params={"weights":[[1]],"inputs":[[2]]}
    request.write_text(json.dumps({"operation":"gtc.matrix_exact_wide","params":params,"input_sha256":digest(params)}));original=request.read_bytes()
    base=[sys.executable,"-m","axiom_loop.nexusq.scientific.tensor_wide_backend",str(request)];opts=["--library",str(lib),"--source",str(src)]
    assert subprocess.run(base+[str(request)]+opts,capture_output=True).returncode!=0 and request.read_bytes()==original
    request.write_text('{"operation":"gtc.matrix_exact_wide","operation":"gtc.matrix_exact_wide","params":{},"input_sha256":"x"}')
    assert subprocess.run(base+[str(output)]+opts,capture_output=True).returncode!=0 and not output.exists()
print("strict CLI duplicate/alias refusal PASS")
