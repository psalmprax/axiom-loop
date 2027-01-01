"""Fresh process timings include true new process startup plus actual kernel wall."""
import pathlib,json,subprocess,time,statistics
p=pathlib.Path(__file__).parent
rows=json.loads((p/'receipt.json').read_text())['rows']
cases=[r for r in rows if r['sweeps']==16 and r['name'] in ('off-axis','fresh1-1','fresh1-11','bell-singlet','fresh2-1','fresh2-11')]
out=[]
for case in cases:
    args=[case['width'],16,len(case['terms'])]
    for op,k in case['terms']:args.extend([op,k&0xffffffff])
    for i in range(7):
        for which in ((0,1) if i%2 else (1,0)):
            t=time.perf_counter_ns()
            v=subprocess.check_output([str(p/'vqe-cold'),str(which),*map(str,args)],text=True)
            wall=time.perf_counter_ns()-t
            internal,e,evals=map(int,v.split())
            r=case['baseline' if which==0 else 'challenger'];assert e==r[0] and evals==r[3]
            out.append(dict(name=case['name'],width=case['width'],which=which,process_wall_ns=wall,kernel_ns=internal))
summary={}
for w in (1,2):
    summary[str(w)]={}
    for k in ('process_wall_ns','kernel_ns'):
        v=[statistics.median(r[k] for r in out if r['width']==w and r['which']==i) for i in (0,1)]
        summary[str(w)][k]={'baseline':v[0],'challenger':v[1],'speedup':v[0]/v[1]}
print(json.dumps(summary,indent=2))
(p/'cold_receipt.json').write_text(json.dumps({'scope':'one new process per invocation; wall includes process launch; internal excludes parse/launch','rows':out,'summary':summary},indent=2)+'\n')
