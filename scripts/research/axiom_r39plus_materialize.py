"""Reconstruct the committed R39+ binary from frozen R39 and pinned deltas.

The full candidate gzip is separately distributed. This materializer checks
all part hashes, reconstructed mask and exact full raw candidate identity.
"""
import argparse,gzip,hashlib,json,tempfile
from pathlib import Path
import numpy as np
from axiom_r39plus_merge import splice
from omega_r9_prune_clean import sha

def verify(path,digest):
    if sha(path)!=digest:raise ValueError(f'SHA256 mismatch: {path.name}')

def materialize(source,destination,manifest):
    d=manifest.parent;m=json.loads(manifest.read_text());verify(source,m['source_sha256']);
    dead=d/'classical-deletions.tsv.gz';verify(dead,m['classical_patch_gzip_sha256'])
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);compressed=t/'delta.gz'
        with compressed.open('xb') as f:
            for row in m['linear_parts']:
                name=Path(row['name']);
                if name.name!=str(name):raise ValueError('unsafe part')
                p=d/'linear-delta'/name
                if p.stat().st_size!=row['bytes']:raise ValueError('part size')
                verify(p,row['sha256']);f.write(p.read_bytes())
        verify(compressed,m['linear_delta_gzip_sha256']);delta=t/'delta.lcx'
        with gzip.open(compressed,'rb') as a,delta.open('xb') as b:
            while block:=a.read(1<<20):b.write(block)
        verify(delta,m['linear_delta_sha256']);raw=gzip.decompress(dead.read_bytes())
        if hashlib.sha256(raw).hexdigest()!=m['classical_patch_sha256']:raise ValueError('classical patch hash')
        mask=t/'dead.bin';x=np.memmap(mask,dtype='u1',mode='w+',shape=(m['source_event_count'],));x[:]=0
        last=-1;count=0
        for line in raw.splitlines():
            i,op,bit,cond=map(int,line.split())
            if not last<i<len(x) or op not in (1,64,65,66,129,192,193,194):raise ValueError('classical event invalid')
            x[i]=1;last=i;count+=1
        x.flush();del x
        if count!=m['classical_count']:raise ValueError('classical count mismatch')
        verify(mask,m['classical_mask_sha256']);drops=d.parent/'axiom_r45'/'nonlinear_proposals.tsv';verify(drops,m['zero_ccx_plan_sha256'])
        r=splice(source,destination,mask,drops,delta);verify(destination,m['candidate_sha256'])
        if destination.stat().st_size!=m['candidate_raw_bytes']:raise ValueError('candidate byte count')
        return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('candidate',type=Path);p.add_argument('--manifest',type=Path,default=Path(__file__).resolve().parents[2]/'runs/axiom_r39plus/delta-manifest.json');a=p.parse_args();print(json.dumps(materialize(a.source,a.candidate,a.manifest),indent=2))
