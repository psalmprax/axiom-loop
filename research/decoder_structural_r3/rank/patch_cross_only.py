"""Re-derive exact cross-selector basis change on an independently supplied native source.
Inputs are an exact source KMB and fresh scan output. No reused proof for moved offsets.
"""
from cross_synth import *
def build(src,scan,output,receipt):
 src,scan,output,receipt=map(Path,(src,scan,output,receipt));ss=sha(src);lines=scan.read_text().splitlines();assert len(lines)>3 and lines[0].startswith('SEG ')and lines[1].startswith('CROSS ')
 _,a,seg_end,n=lines[0].split();a=int(a);group=int(lines[3].split()[0]);b=group+24;assert a<group<b<=int(seg_end)
 reps={k:[]for k in range(1,8)}
 with src.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
  rend,sec=sections(mm);op=getarr(mm,sec,1);cols={k:getarr(mm,sec,k)for k in range(2,8)};old,start,end=get_all(op,cols,a,b);new,rec=cross_synth(old)
  rec.update(start=a,end=b);by={k:[]for k in range(1,8)}
  for o,*q in new:
   by[1].append(o)
   for k,j in zip({17:(7,),33:(5,6),34:(5,6),49:(2,3,4)}[o],q):by[k].append(j)
  reps[1].append((a,b,bytes(by[1])))
  for k in (2,3,4,5,6,7):
   z=2 if k<=4 else 1 if k<=6 else 0
   if start[z]==end[z]:assert not by[k];continue
   reps[k].append((start[z],end[z],struct.pack('<%dI'%len(by[k]),*by[k])))
  delta={k:sum(len(v)//(1 if k==1 else 4)-(b-a)for a,b,v in ee)for k,ee in reps.items()};assert delta[2]==delta[3]==delta[4]==-1 and delta[5]==delta[6] and delta[7]==0 and delta[1]==delta[2]+delta[5]
  hdr=bytearray(mm[:104]);before=list(struct.unpack_from('<9Q',hdr,32));after=before[:];after[0]+=delta[1];after[1]+=delta[2];after[2]+=delta[5];struct.pack_into('<9Q',hdr,32,*after)
  def chunks(k):
   off,n=sec[k];stride=1 if k==1 else 4;pos=0
   for a,b,v in reps.get(k,[]):
    assert pos<=a<b
    for j in range(off+stride*pos,off+stride*a,4<<20):yield mm[j:min(j+(4<<20),off+stride*a)]
    yield v;pos=b
   for j in range(off+stride*pos,off+n,4<<20):yield mm[j:min(j+(4<<20),off+n)]
  with output.open('wb')as o:
   o.write(hdr);o.write(mm[104:rend])
   for k,(off,n)in sorted(sec.items()):
    stride=1 if k==1 else 4;newn=n+stride*delta.get(k,0);o.write(struct.pack('<QQ',k,newn));w=0
    for chunk in chunks(k):o.write(chunk);w+=len(chunk)
    assert w==newn
  with output.open('rb')as o:
   assert o.read(104)==hdr and o.read(rend-104)==mm[104:rend]
   for k,(off,n)in sorted(sec.items()):
    stride=1 if k==1 else 4;newn=n+stride*delta.get(k,0);assert struct.unpack('<QQ',o.read(16))==(k,newn)
    for chunk in chunks(k):assert o.read(len(chunk))==chunk
   assert o.read()==b''
  del op,cols
 result=dict(passed=True,source_sha256=ss,candidate_sha256=sha(output),width=struct.unpack_from('<I',hdr,20)[0],header_before=before,header_after=after,delta=delta,scan_sha256=sha(scan),all_other_columns_preserved=True,byte_readback=True,proof_scope='arbitrary 73 dirty qubits exact Boolean ANF and inverse, source phase unchanged: no phase gate in replaced interval.',window=rec)
 receipt.write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n');print({k:v for k,v in result.items()if k!='window'},flush=True);return result
if __name__=='__main__':build(*sys.argv[1:])
