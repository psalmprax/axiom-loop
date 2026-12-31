"""Replace original slow gauge selection and closing with exact sorted mode,
then monotone two-dimensional search. Retain original fixed interpolation,
complete native quantum core, original final 890 SWAPs. No new T or qubits.
"""
from adaptive_gauge import *
from sorted_mode import mode_build
FIXED=2854759;OLD_CLOSE=160865761;TAIL=161249154
def main():
 args=sys.argv[1:];mode_only="--mode-only" in args;dedicated="--dedicated" in args;args=[a for a in args if a not in ("--mode-only","--dedicated")];source,out,receipt=map(Path,args);assert sha(source)==PIN
 with source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as m:
  rend,sec=sections(m);nq,nb=struct.unpack_from('<II',m,20);old=list(struct.unpack_from('<9Q',m,32));assert nq==900 and old[6:]==[0,0,0]
  op=np.frombuffer(m,dtype='u1',offset=sec[1][0],count=sec[1][1])
  assert op[OPEN]==33 and len(op)==161250044
  assert np.count_nonzero(op[:FIXED]==144)==840 and np.count_nonzero(op[FIXED:OPEN]==144)==840
  assert set(np.unique(op[FIXED:OPEN])).issubset({1,64,65,66,129,144,192,193,194})
  assert set(np.unique(op[OLD_CLOSE:TAIL])).issubset({194})
  assert np.all(op[TAIL:]==34)
  cuts=[0,FIXED,OPEN,OLD_CLOSE,TAIL,len(op)]
  offmap={i:offsets(op,i)for i in cuts}
  # save original raw registered M; these fresh bits are beyond source max.
  backup=list(range(nb,nb+49140));save=Emit();save.copy(list(range(49140)),backup)
  # Reuse original dead classical scratch for both sequential mode and
  # pair workspaces; neither touches registered masks except explicit delta.
  # Each workspace starts with dominating initialization of every scratch read.
  om,md,mp,mc,after_mode,mo=mode_build(nb+49140 if dedicated else 49140)
  if mode_only:
   se,de,pa=Emit(),Emit(),Emit();after_pair=after_mode;meta={}
  else:
   se,de,pa,cl,after_pair,meta=build(after_mode if dedicated else 49140)
  if not dedicated:assert max(after_mode,after_pair)<=nb
  end=max(after_mode,after_pair)if dedicated else nb+49140
  # Original source middle cannot depend on any old scratch input other
  # than its independently proven zeros; initialize entire old scratch.
  zold=Emit();zold.clear(list(range(49140,nb)))
  restore=Emit();restore.copy(backup,list(range(49140)));restore.clear(list(range(nb,end)))
  # source segments exact. Skip only adaptive open and classical restore.
  pipeline=[save,(0,FIXED),om,md,mp,se,de,pa,zold,(OPEN,OLD_CLOSE),restore,(TAIL,len(op))]
  inserted=[x for x in pipeline if isinstance(x,Emit)]
  # Compute retained source counts from column offsets.
  mult=[1,4,4,4,4,4,4,4,4]
  ret={k:sum(offmap[q][k]-offmap[p][k]for p,q in (x for x in pipeline if isinstance(x,tuple)))for k in range(1,10)}
  assert ret[2]==ret[3]==ret[4] and ret[5]==ret[6]
  new=[ret[1],ret[2]//4,ret[5]//4,ret[7]//4,ret[8]//4,ret[9]//4,0,0,0]
  new=[a+sum(e.counts()[i]for e in inserted)for i,a in enumerate(new)]
  assert new[1]==old[1]==317207
  hd=bytearray(m[:104]);struct.pack_into('<I',hd,24,end);struct.pack_into('<9Q',hd,32,*new)
  with out.open('wb')as fo:
   fo.write(hd);fo.write(m[104:rend])
   for k,(off,n) in sorted(sec.items()):
    if k>=10:
     fo.write(struct.pack('<QQ',k,n));fo.write(m[off:off+n]);continue
    chunks=[x.bytes(k)if isinstance(x,Emit)else (offmap[x[0]][k],offmap[x[1]][k])for x in pipeline]
    size=sum(len(v)if isinstance(v,bytes)else v[1]-v[0]for v in chunks)
    fo.write(struct.pack('<QQ',k,size))
    for v in chunks:
     if isinstance(v,bytes):fo.write(v)
     else:
      a,b=v
      for i in range(a,b,4<<20):fo.write(m[off+i:off+min(i+(4<<20),b)])
  with out.open('rb')as fo,mmap.mmap(fo.fileno(),0,access=mmap.ACCESS_READ)as cm:
   re,ss=sections(cm);assert re==rend and cm[:104]==hd and cm[104:rend]==m[104:rend]
   for k,(off,n)in sorted(sec.items()):
    no,nn=ss[k];cur=no
    if k>=10:
     assert nn==n and cm[no:no+n]==m[off:off+n];continue
    for v in pipeline:
     if isinstance(v,Emit):
      b=v.bytes(k);assert cm[cur:cur+len(b)]==b;cur+=len(b)
     else:
      a,b=offmap[v[0]][k],offmap[v[1]][k]
      for i in range(a,b,4<<20):
       n2=min(i+(4<<20),b)-i;assert cm[cur:cur+n2]==m[off+i:off+i+n2];cur+=n2
    assert cur==no+nn
  del op
 outmeta={'source_sha256':PIN,'candidate_sha256':sha(out),'source_ops':old[0],'candidate_ops':new[0],'static_T_like':new[1],'width':nq,'old_bits':nb,'new_bits':end,'reused_original_scratch':not dedicated,'mode_only':mode_only,'mode_workspace_end':after_mode,'pair_workspace_end':after_pair,'cuts':[FIXED,OPEN,OLD_CLOSE,TAIL],'candidate_pairs':[] if mode_only else PAIRS,'counter_cap':16,'source_sections_verified':True,'raw_source_untouched':True,'mode':mo,'selector':meta,'added_ops':sum(len(e.op)for e in inserted),'removed_ops':OPEN-FIXED+TAIL-OLD_CLOSE,'added_quantum_T':0,'added_conditional_Z':len(pa.q)+len(mp.q),'scope':'exact mode sorted classical gauge and monotone 2D candidate search; retained original fixed interpolation, all original quantum core and final swaps; original raw mask restored via fresh backup; native replay separately required'}
 receipt.write_text(json.dumps(outmeta,indent=2));print(json.dumps({k:v for k,v in outmeta.items()if k not in ('candidate_pairs','selector','mode')}),flush=True)
if __name__=='__main__':main()
