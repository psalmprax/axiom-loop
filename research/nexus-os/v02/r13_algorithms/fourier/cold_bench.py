"""Fresh cold-process matched panel, separate in-function and whole-process clocks."""
import subprocess,random,json,time
r=random.Random(20270101513)
rows=[]
for n in range(1,9):
    for kind in ('qft','qpe_nondyadic','qpe_dyadic'):
        for i in range(12):
            size=1<<n
            den=r.randrange(3,65536,2)
            args=[n,r.randrange(size),i%2,r.randrange(size)] if kind=='qft' else ([n,r.randrange(size),size] if kind.endswith('_dyadic') else [n,r.randrange(1,den),den])
            d={}
            for arm in (('old','new') if i%2==0 else ('new','old')):
                st=time.perf_counter_ns()
                d[arm+'_call_ns']=int(subprocess.check_output(['./fourier-bench',arm,kind.split('_')[0],*map(str,args)]))
                d[arm+'_process_ns']=time.perf_counter_ns()-st
            rows.append(dict(kind=kind,width=n,args=args,**d))
open('cold.json','w').write(json.dumps(rows,indent=2))
