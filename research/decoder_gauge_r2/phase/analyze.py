from collections import Counter
import itertools,json
def parse(path):
 w=[]
 for s in open(path):
  if s.startswith('BLOCK'):
   if w:yield header,w
   header=list(map(int,s.split()[1:]));w=[]
  else:w.append(list(map(int,s.split())))
 if w:yield header,w
def spans(forms):
 out={0}
 for x in forms:out|={v^x for v in out}
 return out
def terms(forms,degree=3):
 out=set()
 for t in itertools.product(*[tuple(i for i in range(f.bit_length()) if f>>i&1) for f in forms]):
  tt=tuple(sorted(set(t)))
  if len(tt)==degree:
   if tt in out:out.remove(tt)
   else:out.add(tt)
 return out
def calc(header,w):
 a=[1<<i for i in range(901)];ph=[]
 for i,op,x,y,z in w:
  if op==33:a[y]^=a[x]
  if op==34:a[x],a[y]=a[y],a[x]
  if op==17:a[x]^=1<<900
  if op==48:ph.append((i,x,y,z,tuple(v&((1<<900)-1) for v in [a[x],a[y],a[z]]),tuple(a[j]>>900 for j in [x,y,z])))
 return ph
def main():
 hist=Counter();examples=[];blockstats=[];maxsupport=0
 for header,w in parse('best/phase/windows.txt'):
  ph=calc(header,w);spaces=[spans(g[4]) for g in ph]
  assert all(len(s)==8 for s in spaces)
  bh=Counter()
  for i,j in itertools.combinations(range(len(ph)),2):
   n=len(spaces[i]&spaces[j]);bh[n]+=1;hist[n]+=1
   if n>=4:examples.append([header,ph[i][:4],ph[j][:4],n])
  maxsupport=max(maxsupport,max(sum(f.bit_count() for f in g[4]) for g in ph))
  blockstats.append([header,dict(bh)])
 print(hist,'wins',len(examples),'maxsupport',maxsupport)
 json.dump({'intersection_counts':hist,'examples':examples,'blocks':blockstats,'max_forms_total_support':maxsupport},open('best/phase/pair.json','w'),indent=2)
if __name__=='__main__':main()
