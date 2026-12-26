"""Complete KMB-v2 binary splice of independently certified chart windows.

This materializes full logical interfaces at patch boundaries. Therefore it
does NOT claim global qubit reduction: header and all registers are
preserved. The input source is pinned by digest; patches must be exact
nonoverlapping intervals, and each patch is independently symbolically
and differentially checked before serialization. No original file changed.
"""
import argparse,hashlib,struct,json,os,sys,subprocess,tempfile
from pathlib import Path
import numpy as np
from axiom_gtc.omega_quadratic_decoder import synthesize_decoder
from apedp_dyn.omega_chart_certificate import verify_chart,check_affine_entry,verify_decoder
from axiom_gtc.omega_chart_compiler import cost,compile_chart

NAMES={'NEG':0,'POP_CONDITION':1,'PUSH_CONDITION':129,'Z':16,'X':17,'CZ':32,'CX':33,'SWAP':34,
       'CCZ':48,'CCX':49,'CSWAP':50,'BIT_STORE0':64,'BIT_STORE1':65,'BIT_INVERT':66,'HMR':80}
SOURCE_HASH='a09c7289acd119a4d3832e0ae4a79a65904a2b798942966f1cbf2a56bd21f6b3'
def digest(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def unpack(path):
    with open(path,'rb') as f:
        h=f.read(104);version,nq,nb,nr,*counts=struct.unpack_from('<4I9Q',h,16)
        if version!=2 or len(h)!=104:raise ValueError('KMB v2 required')
        regs=[]
        for _ in range(nr):
            k,n=struct.unpack('<QQ',f.read(16))
            if k!=0:raise ValueError('register header')
            regs.append(f.read(n))
        sections={};size=os.fstat(f.fileno()).st_size
        while f.tell()<size:
            k,n=struct.unpack('<QQ',f.read(16));sections[k]=(f.tell(),n);f.seek(n,1)
        if f.tell()!=size or set(sections)!=set(range(1,12)):raise ValueError('section layout')
        return h,nq,nb,nr,counts,regs,sections
def full_patch(n,entry,source,compiled):
    """Emit a literal full-width wrapper around a certified compressed body.
    Clear omitted coordinates by exact entry XOR, execute on kept physical
    slots, permute back to original labels and reconstruct omitted outputs.
    """
    if compiled.get('reservoir'):raise ValueError('full splice requires independently scheduled reservoir')
    boundaries=[t[0] for t in compiled['cuts']]
    cert=verify_chart(n,entry,source,compiled,boundaries=boundaries)
    if not cert['complete']:raise ValueError('partial patch')
    enc=synthesize_decoder(entry,zero_targets=False);verify_decoder(n,entry,enc['operations'])
    if any(m.bit_count()>1 for p in entry.values() for m in p):raise ValueError('splice requires certified affine entry')
    slots=compiled['initial']['slots'];last=compiled['final']['slots']
    body=[(o,tuple(slots[q] for q in qq),b,h) for o,qq,b,h in compiled['operations']]
    # Map contents at each full physical label to their final logical label.
    # Initial omitted physical slots are proved zero and can hold omitted
    # final labels, not arbitrary unchecked data.
    label=list(range(n));unused_in=sorted(set(range(n))-set(slots));unused_out=sorted(set(range(n))-set(last))
    for p,q in zip(slots,last):label[p]=q
    for p,q in zip(unused_in,unused_out):label[p]=q
    inv={q:i for i,q in enumerate(label)};permutation=[]
    for i in range(n):
        j=inv[i]
        if i!=j:
            permutation.append(('SWAP',(i,j),None,None));x,y=label[i],label[j]
            label[i],label[j]=y,x;inv[x],inv[y]=j,i
    if label!=list(range(n)):raise ValueError('permutation')
    final={q:p for q,p in compiled['final']['relations']}
    dec=synthesize_decoder(final,max_rounds=2,zero_targets=False)
    dc=verify_decoder(n,final,dec['operations'])
    patch=enc['operations']+body+permutation+dec['operations']
    if cost(patch)>cost(source):raise ValueError('net cost regression')
    return patch,{'chart':cert,'entry_costed':enc['costed'],'exit_costed':dc['costed'],'permutation_gates':len(permutation),'patch_costed':cost(patch),'source_costed':cost(source),'source_ops':len(source),'patch_ops':len(patch)}
def encode(ops):
    cols={k:[] for k in range(1,10)}
    for o,q,b,h in ops:
        tag=NAMES[o];cols[1].append(tag|(128 if h is not None else 0))
        for j,v in zip({0:(),1:(7,),2:(5,6),3:(2,3,4)}[len(q)],q):cols[j].append(v)
        if b is not None:cols[8].append(b)
        if h is not None:cols[9].append(h)
    return {k:np.asarray(v,dtype='u1' if k==1 else '<u4').tobytes() for k,v in cols.items()}
def select(items):
    # Independently accepted non-overlapping patches; maximize covered source
    # gates, not an unverified projected score.
    from bisect import bisect_right
    items=sorted(items,key=lambda z:z['end']);ends=[z['end'] for z in items];dp=[0];choice=[]
    for i,z in enumerate(items):
        j=bisect_right(ends,z['start'],0,i);w=z['end']-z['start'];take=dp[j]+w>dp[-1]
        dp.append(dp[j]+w if take else dp[-1]);choice.append((take,j))
    out=[];i=len(items)
    while i:
        take,j=choice[i-1]
        if take:out.append(items[i-1]);i=j
        else:i-=1
    return out[::-1]
def main():
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('destination');p.add_argument('fixtures',help='fixture directory or compact recipe JSON');p.add_argument('receipt');p.add_argument('--entry-audit',required=True,help='compiled omega_entry_audit verifier');p.add_argument('--reference-tools',required=True,help='directory containing pinned r25 and r2 reference tools');a=p.parse_args()
    src=Path(a.source).resolve();dst=Path(a.destination).resolve();root=Path(a.reference_tools).resolve()
    if dst.exists() or src==dst or digest(src)!=SOURCE_HASH:raise SystemExit('refuse unpinned or existing target')
    # Reference readers in r25 use cwd-relative r2 paths. Execute under the
    # pinned benchmark root; the source itself must be exactly that path.
    if src!=root/'r2/dqi-optimized.kmb':raise ValueError('source path')
    fixture=Path(a.fixtures).resolve();receipt=Path(a.receipt).resolve();audit=Path(a.entry_audit).resolve()
    os.chdir(root);sys.path.insert(0,str(root/'r25'))
    from compile_checkpoints import op_counts,window
    from verify_checkpoints import sim,MASK
    import random
    h,nq,nb,nr,counts,regs,secs=unpack(src)
    # First select by source interval, then verify every actual source operand.
    all_packs=[];expected_candidate_hash=None
    if fixture.is_file():
        doc=json.loads(fixture.read_text())
        if doc['source_sha256']!=SOURCE_HASH:raise ValueError('recipe source')
        expected_candidate_hash=doc['candidate_sha256']
        all_packs=[dict(start=z['start'],end=z['end'],pack=z,fixture=z['fixture']) for z in doc['recipes']]
    else:
        for f in fixture.glob('chart-frame-*.json'):
            d=json.loads(f.read_text());r=d['record']
            if r['net_saved']!=0 or d['compiled'].get('reservoir'):continue
            all_packs.append(dict(start=r['start'],end=r['end'],pack=d,fixture=f.name))
    chosen=select(all_packs);off=[0]*5;prev=0;patches=[]
    # Prove every selected entry against the whole pinned source, not a
    # fixture's self-declared row space. Audit checks exact affine membership.
    with tempfile.NamedTemporaryFile(mode='w',suffix='.tsv') as query:
        for z in chosen:
            for q,pol in z['pack']['entry'].items():
                if any(m.bit_count()>1 for m in pol):raise ValueError('nonaffine source query')
                ts=[m.bit_length()-1 if m else nq for m in pol]
                query.write(f"{z['start']} {q} {len(ts)} "+' '.join(map(str,ts))+'\n')
        query.flush()
        result=subprocess.run([str(audit),str(src),query.name],check=True,text=True,capture_output=True)
        if not result.stdout.startswith('PASS '):raise ValueError('source audit failed')
        audit_receipt=result.stdout.strip()
    for z in chosen:
        a0,z0=z['start'],z['end'];d=z['pack'];entry={int(q):p for q,p in d['entry'].items()}
        off=[x+y for x,y in zip(off,op_counts(prev,a0))];prev=a0
        actual=window(a0,z0,off)
        if 'compiled' in d:
            if json.loads(json.dumps(actual,separators=(',',':')))!=d['source']:raise ValueError('source operand mismatch')
            check_affine_entry(nq,d['rows'],entry)
            compiled=d['compiled']
        else:
            if hashlib.sha256(json.dumps(actual,separators=(',',':')).encode()).hexdigest()!=d['source_sha256']:raise ValueError('recipe source interval hash mismatch')
            compiled=compile_chart(nq,entry,actual,boundaries=d['boundaries'],cap=128,max_degree=3,pivot_limit=4,max_pivots=2)
        replacement,cert=full_patch(nq,entry,actual,compiled)
        # Guarded costed operations can make static counts misleading.
        # Require identical executed cost on independently drawn legal-entry
        # states and random HMR tapes in 4 x 64 paired cases.
        bset={v for o,q,b,g in actual for v in (b,g) if v is not None};nh=sum(o=='HMR' for o,*_ in actual)
        for seed in [4813,91241,145721,89123]:
            rr=random.Random(seed+a0);state=[rr.getrandbits(64) for _ in range(nq)]
            for q,pol in entry.items():
                v=0
                for m in pol:
                    term=MASK
                    while m:
                        low=m&-m;term &=state[low.bit_length()-1];m^=low
                    v^=term
                state[q]=v
            bits={q:rr.getrandbits(64) for q in bset};tape=[rr.getrandbits(64) for _ in range(nh)]
            if sim(state,actual,bits,tape)!=sim(state,replacement,bits,tape):raise ValueError('paired value/phase/classical/executed-cost mismatch')
        cnt=op_counts(a0,z0);start=[a0]+off;length=[z0-a0]+cnt
        patches.append(dict(start=a0,end=z0,fixture=z['fixture'],certificate=cert,differential_shots=256,columns=encode(replacement),offset=start,length=length))
    assert patches
    # Copy exact old byte ranges around each replacement; update KMB column
    # lengths and header counts. Write once, verify the entire serialized file.
    idx={1:0,2:1,3:1,4:1,5:2,6:2,7:3,8:4,9:5}
    totals=list(counts)
    for k,i in [(1,0),(2,1),(5,2),(7,3),(8,4),(9,5)]:
        size=1 if k==1 else 4
        totals[i]+=sum(len(z['columns'][k])//size-z['length'][i] for z in patches)
    expected_hash={}
    with src.open('rb') as f,dst.open('xb') as out:
        hd=bytearray(h);struct.pack_into('<9Q',hd,32,*totals);out.write(hd)
        f.seek(104);out.write(f.read(secs[1][0]-16-104))
        def copy(a,l,hash):
            f.seek(a)
            while l:
                data=f.read(min(l,1<<22))
                if not data:raise IOError('truncated source')
                out.write(data);hash.update(data);l-=len(data)
        for k,(offset,length0) in sorted(secs.items()):
            hash=hashlib.sha256()
            if k not in idx:out.write(struct.pack('<QQ',k,length0));copy(offset,length0,hash)
            else:
                i=idx[k];size=1 if k==1 else 4;out.write(struct.pack('<QQ',k,totals[i]*size));prev0=0
                for z in patches:
                    a0=z['offset'][i]*size;b0=a0+z['length'][i]*size
                    if a0<prev0 or b0>length0:raise ValueError('overlap column')
                    copy(offset+prev0,a0-prev0,hash);x=z['columns'][k];out.write(x);hash.update(x);prev0=b0
                copy(offset+prev0,length0-prev0,hash)
            expected_hash[k]=hash.hexdigest()
    _,qn,bn,rn,cn,rregs,ss=unpack(dst)
    if (qn,bn,rn,cn,rregs)!=(nq,nb,nr,totals,regs):raise ValueError('whole header/register mismatch')
    with dst.open('rb') as f:
        for k,(offset,l) in ss.items():
            f.seek(offset);ha=hashlib.sha256()
            while l:
                data=f.read(min(l,1<<22));ha.update(data);l-=len(data)
            if ha.hexdigest()!=expected_hash[k]:raise ValueError('whole section hash mismatch')
    if max(int(np.memmap(dst,dtype='<u4',mode='r',offset=ss[k][0],shape=(ss[k][1]//4,)).max()) for k in range(2,8) if ss[k][1])>=nq:raise ValueError('physical operand exceeds header')
    r={'entry_audit':audit_receipt,'status':'WHOLE_KMB_COMPILED_NOT_SCORE_CERTIFIED','source_hash':SOURCE_HASH,'candidate_hash':digest(dst),'width':nq,'source_ops':counts[0],'candidate_ops':totals[0],'windows':len(patches),'patches':[dict((k,v) for k,v in z.items() if k not in ('columns','offset','length')) for z in patches],'all_sections_verified':True,'all_registers_preserved':True,'full_width_reduced':False}
    if expected_candidate_hash is not None and r['candidate_hash']!=expected_candidate_hash:raise ValueError('reconstructed candidate digest mismatch')
    receipt.write_text(json.dumps(r,indent=2)+'\n');print({k:v for k,v in r.items() if k!='patches'},flush=True)
if __name__=='__main__':main()
