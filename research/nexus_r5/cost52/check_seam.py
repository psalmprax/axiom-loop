"""Exact literal opcode signatures in complete donor; no semantic absence claim."""
from pathlib import Path
import mmap,struct,hashlib,json,sys
A=Path(sys.argv[1]).resolve();out=Path(sys.argv[2])
def sec(mm):
    pos=104
    for _ in range(struct.unpack_from('<I',mm,28)[0]):
        k,n=struct.unpack_from('<QQ',mm,pos);assert k==0;pos+=16+n
    S={}
    while pos<len(mm):
        k,n=struct.unpack_from('<QQ',mm,pos);pos+=16;S[k]=(pos,n);pos+=n
    return S
def sha(p):
    with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
base=A/'f1cost52.kmb'
assert sha(base)=='2279b0f8f7162783ef23529f09a835bb1938127480e743aaea6164a151b36060'
paths=['r2/native-component/joint887-full-selector-forward.kmb','r2/native-component/joint887-full-selector-roundtrip.kmb','components/trillion2-native/endpoint-borrowed32-forward.kmb','components/trillion2-native/endpoint-normalize63-forward.kmb']
rows=[]
with open(base,'rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
    width=struct.unpack_from('<I',mm,20)[0]
    off,n=sec(mm)[1]
    for label in paths:
        path=A/label
        with open(path,'rb')as g,mmap.mmap(g.fileno(),0,access=mmap.ACCESS_READ)as h:
            q,m=sec(h)[1];needle=h[q:q+m];i=off;count=0
            while (i:=mm.find(needle,i,off+n))>=0:
                count+=1;i+=1
            rows.append({'relative_path':label,'sha256':sha(path),'instructions':m,'literal_opcode_matches':count})
assert width==889 and n==55831241 and all(not row['literal_opcode_matches'] for row in rows)
out.write_text(json.dumps({'source_sha256':sha(base),'width':width,'instructions':n,'rows':rows,
                          'scope':'literal opcode occurrence test, not proof of semantic absence of an equivalent subcircuit'},sort_keys=True,indent=2))
