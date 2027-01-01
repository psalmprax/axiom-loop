"""V4: immutable complete 900Q V3 semantics with compressed exact mask provenance.
Save only first 70 raw anchor words and two merged field coefficients (864 bits).
Restore by replaying the source's exact classical raw interpolation prefix,
with all conditional Z gates omitted. All retained source segments unchanged.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'root'))
from adaptive_gauge import *
from sorted_mode import mode_build
FIXED=2854759; RAW_FIXED=2338604; OLD_CLOSE=160865761;TAIL=161249154

def main():
 source,out,receipt=map(Path,sys.argv[1:]);assert sha(source)==PIN
 with source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as m:
  rend,sec=sections(m);nq,nb=struct.unpack_from('<II',m,20);old=list(struct.unpack_from('<9Q',m,32));assert nq==900 and old[6:]==[0,0,0]
  op=np.frombuffer(m,dtype='u1',offset=sec[1][0],count=sec[1][1])
  assert op[OPEN]==33 and len(op)==161250044
  assert np.count_nonzero(op[:FIXED]==144)==840 and np.count_nonzero(op[:RAW_FIXED]==144)==840 and np.count_nonzero(op[FIXED:OPEN]==144)==840
  assert set(np.unique(op[FIXED:OPEN])).issubset({1,64,65,66,129,144,192,193,194})
  assert set(np.unique(op[OLD_CLOSE:TAIL])).issubset({194}) and np.all(op[TAIL:]==34)
  cuts=[0,RAW_FIXED,FIXED,OPEN,OLD_CLOSE,TAIL,len(op)]
  offmap={i:offsets(op,i)for i in cuts}
  # original raw fixed interpolation prefix, stripped of its logical phase.
  raw=Emit();ro=op[:RAW_FIXED];keep=ro!=144
  assert set(np.unique(ro)).issubset({194,144}) # verify exact affine phase/interpolation prefix
  raw.op.frombytes(ro[keep].tobytes())
  ob,n=sec[8];raw.b.frombytes(m[ob:ob+offmap[RAW_FIXED][8]])
  oc,n=sec[9];conds=np.frombuffer(m,dtype='<u4',offset=oc,count=offmap[RAW_FIXED][9]//4)
  assert len(conds)==len(ro) # every retained source op conditioned
  raw.c.frombytes(conds[keep].tobytes());assert len(raw.op)==len(raw.b)==len(raw.c) and len(raw.op)==RAW_FIXED-840
  del ro,keep,conds
  # exact original 70 raw anchor words, then merged 2D coefficient pair.
  anchor=list(range(nb,nb+840));bt=list(range(nb+840,nb+852));aa=list(range(nb+852,nb+864));end=nb+864
  save=Emit();save.copy(list(range(840)),anchor)
  om,md,mp,mc,after_mode,mo=mode_build(49140)
  save_t=Emit();save_t.copy(mo['mode_bits'],bt)
  se,de,pa,cl,after_pair,meta=build(49140)
  assert max(after_mode,after_pair)<=nb
  # B = G*(x+A68), so tB+G(a+b x) = G((a+t A68)+(b+t)x).
  merge=Emit();merge.copy(meta['a_bits'],aa);merge.map(bt,aa,int(A[68]));
  for x,y in zip(meta['b_bits'],bt):merge.xor(y,x)
  zold=Emit();zold.clear(list(range(49140,nb)))
  undo=Emit()
  for j in range(70,M):
   dst=list(range(12*j,12*(j+1)));undo.map(aa,dst,int(G[j]),dual=True);undo.map(bt,dst,int(mul(G[j],A[j])),dual=True)
  # Nonanchors now E=M⊕P. Reinsert original anchors, rerun raw interpolation
  # without any Z compensation, then restore anchors once more. This yields M.
  inject=Emit();inject.copy(anchor,list(range(840)))
  clear=Emit();clear.clear(list(range(49140,nb)))
  finish=Emit();finish.copy(anchor,list(range(840)));finish.clear(list(range(49140,end)))
  pipeline=[save,(0,FIXED),om,md,mp,save_t,se,de,pa,merge,zold,(OPEN,OLD_CLOSE),undo,inject,clear,raw,finish,(TAIL,len(op))]
  inserted=[x for x in pipeline if isinstance(x,Emit)]
  ret={k:sum(offmap[q][k]-offmap[p][k]for p,q in (x for x in pipeline if isinstance(x,tuple)))for k in range(1,10)}
  assert ret[2]==ret[3]==ret[4] and ret[5]==ret[6]
  new=[ret[1],ret[2]//4,ret[5]//4,ret[7]//4,ret[8]//4,ret[9]//4,0,0,0];new=[a+sum(e.counts()[i]for e in inserted)for i,a in enumerate(new)];assert new[1]==old[1]==317207
  hd=bytearray(m[:104]);struct.pack_into('<I',hd,24,end);struct.pack_into('<9Q',hd,32,*new)
  with out.open('wb')as fo:
   fo.write(hd);fo.write(m[104:rend])
   for k,(off,n)in sorted(sec.items()):
    if k>=10:fo.write(struct.pack('<QQ',k,n));fo.write(m[off:off+n]);continue
    chunks=[x.bytes(k)if isinstance(x,Emit)else (offmap[x[0]][k],offmap[x[1]][k])for x in pipeline]
    size=sum(len(v)if isinstance(v,bytes)else v[1]-v[0]for v in chunks);fo.write(struct.pack('<QQ',k,size))
    for v in chunks:
     if isinstance(v,bytes):fo.write(v)
     else:
      a,b=v
      for i in range(a,b,4<<20):fo.write(m[off+i:off+min(i+(4<<20),b)])
  # Byte-exact independent readback of serialized sections, registry and all retained operands.
  with out.open('rb')as fo,mmap.mmap(fo.fileno(),0,access=mmap.ACCESS_READ)as cm:
   re,ss=sections(cm);assert re==rend and cm[:104]==hd and cm[104:rend]==m[104:rend]
   for k,(off,n)in sorted(sec.items()):
    no,nn=ss[k];cur=no
    if k>=10:assert nn==n and cm[no:no+n]==m[off:off+n];continue
    for v in pipeline:
     if isinstance(v,Emit):
      b=v.bytes(k);assert cm[cur:cur+len(b)]==b;cur+=len(b)
     else:
      a,b=offmap[v[0]][k],offmap[v[1]][k]
      for i in range(a,b,4<<20):sz=min(i+(4<<20),b)-i;assert cm[cur:cur+sz]==m[off+i:off+i+sz];cur+=sz
    assert cur==no+nn
  del op
  # Explicit phase and mask boundaries for independent literal replay.
  positions=[];pos=0
  names=['save','fixed','mode','mode_delta','mode_phase','save_t','pair','pair_delta','pair_phase','merge','old_clear','native_core','undo_adaptive','inject_anchors','clear_for_restore','raw_interpolation_no_phase','finish','tail']
  for name,x in zip(names,pipeline):sz=len(x.op)if isinstance(x,Emit)else x[1]-x[0];positions.append({'name':name,'start':pos,'end':pos+sz});pos+=sz
  assert pos==new[0]
 outmeta={'source_sha256':PIN,'candidate_sha256':sha(out),'source_ops':old[0],'candidate_ops':new[0],'static_T_like':new[1],'width':nq,'old_bits':nb,'new_bits':end,'new_backup_bits':864,'anchor_backup_bits':840,'merged_coeff_backup_bits':24,'reused_original_scratch':True,'mode_workspace_end':after_mode,'pair_workspace_end':after_pair,'cuts':[FIXED,OPEN,OLD_CLOSE,TAIL],'candidate_pairs':PAIRS,'counter_cap':16,'source_sections_verified':True,'raw_source_untouched':True,'mode':mo,'selector':meta,'positions':positions,'added_quantum_T':0,'raw_restore_omitted_Z':840,'scope':'V4 compressed exact classical mask provenance; source raw interpolation replay without phase; no full score claim until native replay'}
 receipt.write_text(json.dumps(outmeta,indent=2));print(json.dumps({k:v for k,v in outmeta.items()if k not in ('candidate_pairs','selector','mode','positions')}),flush=True)
if __name__=='__main__':main()
