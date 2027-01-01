exec(open('best/phase/quads.py').read().split("x=json.load")[0])
def bivect(p,x,n):
 rows=[0]*n
 for a,b,c in p:
  for i,j,k in [(a,b,c),(b,a,c),(c,a,b)]:
   if x>>i&1:rows[j]^=1<<k;rows[k]^=1<<j
 return subspace_basis(rows)
can={(0,1,2),(3,4,5),(6,7,8),(9,10,11)}^cubics([1|8|64|512,2|16|128|1024,4|32|256|2048]);cs,_=signature(can,12)
can9={(0,1,2),(3,4,5),(6,7,8)}^cubics([1|8|64,2|16|128,4|32|256]);cs9,_=signature(can9,9)
for l in open('best/phase/sixes-unique.txt'):
 i,r,n,d,*forms=map(int,l.split())
 if r!=12:continue
 p=set()
 for j in range(0,len(forms),3):p^=cubics(forms[j:j+3])
 b=subspace_basis(contraction(p));c=compress(p,b);h,z=signature(c,r)
 assert h!=cs
 if not z:print('ZERO RANK2',n,'histogram mismatch');continue
 W=subspace_basis([v for x in z for v in bivect(c,x,r)]);assert len(W)==3
 pp=c^cubics(W);B=subspace_basis(contraction(pp));assert len(B)==9 and rank(B+W)==12
 rr=len(B);rc=compress(pp,B);h2,z2=signature(rc,rr);assert not z2 and h2!=cs9
 print('RANK2 DIRECT WEDGE',n,'residual rank9',h2)
