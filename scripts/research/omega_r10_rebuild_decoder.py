"""Reproduce the exact complete R10 decoder from pinned R4, R8 and R9 lineage.
Keep the installed R8 alternative wherever better; then regenerate global R9
clean identities. No source or incumbent is overwritten.
"""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
from axiom_gtc.omega_tensor_roadmap import alternate_tower_terms
from axiom_gtc.omega_dataflow_frames import compile_shared
from scientia_x.omega_field_isotopy import discover
from omega_r9_prune_clean import sha,parse

def check_columns(src,dst,rows):
    _,counts,reg,secs,nq=parse(src);_,cc,reg2,ss,nq2=parse(dst)
    if nq!=nq2 or reg!=reg2:raise ValueError('register mismatch')
    op=np.memmap(src,dtype='u1',mode='r',offset=secs[1][0],shape=(counts[0],))
    arity={1:0,2:3,3:3,4:3,5:2,6:2,7:1}
    offsets={k:[] for k in range(1,8)};last=0;ord=[0]*4
    def add(lo,hi):
        for i in range(lo,hi,1<<22):
            a=op[i:min(hi,i+(1<<22))]&48
            for j in (1,2,3):ord[j]+=int(np.count_nonzero(a==j*16))
    for row in rows:
        l,r=row['start'],row['end'];add(last,l);before=ord.copy();add(l,r);fields={k:[] for k in offsets}
        for o,q in row['replacement']:
            fields[1].append(o)
            for k,v in zip({1:[7],2:[5,6],3:[2,3,4]}[len(q)],q):fields[k].append(v)
        for k,a in arity.items():offsets[k].append((l if k==1 else before[a],r if k==1 else ord[a],fields[k]))
        last=r
    with src.open('rb') as f,dst.open('rb') as g:
        f.seek(104);g.seek(104)
        if f.read(reg-104)!=g.read(reg2-104):raise ValueError('register bytes')
        for k,(off,n) in sorted(secs.items()):
            w=1 if k==1 else 4;f.seek(off);g.seek(ss[k][0]);at=total=0
            def same(length):
                if length<0:raise ValueError('overlap')
                for i in range(0,length,1<<22):
                    size=min(length-i,1<<22)
                    if f.read(size)!=g.read(size):raise ValueError('retained bytes')
            for l,r,values in offsets.get(k,[]):
                same(l*w-at);total+=l*w-at;f.seek((r-l)*w,1);at=r*w
                data=np.asarray(values,dtype='u1' if w==1 else '<u4').tobytes()
                if g.read(len(data))!=data:raise ValueError('replacement bytes')
                total+=len(data)
            same(n-at);total+=n-at
            if total!=ss[k][1]:raise ValueError('column size')

def run(root,archive,models,receipt,manifest,output,proof):
    sys.path.insert(0,str(root/'r7'))
    import splice_exact
    from dqi_region_anf import extract
    base=archive/'r4-candidate.kmb';r8=archive/'r8.kmb';r9=archive/'r9.kmb'
    old=json.loads((root/'r8-splice.json').read_text());prune=json.loads((root/'r9.json').read_text())
    for p,h in ((base,old['source_sha256']),(r8,old['candidate_sha256']),(r9,prune['candidate_sha256'])):
        if sha(p)!=h:raise ValueError('source lineage')
    audit=json.loads(receipt.read_text())
    if sha(models)!=audit['source_models_sha256']:raise ValueError('models')
    model={x['start']:x for x in json.loads(models.read_text())}
    portfolio={(r['start'],r['end']):r for r in json.loads(manifest.read_text())['regions'] if r.get('accepted')}
    if sum(e-s-len(r['replacement']) for (s,e),r in portfolio.items())!=old['operations_saved']:raise ValueError('R8 manifest count')
    check_columns(base,r8,sorted(portfolio.values(),key=lambda x:x['start']))
    missing=[(p['start'],p['end']) for p in audit['rows'] if (p['start'],p['end']) not in portfolio]
    direct={s:sum(o==49 for o,_ in g) for s,e,_,g in extract(base,missing)}
    decisions=[]
    for p in audit['rows']:
        s,e=p['start'],p['end'];m=model[s]['model'];n=len(m['tensor']);qs=m['a']+m['b']+m['t']
        terms=alternate_tower_terms(discover(m['tensor']),chart=p['chart']);gates=compile_shared(n,n,terms,policy='original',seed=4813)
        new=[(33 if op=='CX' else 49,[qs[j] for j in q]) for op,*q in gates]+model[s]['tail']
        if hashlib.sha256(json.dumps(new,separators=(',',':')).encode()).hexdigest()!=p['replacement_sha256']:raise ValueError('proposal digest')
        prior=portfolio.get((s,e));old_len=len(prior['replacement']) if prior else e-s
        ccx=prior['source_ccx'] if prior else direct[s]
        ok=len(new)<old_len and sum(o==49 for o,_ in new)<=ccx
        if ok:portfolio[s,e]=dict(start=s,end=e,accepted=True,replacement=new,source_ccx=ccx)
        decisions.append(dict(start=s,end=e,installed_R8_ops=old_len,proposal_ops=len(new),accepted=ok))
    rows=sorted(portfolio.values(),key=lambda x:x['start'])
    if any(a['end']>b['start'] for a,b in zip(rows,rows[1:])):raise ValueError('portfolio overlap')
    merged=output.parent/'r10-rebuilt-manifest.json';merged.write_text(json.dumps({'regions':rows},separators=(',',':'))+'\n')
    sp=output.parent/'r10-rebuilt-splice.json';orig=sys.argv
    if output.exists():raise ValueError('output exists')
    sys.argv=['splice_exact',str(base),str(merged),str(output),str(sp)]
    try:splice_exact.main()
    finally:sys.argv=orig
    check_columns(base,output,rows)
    result={'status':'EXACT_R4_COMBINED_PORTFOLIO_READBACK','source_sha256':sha(base),'candidate_sha256':sha(output),'r8_installed_manifest_readback':True,'r9_baseline_sha256':sha(r9),'proposals':len(decisions),'accepted':sum(r['accepted'] for r in decisions),'retained':len(decisions)-sum(r['accepted'] for r in decisions),'net_preprune_saved_vs_r8':sum(r['installed_R8_ops']-r['proposal_ops'] for r in decisions if r['accepted']),'rows':decisions,'splice':json.loads(sp.read_text())}
    proof.write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items() if k!='rows'},flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('root','archive','models','receipt','manifest','output','proof'):p.add_argument(name,type=Path)
    a=p.parse_args();run(a.root.resolve(),a.archive.resolve(),a.models,a.receipt,a.manifest,a.output,a.proof)
