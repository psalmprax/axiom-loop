exec(open('best/phase/quads.py').read().split("x=json.load")[0])
def bivect(p,x,n):
 rows=[0]*n
 for a,b,c in p:
  for i,j,k in [(a,b,c),(b,a,c),(c,a,b)]:
   if x>>i&1:rows[j]^=1<<k;rows[k]^=1<<j
 return subspace_basis(rows)
for l in open('best/phase/sixes-unique.txt'):
 i,r,n,d,*forms=map(int,l.split())
 if r!=13 or i!=0:continue
 p=set()
 for j in range(0,len(forms),3):p^=cubics(forms[j:j+3])
 b=subspace_basis(contraction(p));c=compress(p,b);assert liftpoly(c,b)==p
 h,z=signature(c,r);assert len(z)==7;print('case count',n,'signature',h,'rank2',z)
 lines={tuple(sorted([a,q,a^q]))for a,q in itertools.combinations(z,2)if a^q in z}
 print('lines',len(lines))
 for line in lines:
  plane=subspace_basis([v for x in line for v in bivect(c,x,r)])
  if len(plane)!=3:print('invalid plane',len(plane));continue
  pp=c^cubics(plane);rb=subspace_basis(contraction(pp));rr=len(rb);rc=compress(pp,rb);sig,_=signature(rc,rr);assert rr==10 and not sig.get(2,0);print('resid rank',rr,'sig',sig)
