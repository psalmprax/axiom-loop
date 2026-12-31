from pathlib import Path
import itertools,collections,json,functools
P=Path(__file__).parent
def basis(vs):
    piv={}
    for v in vs:
        w=v
        while w:
            k=w.bit_length()-1
            if k in piv:w^=piv[k]
            else:piv[k]=w;break
    return list(piv.values())
def coord(v,B):
    # B is ordered with distinct high pivots but not necessarily sorted;
    # dictionary elimination follows largest bit.
    piv={b.bit_length()-1:(b,i)for i,b in enumerate(B)}
    out=0
    while v:
        b,i=piv[v.bit_length()-1];v^=b;out^=1<<i
    return out
def wedge(a,b,c,tri):
    out=0
    for i,(x,y,z)in enumerate(tri):
        # determinant over GF2.
        if sum(((a>>u)&1)*((b>>v)&1)*((c>>w)&1)for u,v,w in itertools.permutations((x,y,z)))&1:out|=1<<i
    return out
def contraction(T,n,tri):
    # Kernel of map λ↦i_λT; rank gives minimal supporting linear subspace.
    pairs=list(itertools.combinations(range(n),2));pi={p:i for i,p in enumerate(pairs)}
    rows=[0]*n
    for i,t in enumerate(tri):
        if T>>i&1:
            for x in t:rows[x]^=1<<pi[tuple(y for y in t if y!=x)]
    return len(basis(rows))
def parse(line):
    a=line.rstrip().split('\t');k=int(a[0]);positions=[];forms=[]
    for i in range(k):
        positions.append(int(a[1+i*4]))
        q=[]
        for j in range(3):q.append(sum(1<<int(x)for x in a[2+i*4+j].split(',')if x and int(x)!=889))
        forms.append(q)
    return positions,forms
count=collections.Counter();interesting=[]
for line in (P/'phase-groups.tsv').read_text().splitlines():
    positions,F=parse(line);B=basis([x for row in F for x in row]);r=len(B)
    tri=list(itertools.combinations(range(r),3));T=0
    for row in F:T^=wedge(*(coord(x,B)for x in row),tri)
    s=contraction(T,r,tri);count[(len(F),r,s)]+=1
    if s<=3*(len(F)-1):interesting.append((positions,r,s,T,[list(map(lambda x:coord(x,B),row))for row in F]))
print('rank distribution',sorted(count.items()))
print('eligible',len(interesting),'first',interesting[:5])
(P/'phase-rank.json').write_text(json.dumps({'distribution':[[list(k),v]for k,v in sorted(count.items())],'eligible':len(interesting),'examples':interesting[:10]},indent=2))
