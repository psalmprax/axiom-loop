"""Count original KMB stage INFO_TAG intervals, preserving nested vs exclusive counts."""
import argparse,mmap,struct,json,collections
from pathlib import Path
import numpy as np

def main():
 p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 with a.input.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as s:
  ver,nq,nb,nreg,*counts=struct.unpack_from('<4I9Q',s,16);assert ver==2
  pos=104;secs={}
  for _ in range(nreg):k,n=struct.unpack_from('<QQ',s,pos);assert k==0;pos+=16+n
  while pos<len(s):
   k,n=struct.unpack_from('<QQ',s,pos);pos+=16;secs[k]=(pos,n);pos+=n
  off,n=secs[1];op=np.frombuffer(s,dtype=np.uint8,count=n,offset=off);tags=np.flatnonzero(op==6);nonlin=(op&48)==48
  off,n=secs[11];N=struct.unpack_from('<Q',s,off)[0];ends=struct.unpack_from('<'+'Q'*N,s,off+8);raw=bytes(s[off+8+8*N:off+n]);txt=[raw[(ends[i-1]if i else 0):ends[i]].decode()for i in range(N)];assert len(tags)==len(txt)
  stack=[];inclusive=collections.Counter();exclusive=collections.Counter();calls=collections.Counter();prev=0;events=[]
  for i,t in zip(tags,txt):
   i=int(i);nn=int(nonlin[prev:i].sum())
   for name,start in stack:inclusive[name]+=nn
   exclusive[stack[-1][0]if stack else 'unmarked']+=nn
   if t.startswith('@enter:'):
    name=t[7:];stack.append((name,i));calls[name]+=1
   elif t.startswith('@exit:'):
    name=t[6:];assert stack and stack[-1][0]==name;_,start=stack.pop();events.append({'name':name,'start':start,'end':i,'static_T':int(nonlin[start:i].sum())})
   else:raise ValueError(t)
   prev=i+1
  assert not stack;exclusive['unmarked']+=int(nonlin[prev:].sum());total=int(nonlin.sum());assert total==sum(exclusive.values())==counts[1]
  del op,nonlin,tags
 r=dict(total_T=total,num_qubits=nq,tag_count=N,exclusive=exclusive.most_common(),inclusive=inclusive.most_common(),calls=dict(calls),events=events);a.output.write_text(json.dumps(r,indent=2)+'\n');print({k:v for k,v in r.items()if k!='events'})
if __name__=='__main__':main()
