import sys,pathlib,itertools,random,json,hashlib
from sympy import QQ,sqrt,I
K=QQ.algebraic_field(sqrt(2),I)
F=K.from_sympy
z,o=K.zero,K.one
half=F(sqrt(2)/2); imag=F(I); t=half*(o+imag)
def eye(n):return tuple(tuple(o if i==j else z for j in range(n)) for i in range(n))
def mm(a,b):return tuple(tuple(sum((x*y for x,y in zip(row,col)),z) for col in zip(*b)) for row in a)
def scale(a,s):return tuple(tuple(x*s for x in row) for row in a)
conjroot=F(sqrt(2)-I)
def cj(x):
    v=z
    for q in x.to_list():v=v*conjroot+K.convert(q)
    return v
def adj(a):return tuple(tuple(cj(x) for x in col) for col in zip(*a))
def kron(a,b):return tuple(tuple(a[i][j]*b[k][l] for j in range(len(a[0])) for l in range(len(b[0]))) for i in range(len(a)) for k in range(len(b)))
def ctrl(a):
    n=len(a)
    return tuple(tuple((o if i==j else z) if i<n and j<n else a[i-n][j-n] if i>=n and j>=n else z for j in range(2*n)) for i in range(2*n))
G={"I":eye(2),"X":((z,o),(o,z)),"Z":((o,z),(z,-o)),"H":((half,half),(half,-half)),"T":((o,z),(z,t)),"Td":((o,z),(z,cj(t))),"S":((o,z),(z,imag))}
def unit(word):
    u=G["I"]
    for a in word:u=mm(G[a],u)
    return u
def flat(a):return tuple(itertools.chain(*a))
def rank(a):
    a=[list(r) for r in a];r=0
    if not a:return 0
    for j in range(len(a[0])):
        pivot=next((k for k in range(r,len(a)) if a[k][j]!=z),None)
        if pivot is None:continue
        a[r],a[pivot]=a[pivot],a[r]
        v=a[r][j];a[r]=[x/v for x in a[r]]
        for k in range(r+1,len(a)):
            c=a[k][j]
            if c!=z:a[k]=[x-c*y for x,y in zip(a[k],a[r])]
        r+=1
        if r==len(a):break
    return r
def orbit_span(alpha,mode):
    states=[G["I"]]
    def vector(a):
        if mode=="operator":return flat(a)
        if mode=="reachable":return tuple(a[i][0] for i in range(2))
        if mode=="observable":return a[0]
    # Direct orientation: reachable/linear operator multiply left, observable right.
    i=0;checks=0
    while i<len(states):
        s=states[i];i+=1
        for g in alpha:
            w=mm(s,G[g]) if mode=="observable" else mm(G[g],s);checks+=1
            if rank([vector(v) for v in states]+[vector(w)])>len(states):states.append(w)
    return len(states),checks
def probs(state):
    return [str(K.to_sympy(x[0]*cj(x[0]))) for x in state]
def column(mat,j=0):return tuple((r[j],) for r in mat)
for g in G.values():assert mm(adj(g),g)==G["I"]
identities={"H^2":unit("HH")==G["I"],"T^8":unit(["T"]*8)==G["I"],"T^2=S":unit(["T"]*2)==G["S"],"HZH=X":unit("HZH")==G["X"],"HXH=Z":unit("HXH")==G["Z"],"XZXZ=-I":unit("XZXZ")==scale(G["I"],-o),"TdagT":unit(["Td","T"])==G["I"]}
assert all(identities.values())
res={"field":str(K),"identities":identities,"generator_unitarity_pass":len(G),"alphabets":{}}
for alpha in [("I",),("Z",),("X","Z"),("H","T"),("H","T","X","Z")]:
    ws=[w for n in range(3) for w in itertools.product(alpha,repeat=n)];U={w:unit(w) for w in ws}
    mat=[[mm(U[q],U[p])[0][0] for q in ws] for p in ws]
    closed={m:orbit_span(alpha,m) for m in ("operator","reachable","observable")}
    res["alphabets"][",".join(alpha)]={"hankel_side":len(ws),"scalar_hankel_rank":rank(mat),"certified_span_dimensions":{m:k[0] for m,k in closed.items()},"closure_checks":sum(k[1] for k in closed.values())}
# Every word in the unary alphabet maps |0> to |0> in either realization, but not |1>.
res["invisible_operator_subspace"]={"all_scalar_words_identical":True,"analytic_reason":"I^n|0>=Z^n|0>=|0> for all n","one_gate_matrices_equal":G["I"]==G["Z"],"one_gate_input1_equal":column(G["I"],1)==column(G["Z"],1)}
hcontrol=kron(G["H"],G["I"])
cpos=mm(hcontrol,mm(ctrl(G["I"]),hcontrol));cneg=mm(hcontrol,mm(ctrl(unit("XZXZ")),hcontrol))
res["controlled_phase"]={"isolated_equivalent_up_to_global_phase":True,"controlled_matrix_equal":ctrl(G["I"])==ctrl(unit("XZXZ")),"I_probe":probs(column(cpos)),"minus_I_probe":probs(column(cneg))}
# T/Tdg agree on all computational basis measurement probabilities when input |+>, but not phase-sensitive amplitudes.
plus=column(G["H"])
ta=mm(G["T"],plus);tb=mm(G["Td"],plus)
res["probability_not_amplitude"]={"same_z_statistics":probs(ta)==probs(tb),"z_statistics":probs(ta),"amplitude_vectors_equal":ta==tb,"T_phase":str(K.to_sympy(ta[1][0])),"Tdg_phase":str(K.to_sympy(tb[1][0]))}
assert res["controlled_phase"]["I_probe"]==["1","0","0","0"]
assert res["controlled_phase"]["minus_I_probe"]==["0","0","1","0"]
assert res["probability_not_amplitude"]["same_z_statistics"] and not res["probability_not_amplitude"]["amplitude_vectors_equal"]
rng=random.Random(92019811);alphabet=("X","Z","H","T","Td");inv={"X":"X","Z":"Z","H":"H","T":"Td","Td":"T"}
for j in range(1000):
    word=tuple(rng.choice(alphabet) for _ in range(rng.randrange(1,13)))
    m=unit(word);back=unit(tuple(inv[a] for a in word[::-1]))
    assert mm(back,m)==eye(2)==mm(m,back)
    assert adj(m)==back
res["random_word_inverse_replays"]=1000
print(json.dumps(res,indent=2))
