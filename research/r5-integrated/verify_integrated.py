"""Independent compositional verifier, with exact one-sparse Z8 oracle.

No import from integrated compiler or phase/reversible proposal algorithms.
Check admitted circuit against full physical wire labels and global phase,
replaying a verified old rewrite and each local monomial block.
"""
import json,argparse,hashlib
from pathlib import Path
from apedp_dyn.vqc_rewrite_verifier import verify_rewrite
from oracle import phase,mul,ONE

def dg(x):return hashlib.sha256(json.dumps(x,separators=(',',':'),sort_keys=True).encode()).hexdigest()
def one_sparse(n,g,start):
    bits=[bool(start&(1<<i)) for i in range(n)];coef=ONE
    for op,*q in g:
        if op=='SWAP':bits[q[0]],bits[q[1]]=bits[q[1]],bits[q[0]]
        elif op=='Y':
            coef=mul(coef,phase(-2 if bits[q[0]] else 2));bits[q[0]]=not bits[q[0]]
        elif op in {'X','CX','CCX'}:
            if all(bits[i] for i in q[:-1]):bits[q[-1]]=not bits[q[-1]]
        elif op in {'CZ','CCZ'}:
            if all(bits[i] for i in q):coef=mul(coef,phase(4))
        elif op in {'Z','S','SDG','T','TDG'}:
            if bits[q[0]]:coef=mul(coef,phase({'Z':4,'S':2,'SDG':-2,'T':1,'TDG':-1}[op]))
        else:raise ValueError('unsupported local gate')
    return sum(int(a)<<i for i,a in enumerate(bits)),coef

def validate_receipt(original,rr):
    n=rr['n'];source=original['gates'];assert dg(source)==rr['source_original_sha256']
    baseline=rr['baseline_gates'];cert=rr['baseline_rewrite']
    if cert:
        verify_rewrite(cert);assert dg(cert)==rr['baseline_rewrite_sha256']
        # Source gate canonically reorders CCX controls (and symmetric gates).
        def canon(g):
            op,*q=g
            if op in ('CZ','CCZ','SWAP'):q.sort()
            if op=='CCX':q=sorted(q[:-1])+q[-1:]
            return [op,*q]
        assert [canon(g) for g in source]==cert['source']
        prefix=cert['selected'];suffix=baseline[len(prefix):];assert baseline[:len(prefix)]==prefix
        expected=[0]*n
        for q,p in enumerate(cert['output_permutation']):expected[p]=1<<q
        assert all(g[0] in ('CX','SWAP') for g in suffix)
        assert all(one_sparse(n,suffix,1<<q)==(expected[q],ONE) for q in range(n))
    else:assert baseline==source
    if not rr['admitted']:
        assert baseline==rr['gates'] and rr['global_phase']==0
        return {'raw_basis_checks_unique':0,'raw_basis_checks_with_reuse':0,'barriers':0}
    p=0;i=0;total=0;unique=0;checks=0;cache={}
    output=rr['gates'];globalq=ONE
    for b in rr['blocks']:
        # H barriers appear unchanged and in original order.
        while i<len(baseline) and baseline[i][0]=='H':
            assert baseline[i]==output[p];i+=1;p+=1;checks+=1
        ns=b['source_gates'];no=b['chosen_gates'];before=baseline[i:i+ns];after=output[p:p+no]
        assert len(before)==ns and len(after)==no
        wires=b['wires'];m={q:j for j,q in enumerate(wires)}
        assert sorted(set(q for _,*qs in before for q in qs))==wires
        def local(g):return [[op,*(m[q] for q in qs)] for op,*qs in g]
        src=local(before);dst=local(after);assert dg(src)==b['source_sha256'];i+=ns;p+=no
        key=dg([len(wires),src,dst]);k=len(wires);total+=1<<k
        if key not in cache:
            # Infer global phase from exact first basis action; verify on every basis.
            z,ca=one_sparse(k,src,0);y,cb=one_sparse(k,dst,0);assert z==y
            candidates=[phase(a) for a in range(8) if mul(cb,phase(a))==ca];assert len(candidates)==1
            gphase=candidates[0]
            for x in range(1<<k):
                a,ac=one_sparse(k,src,x);o,oc=one_sparse(k,dst,x);assert a==o and ac==mul(oc,gphase)
            cache[key]=gphase;unique+=1<<k
        globalq=mul(globalq,cache[key])
    assert baseline[i:]==output[p:] and all(g[0]=='H' for g in baseline[i:])
    checks+=len(baseline)-i
    assert globalq==phase(rr['global_phase'])
    return {'raw_basis_checks_unique':unique,'raw_basis_checks_with_reuse':total,'barriers':checks}
if __name__=='__main__':
    p=Path(__file__).parent;rows=[]
    for f in json.loads((p/'fixtures.json').read_text()):
        r=json.loads((p/(f['name']+'.receipt.json')).read_text());o=validate_receipt(f,r);rows.append({'name':f['name'],**o});print(rows[-1],flush=True)
    (p/'independent-verification.json').write_text(json.dumps(rows,indent=2)+'\n')
