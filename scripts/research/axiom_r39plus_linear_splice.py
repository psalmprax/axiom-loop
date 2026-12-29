"""Splice independently certified contiguous CX replacements into KMB v2.
The native verifier is called before emission, and each modified section is
read back against the original exact retained bytes + admitted replacement.
"""
import argparse,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
import numpy as np
from omega_r9_prune_clean import parse,sha

MAGIC=b'LCX1'

def chunks(src,start,end,block=4<<20):
    with src.open('rb') as f:
        f.seek(start)
        while end>start:
            data=f.read(min(block,end-start))
            if not data:raise ValueError('truncated source')
            start+=len(data);yield data

def load_delta(path,offsets):
    raw=path.read_bytes(); magic,n=struct.unpack_from('<4sQ',raw); assert magic==MAGIC
    rows=np.loadtxt(offsets,dtype=np.int64,ndmin=2)
    if n!=len(rows) or rows.shape[1]!=4:raise ValueError('offsets mismatch')
    off=12;windows=[]
    for s,e,ord_,c in rows.tolist():
        if struct.unpack_from('<QQQ',raw,off)!=(s,e,c):raise ValueError('offset record mismatch')
        off+=24;g=np.frombuffer(raw,dtype='<u4',offset=off,count=2*c).reshape(c,2);off+=8*c
        windows.append((s,e,ord_,g))
    if off!=len(raw):raise ValueError('delta trailing bytes')
    return windows

def splice(checker,src,dst,delta):
    if dst.exists() or src.resolve()==dst.resolve():raise ValueError('new output required')
    with tempfile.TemporaryDirectory() as td:
        offsets=Path(td)/'verified.tsv'
        run=subprocess.run([checker,'verify',src,delta,offsets],check=True,capture_output=True,text=True)
        verification=json.loads(run.stderr.strip());windows=load_delta(delta,offsets);offset_sha=sha(offsets)
    h,counts,endreg,secs,nq=parse(src)
    removed=sum(e-s-len(g) for s,e,_,g in windows)
    assert removed==verification['old_cx']-verification['new_cx']
    newcounts=counts[:];newcounts[0]-=removed;newcounts[2]-=removed
    header=bytearray(h);struct.pack_into('<9Q',header,32,*newcounts)
    def section(k):
        o,n=secs[k];ptr=o
        if k not in (1,5,6):yield from chunks(src,o,o+n);return
        for s,e,ord_,g in windows:
            start=o+(s if k==1 else 4*ord_);end=o+(e if k==1 else 4*(ord_+e-s))
            if ptr>start or end>o+n:raise ValueError('window ordinal')
            yield from chunks(src,ptr,start)
            yield bytes([33])*len(g) if k==1 else g[:,k-5].tobytes()
            ptr=end
        yield from chunks(src,ptr,o+n)
    with dst.open('xb') as f:
        f.write(header)
        for b in chunks(src,104,endreg):f.write(b)
        for k,(o,n) in sorted(secs.items(),key=lambda x:x[1][0]):
            nnew=n-(removed if k==1 else 4*removed if k in (5,6) else 0)
            f.write(struct.pack('<QQ',k,nnew));count=0
            for b in section(k):f.write(b);count+=len(b)
            if count!=nnew:raise ValueError('column emission length')
    hh,counts2,endreg2,secs2,nq2=parse(dst)
    if hh!=header or counts2!=newcounts or nq2!=nq or endreg2!=endreg:raise ValueError('header mismatch')
    with dst.open('rb') as f:
        f.seek(104)
        for b in chunks(src,104,endreg):
            if f.read(len(b))!=b:raise ValueError('register mismatch')
        for k,(o,n) in secs2.items():
            f.seek(o);count=0
            for b in section(k):
                if f.read(len(b))!=b:raise ValueError('column readback mismatch')
                count+=len(b)
            if count!=n:raise ValueError('readback length mismatch')
    return {'verification':verification,'source_sha256':sha(src),'candidate_sha256':sha(dst),'delta_sha256':sha(delta),'verified_offsets_sha256':offset_sha,'source_bytes':src.stat().st_size,'candidate_bytes':dst.stat().st_size,'source_instructions':counts[0],'candidate_instructions':counts2[0],'source_three_operand':counts[1],'candidate_three_operand':counts2[1],'qubits':nq,'unchanged_registers_and_non_cx_operand_columns':True,'exact_readback':True}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('checker');p.add_argument('source',type=Path);p.add_argument('output',type=Path);p.add_argument('delta',type=Path);p.add_argument('--receipt',type=Path);a=p.parse_args();r=splice(a.checker,a.source,a.output,a.delta);s=json.dumps(r,indent=2);print(s)
    if a.receipt:a.receipt.write_text(s+'\n')
