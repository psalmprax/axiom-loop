exec(open('best/phase/quads.py').read().split("x=json.load")[0])
# Independent python replay of every exact order-preserving GL-equivalence class
# of rank <= 12 quintuple survivors, using exterior product and contraction.
diag9={(0,1,2),(3,4,5),(6,7,8)}^cubics([1|8|64,2|16|128,4|32|256])
sig9,_=signature(diag9,9)
out=[]
for i,x in enumerate(json.load(open('best/phase/subsets.json'))):
 d=collections.defaultdict(collections.Counter)
 for line in open(f'best/phase/fives{i}.txt'):
  *t,r=map(int,line.split());forms=[x['forms'][j]for j in t]; d[r][canonical([(0,0,0,0,j)for j in forms])]+=1
 stats=collections.defaultdict(collections.Counter)
 for r,forms in d.items():
  for f,n in forms.items():
   p=set()
   for g in f:p^=cubics(g)
   b=subspace_basis(contraction(p));assert len(b)==r;c=compress(p,b);assert liftpoly(c,b)==p
   h,z=signature(c,r);stats[r][len(z)]+=n
   if r==12:assert len(z)!=28
   elif r==10:assert not z
   elif r==9:assert not z and h!=sig9
   else:raise AssertionError(r)
 print(i,'class counts',{k:len(v)for k,v in d.items()},'rank2 counts',dict(stats))
 out.append(dict(classes={k:len(v)for k,v in d.items()},rank2={r:dict(h)for r,h in stats.items()}))
json.dump(out,open('best/phase/five-independent.json','w'),indent=2)
