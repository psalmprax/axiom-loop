"""Remove original restricted six-bit gauge selection; exact full mode instead.
Retain fixed normalized prefix and original rank/core/closing bytes. Pivot restored
zero after scan, making original source adaptive close a no-op.
"""
from full_mode_combined import *
FIXED=4490223

def main():
 source,out,receipt=map(Path,sys.argv[1:]);assert sha(source)==PIN
 with source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as m:
  rend,sec=sections(m);nq,nb=struct.unpack_from('<II',m,20);old=list(struct.unpack_from('<9Q',m,32));assert nq==889 and nb==55262
  op=np.frombuffer(m,dtype='u1',offset=sec[1][0],count=sec[1][1]);assert len(op)==49659989 and op[OPEN]==6 and op[CLOSE]==33
  for i in (FIXED,OPEN,CLOSE):assert np.count_nonzero(op[:i]==129)==np.count_nonzero(op[:i]==1)
  assert set(np.unique(op[FIXED:OPEN])).issubset({1,64,65,66,129,144,192,193,194})
  cuts={i:offsets(op,i)for i in [0,FIXED,OPEN,CLOSE,len(op)]};s,de,pa,z,end,meta=mode_build(nb)
  pipeline=[(0,FIXED),s,pa,de,(OPEN,CLOSE),de,z,(CLOSE,len(op))];inserts=[x for x in pipeline if isinstance(x,Emit)]
  ret={k:sum(cuts[q][k]-cuts[p][k]for p,q in (x for x in pipeline if isinstance(x,tuple)))for k in range(1,10)}
  assert ret[2]==ret[3]==ret[4] and ret[5]==ret[6]
  new=[ret[1],ret[2]//4,ret[5]//4,ret[7]//4,ret[8]//4,ret[9]//4,*old[6:]];new=[a+sum(e.counts()[i]for e in inserts)for i,a in enumerate(new)];assert new[1]==334686
  hd=bytearray(m[:104]);struct.pack_into('<I',hd,24,end);struct.pack_into('<9Q',hd,32,*new)
  with out.open('wb')as fo:
   fo.write(hd);fo.write(m[104:rend])
   for k,(off,n)in sorted(sec.items()):
    if k>=10:fo.write(struct.pack('<QQ',k,n));fo.write(m[off:off+n]);continue
    chunks=[x.bytes(k)if isinstance(x,Emit)else (cuts[x[0]][k],cuts[x[1]][k])for x in pipeline];size=sum(len(v)if isinstance(v,bytes)else v[1]-v[0]for v in chunks);assert size>=0;fo.write(struct.pack('<QQ',k,size))
    for v in chunks:
     if isinstance(v,bytes):fo.write(v)
     else:
      a,b=v
      for i in range(a,b,4<<20):fo.write(m[off+i:off+min(i+(4<<20),b)])
  with out.open('rb')as fo,mmap.mmap(fo.fileno(),0,access=mmap.ACCESS_READ)as cm:
   re,ss=sections(cm);assert re==rend and cm[:104]==hd and cm[104:rend]==m[104:rend]
   for k,(off,n)in sorted(sec.items()):
    no,nn=ss[k];cur=no
    if k>=10:assert nn==n and cm[no:no+n]==m[off:off+n];continue
    for v in pipeline:
     if isinstance(v,Emit):
      b=v.bytes(k);assert cm[cur:cur+len(b)]==b;cur+=len(b)
     else:
      a,b=cuts[v[0]][k],cuts[v[1]][k]
      for i in range(a,b,4<<20):sz=min(i+(4<<20),b)-i;assert cm[cur:cur+sz]==m[off+i:off+i+sz];cur+=sz
    assert cur==no+nn
  del op
  positions=[];pos=0
  for name,x in zip(['fixed','mode','phase','delta','native_core','restore','clear','native_tail'],pipeline):sz=len(x.op)if isinstance(x,Emit)else x[1]-x[0];positions.append({'name':name,'start':pos,'end':pos+sz});pos+=sz
 result={'source_sha256':PIN,'candidate_sha256':sha(out),'source_ops':old[0],'candidate_ops':new[0],'static_T_like':new[1],'width':nq,'old_bits':nb,'new_bits':end,'cuts':[FIXED,OPEN,CLOSE],'mode':meta,'positions':positions,'added_ops':sum(len(e.op)for e in inserts),'removed_ops':OPEN-FIXED,'added_quantum_T':0,'added_conditional_Z':len(pa.q),'source_sections_verified':True,'scope':'complete direct full12 exact mode replacing original restricted6 adaptive stage; restore pivot0 prior source close; rank/core unchanged; native verification separate'};receipt.write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
