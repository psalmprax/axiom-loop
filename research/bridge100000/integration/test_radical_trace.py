"""Exact larger circuit regressions with local matrix proof and independent dense statevector."""
from pathlib import Path
import json,itertools,random,copy
import sympy as sp
from test_radical import spec,embed,enc_sym
from radical_bridge import born,ob,digest
from radical_trace import certify_trace,verify_trace
P=Path(__file__).parent
def main():
    rows=[];rng=random.Random(301224);tamper=0
    for i in range(12):
        n=4+i%2;g=[]
        for q in range(n):g.append(('H',q));g.append(('T' if (q+i)%2 else 'Tdg',q))
        for q in range(n-1):g.append(('CX',q,q+1));g.append(('Z',q))
        for j in range(3):g.append((rng.choice(['X','Z','T','Tdg','S','H']),rng.randrange(n)))
        inp=tuple(rng.randrange(2)for _ in range(n));s=spec(n,g,inp)
        c=certify_trace(s);b=born(c['output']);assert b['total_before_normalization']==['1','0']
        v=sp.zeros(1<<n,1);v[sum(x<<(n-1-i)for i,x in enumerate(inp))]=1
        for gate in g:v=sp.simplify(embed(n,gate)*v)
        assert c['output']['values']==[enc_sym(x)for x in v]
        assert b['values']==[enc_sym(sp.simplify(x*sp.conjugate(x)))[:2]for x in v]
        if i<4:
            bad=copy.deepcopy(c);bad['trace'][0]['bucket']=[];bad['certificate_sha256']=digest({k:v for k,v in bad.items()if k!='certificate_sha256'});assert not verify_trace(s,bad);tamper+=1
        rows.append({'n':n,'gates':g,'input':inp,'global_assignments':2**len(s['variables']),'max_local_assignments':c['maximum_local_assignments'],'trace_ops':c['local_scalar_ops'],'spec':s,'certificate':c,'all_amplitudes_exact':True})
        print(i,n,'global',2**len(s['variables']),'local',c['maximum_local_assignments'],flush=True)
    out={'cases':len(rows),'all_above_original_direct_cap':all(r['global_assignments']>20000 for r in rows),'max_global_assignments':max(r['global_assignments']for r in rows),'max_local_assignments':max(r['max_local_assignments']for r in rows),'tamper_refusals':tamper,'rows':rows}
    (P/'radical-trace-receipt.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='rows'})
if __name__=='__main__':main()
