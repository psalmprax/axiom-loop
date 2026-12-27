"""Hash-bound external Liston chart-flag lifetime and information obstruction."""
import argparse,hashlib,io,json,zipfile
from pathlib import Path
from collections import Counter
import numpy as np
from omega_r9_prune_clean import parse
from axiom_loop.ir.window import digest


def run(path,receipt,archive):
    p=Path(path);r=json.loads(receipt.read_bytes());
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    if h!=r['binary_sha256']:raise ValueError('artifact mismatch')
    q=874;a=15160245;b=45514654;glo=15160290;ghi=45514641
    _,counts,_,secs,_=parse(p);ds={k:np.memmap(p,mode='r',dtype='u1' if k==1 else '<u4',offset=secs[k][0],shape=(secs[k][1]//(1 if k==1 else 4),)) for k in range(1,10)};at=[0]*4;out=[];touched=set()
    for i in range(0,b,1<<21):
        op=ds[1][i:min(i+(1<<21),b)]
        for n,cols in [(1,[7]),(2,[5,6]),(3,[2,3,4])]:
            idx=np.flatnonzero((op&48)==16*n);a0=at[n];a1=a0+len(idx);at[n]=a1
            if i+len(op)<=a:continue
            matches=np.zeros(len(idx),dtype=bool)
            for k in cols:matches|=ds[k][a0:a1]==q
            for j in np.flatnonzero(matches):
                t=i+int(idx[j])
                if t>=a: out.append([t,int(op[idx[j]]),[int(ds[k][a0+j]) for k in cols]])
            low=np.searchsorted(idx,max(0,glo-i));high=np.searchsorted(idx,max(0,ghi-i))
            if low<high:
                for k in cols:touched.update(map(int,np.unique(ds[k][a0+low:a0+high])))
    out.sort();expected=[[a,49,[885,851,874]],*[[15160278+k,50,[874,840+k,852+k]] for k in range(12)],*[[45514641+k,50,[874,840+k,852+k]] for k in range(12)],[45514653,80,[874]]]
    if out!=expected:raise ValueError('gauge motif mismatch')
    covered=sum(max(0,min(y,ghi)-max(x,glo)) for x,y in r['peak_regions']);total=r['peak_total_coordinates']
    # Source identification checks the exact published source member bytes and
    # the explicit prefix/return calls. No source is executed or imported.
    src='generators/dqi/repo/tools/dqi_pair_v12/confluent_ext.py';nested='generators/dqi/repo/tools/dqi_public_syed_v12/dqi_source_zip';rolling='dqi_source/src/controller_work/night_c27/controller/rolling_tail.py'
    with zipfile.ZipFile(archive) as z,zipfile.ZipFile(io.BytesIO(z.read(nested))) as inner:
        code=z.read(src);rt=inner.read(rolling)
        for fragment in (b'gauge = Tail.gauge_prefix(builder, carry)',b'carry[:12])',b'Tail.gauge_return(builder, carry, gauge)'):
            if fragment not in code:raise ValueError('source interface mismatch')
        for fragment in (b'zero_xor(builder, carry[:12], flag[0])',b'builder.cswap(flag[0], carry[:12], carry[12:])',b'builder.cswap(record.flag, carry[:12], carry[12:])',b'erase_zero_flag(builder, carry[:12], record.flag)'):
            if fragment not in rt:raise ValueError('gauge semantics mismatch')
        hashes={src:hashlib.sha256(code).hexdigest(),nested+':'+rolling:hashlib.sha256(rt).hexdigest()}
    # Explicit collision for all nonzero x; counting obstruction for arbitrary
    # nonzero pairs, not a proof both input states occur on legal DQI support.
    def gauge(x,y):
        if not x and not y:raise ValueError('carry must be nonzero')
        return (y,x,1) if not x else (x,y,0)
    checked=0
    for x in range(1,4096):
        u,v=gauge(x,0),gauge(0,x)
        if u[:2]!=v[:2] or u[2]==v[2]:raise ValueError('counterexample failed')
        checked+=1
    return {'scope':'source-aligned external gauge flag, not proof of legal carry domain or narrower whole circuit','binary_sha256':h,'source_member_sha256':hashes,'chart_flag_wire':q,'lifetime':[a,b],'uses':out,'idle_gap':[glo,ghi],'idle_gap_events':ghi-glo,'peak_coordinates_covered':covered,'peak_coordinates_total':total,'untouched_registered':sorted(set(range(840))-touched),'untouched_scratch':sorted(set(range(840,889))-touched),'gauge_collisions':checked,'nonzero_input_count':(1<<24)-1,'low_half_nonzero_output_count':4095*4096,'representation_deficit':4095,'approximate_or_destructive_flag_drop_admitted':False,'whole_decoder_emitted':False}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('peak_receipt',type=Path);a.add_argument('generator_archive',type=Path);a.add_argument('output',type=Path);x=a.parse_args();r=run(x.source,x.peak_receipt,x.generator_archive);x.output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print({k:r[k] for k in ('idle_gap_events','peak_coordinates_covered','gauge_collisions','representation_deficit','untouched_registered','untouched_scratch')})
