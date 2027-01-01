from subsets import *
def subspace_basis(xs):
    piv={}
    for x in xs:
        while x:
            k=x.bit_length()-1
            if k in piv:x^=piv[k]
            else:piv[k]=x;break
    return list(piv.values())
def contraction(p):
    cols=collections.defaultdict(int)
    for a,b,c in p:
        cols[(a,b)]^=1<<c;cols[(a,c)]^=1<<b;cols[(b,c)]^=1<<a
    return list(cols.values())
def allwedge(basis):
    vec=list(spans(basis)-{0})
    seen={}
    for f in itertools.combinations(vec,3):
        if len(spans(f))!=8:continue
        s=frozenset(cubics(f))
        seen[s]=f
    return seen
def spans(forms):
    out={0}
    for x in forms:out|={v^x for v in out}
    return out
for h,w in parse('best/phase/windows.txt'):
 if h[2]!=42:continue
 ph=calc(h,w);forms=canonical(ph);ps=[cubics(f) for f in forms]
 for t in itertools.combinations(range(42),3):
    p=ps[t[0]]^ps[t[1]]^ps[t[2]]
    b=subspace_basis(contraction(p))
    if len(b)>6:continue
    print('candidate',t,'support',len(b),flush=True)
    # move to canonical 6-coordinate basis for efficient wedge enumeration
    v=allwedge(tuple(1<<j for j in range(len(b))))
    # map target by exact brute inverse in basis then expand original vectors to match
    # construct mapping of full-length bit linear forms b -> coords via row pivot
    # Instead expand each wedge from compressed basis to original once; target usually sparse.
    def lift(x):
        y=0
        for j,q in enumerate(b):
            if x>>j&1:y^=q
        return y
    lifted={frozenset(cubics(tuple(lift(x)for x in f))):tuple(lift(x)for x in f)for f in v.values()}
    sol=None
    for a,af in lifted.items():
        z=frozenset(p^set(a))
        if z in lifted:sol=(af,lifted[z]);break
    print('found',sol,'nwedges',len(v),flush=True)
    if sol:json.dump({'header':h,'subset':t,'canonical_forms':forms,'new_terms':sol},open('best/phase/TRIPLE-WIN.json','w'));print('WIN',flush=True);raise SystemExit
 break
