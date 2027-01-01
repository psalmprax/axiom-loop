exec(open('best/phase/quads.py').read().split("x=json.load")[0])
def rank2forms(M):return rank(M)
I=(1,2,4)
def xor(A,B):return tuple(a^b for a,b in zip(A,B))
G=[A for A in itertools.product(range(1,8),repeat=3) if rank(A)==3 and rank(xor(A,I))==3]
print('admissible matrices',len(G))
base={(0,1,2),(3,4,5),(6,7,8)}^cubics([1|8|64,2|16|128,4|32|256])
def test(p):
 mats=[[0]*9 for _ in range(9)]
 for a,b,c in p:
  for i,j,k in [(a,b,c),(b,a,c),(c,a,b)]:
   mats[i][j]^=1<<k;mats[i][k]^=1<<j
 A=[0]*9;prev=0
 for i in range(1,512):
  x=i^(i>>1);j=(x^prev).bit_length()-1;prev=x;A=[u^v for u,v in zip(A,mats[j])]
  if rank(A)!=6:return False,i
 return True,511
tested=0;rej=collections.Counter();wins=[]
for A,B in itertools.product(G,G):
 if rank(xor(A,B))!=3:continue
 p=base^cubics([I[j]|(A[j]<<3)|(B[j]<<6)for j in range(3)])
 tested+=1
 ok,s=test(p)
 if ok:wins.append([A,B])
 else:rej[s]+=1
print('tested',tested,'wins',len(wins),'reject steps',rej)
json.dump({'matrices':len(G),'tested':tested,'wins':wins,'reject_steps':dict(rej)},open('best/phase/six9.json','w'),indent=2)
