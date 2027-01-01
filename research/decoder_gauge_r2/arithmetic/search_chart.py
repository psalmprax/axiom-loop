import json,sys
ALL=(1<<64)-1
class B:
 def __init__(self,vs=()):self.v={};[self.add(x)for x in vs]
 def red(self,x,m=0):
  for p,(y,z)in sorted(self.v.items(),reverse=True):
   if x>>p&1:x^=y;m^=z
  return x,m
 def add(self,x,m=0):
  x,m=self.red(x,m)
  if x:self.v[x.bit_length()-1]=(x,m);return True
  return False
 def __len__(self):return len(self.v)
 def basis(self):return [x for x,m in self.v.values()]
def comb(v,m):return __import__('functools').reduce(int.__xor__,(x for i,x in enumerate(v)if m>>i&1),0)
r=json.load(open(sys.argv[1]));hits=[]
for row in r['rows']:
 if 'single_product_target'not in row:continue
 I=B(row['retained']);J=B([ALL]);base=[]
 for x in I.basis():
  if J.add(x):base.append(x)
 target=row['single_product_target'];dd=len(base)
 if not target:
  print('linear',row['start'],row['end']);hits.append(dict(row,a=0,b=0));continue
 found=[]
 for a in range(1,1<<dd):
  x=comb(base,a);R=B()
  for i,q in enumerate(base):R.add(I.red(x&q)[0],1<<i)
  rr,b=R.red(target)
  if not rr:
   assert I.red(comb(base,a)&comb(base,b))[0]==target
   found.append((a,b))
 if found:
  print('FOUND',row['start'],row['end'],len(found),found[:8]);hits.append(dict(row,factors=[(comb(base,a),comb(base,b))for a,b in found]))
 else:print('none',row['start'],row['end'],'factor directions',(1<<dd)-1)
json.dump({'hits':hits},open(sys.argv[2],'w'),indent=2)
