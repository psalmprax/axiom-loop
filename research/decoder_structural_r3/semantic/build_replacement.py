"""Remove only independently verified classical dead stores and XOR pairs from original KMB."""
from pathlib import Path
import mmap,struct,hashlib,json,sys
import numpy as np
source,remove,output,receipt=map(Path,sys.argv[1:])
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={'05e6c6d14ceca3061e3f43f8103fc36b0fdd0bbe608a602ebf4c776e4d700be3','010a184350fb6b594d86cc6e102afa6f33c919b5fc3f209f3bb2bfe6053c3304','69125120a53eb04af8608ce6626d51e6113b1404700ccb1cded67519147945df','66927a3a273f74a9ae43ee24be2f00cc3547c25e9c6b34644fe401d78c192f7b'}
srcsha=sha(source);assert srcsha in pins
def sect(mm):
    pos=104
    for _ in range(struct.unpack_from('<I',mm,28)[0]):
        k,n=struct.unpack_from('<QQ',mm,pos);assert k==0;pos+=16+n
    rend=pos;sec={}
    while pos<len(mm):
        k,n=struct.unpack_from('<QQ',mm,pos);pos+=16;assert k not in sec;sec[k]=(pos,n);pos+=n
    return rend,sec
def arr(mm,s,k):
    off,n=s[k];return np.frombuffer(mm,dtype='u1'if k==1 else '<u4',offset=off,count=n//(1 if k==1 else 4))
with source.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
    rend,sec=sect(mm);op=arr(mm,sec,1);N=len(op)
    indices=np.fromfile(remove,dtype='<u4')
    assert len(indices)  and indices[-1]<N and np.all(indices[1:]>indices[:-1])
    dropped=op[indices];base=dropped&127
    assert np.isin(base,[64,65,66]).all() and np.all(dropped&64)
    drop=np.zeros(N,dtype=bool);drop[indices]=True
    cond={1:None,2:48,3:48,4:48,5:32,6:32,7:16,8:64,9:128}
    masks={1:drop}
    for k in range(2,10):
        masks[k]=drop[(op&48)==cond[k]]if k<8 else drop[(op&cond[k])!=0]
        assert len(masks[k])==sec[k][1]//4
    delta={k:-int(np.count_nonzero(v))for k,v in masks.items()}
    header=bytearray(mm[:104]);counts=list(struct.unpack_from('<9Q',header,32));before=counts[:]
    for j,k in enumerate([1,2,5,7,8,9]):counts[j]+=delta[k]
    assert delta[2]==delta[3]==delta[4]==delta[5]==delta[6]==delta[7]==0 and delta[8]==-len(indices)
    assert counts[1]==before[1] and struct.unpack_from('<I',header,20)[0]==889
    struct.pack_into('<9Q',header,32,*counts)
    with output.open('wb')as out:
        out.write(header);out.write(mm[104:rend])
        for k,(off,n)in sorted(sec.items()):
            stride=1 if k==1 else 4
            out.write(struct.pack('<QQ',k,n+stride*delta.get(k,0)))
            if k in masks:
                a=arr(mm,sec,k)
                for i in range(0,len(a),1<<20):
                    a[i:i+(1<<20)][~masks[k][i:i+(1<<20)]].tofile(out)
                del a
            else:
                for i in range(off,off+n,4<<20):out.write(mm[i:min(i+(4<<20),off+n)])
    with output.open('rb')as fo,mmap.mmap(fo.fileno(),0,access=mmap.ACCESS_READ)as result:
        nr,ns=sect(result);assert nr==rend and result[:104]==header and result[104:rend]==mm[104:rend]
        for k,(off,n)in sorted(sec.items()):
            if k in masks:
                a=arr(mm,sec,k);b=arr(result,ns,k);cur=0
                for i in range(0,len(a),1<<20):
                    piece=a[i:i+(1<<20)][~masks[k][i:i+(1<<20)]]
                    assert np.array_equal(piece,b[cur:cur+len(piece)]);cur+=len(piece)
                assert cur==len(b);del a,b
            else:
                no,nn=ns[k];assert nn==n
                for i in range(0,n,4<<20):assert mm[off+i:off+min(i+(4<<20),n)]==result[no+i:no+min(i+(4<<20),n)]
    unique,count=np.unique(base,return_counts=True)
    metadata={"source_sha256":srcsha,"candidate_sha256":sha(output),"verified_indices_sha256":sha(remove),
              "width":889,"old_instructions":before[0],"candidate_instructions":counts[0],
              "static_T_like":counts[1],"removed_instructions":len(indices),
              "removed_base_counts":{str(k):int(v)for k,v in zip(unique,count)},
              "column_delta":delta,"header_before":before,"header_after":counts,
              "register_registry_equal":True,"HMR_stream_unmodified":True,
              "unchanged_retained_operand_columns_readback":True}
    del op,indices,dropped,base,drop
receipt.write_text(json.dumps(metadata,sort_keys=True,indent=2));print(json.dumps(metadata),flush=True)
