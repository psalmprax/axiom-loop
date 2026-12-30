"""Reassemble exact KMB operand columns from the streamed classical-only rewrite."""
from pathlib import Path
import struct,json,hashlib,sys,shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flatten'))
from flatten import parse,sha
def materialize(src,prefix,dst,receipt):
 h,end,ss=parse(src);paths={k:Path(str(prefix)+ext)for k,ext in [(1,'.op'),(8,'.bit'),(9,'.guard')]}
 n={k:p.stat().st_size for k,p in paths.items()};assert n[8]%4==n[9]%4==0
 nh=bytearray(h);struct.pack_into('<Q',nh,32,n[1]);struct.pack_into('<Q',nh,64,n[8]//4);struct.pack_into('<Q',nh,72,n[9]//4)
 # Verify header indexing: counts start32, classical=slot4, guard=slot5.
 with src.open('rb')as f,dst.open('xb')as g:
  g.write(nh);f.seek(104);g.write(f.read(end-104))
  for k,(off,length)in ss.items():
   g.write(struct.pack('<QQ',k,n.get(k,length)))
   if k in paths:
    with paths[k].open('rb')as p:shutil.copyfileobj(p,g,8<<20)
   else:
    f.seek(off);remaining=length
    while remaining:
     x=f.read(min(remaining,8<<20));assert x;g.write(x);remaining-=len(x)
 h2,e2,s2=parse(dst);assert h2==bytes(nh)and e2==end
 for k in ss:
  a=paths.get(k,src);offset=0 if k in paths else ss[k][0];length=n.get(k,ss[k][1]);assert s2[k][1]==length
  with a.open('rb')as f,dst.open('rb')as g:
   f.seek(offset);g.seek(s2[k][0]);remaining=length
   while remaining:
    step=min(8<<20,remaining);assert f.read(step)==g.read(step);remaining-=step
 r=dict(source_sha256=sha(src),candidate_sha256=sha(dst),source_ops=ss[1][1],candidate_ops=n[1],removed_ops=ss[1][1]-n[1],source_bytes=src.stat().st_size,candidate_bytes=dst.stat().st_size,removed_bytes=src.stat().st_size-dst.stat().st_size,output_column_readback=True,quantum_operand_columns_identical=True)
 receipt.write_text(json.dumps(r,indent=2)+'\n');print(r,flush=True)
if __name__=='__main__':materialize(*map(Path,sys.argv[1:]))
