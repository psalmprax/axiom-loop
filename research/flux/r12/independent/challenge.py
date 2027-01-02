import sys,pathlib,math,itertools,random,hashlib,json
from fractions import Fraction
ROOT=pathlib.Path(__file__).resolve().parents[2]/"r11"
sys.path[:0]=[str(ROOT),str(ROOT.parent)]
from competitive import max_misses,required_audit,compete,verify,domain
from metagenesis import ExactAccess
result={"r11_source":hashlib.sha256((ROOT/"competitive.py").read_bytes()).hexdigest()}
# Exact probability recursion, not combinations formula.
cases=0;bad=[];minchecks=0
for n in range(1,65):
    upper=[0]*(n+1)
    for m in range(n+1):
        p=Fraction(1)
        for k in range(n+1):
            if k>0:
                p*=Fraction(max(0,n-m-k+1),n-k+1)
            if p>=Fraction(1,20):upper[k]=m
            cases+=1
    for k,u in enumerate(upper):
        if max_misses(n,k)!=u:bad.append([n,k,u])
    for m in range(n+1):
        expected=next(k for k,u in enumerate(upper) if u<=m)
        if required_audit(n,m)!=expected:bad.append(["required",n,m,expected])
        minchecks+=1
result["risk_arithmetic"]={"sequential_probability_cases":cases,"required_size_controls":minchecks,"mismatches":bad}
# R11 arithmetic validator cannot establish randomness/provenance.
a=ExactAccess(lambda w:0,32);r=compete(a,random.Random(72125));seen=set(a.cache)
q=ExactAccess(lambda w:int(w not in seen),32);s=compete(q,random.Random(72125))
result["predictable_audit_attack"]={"status":s["status"],"verified":verify(s),"reported_upper_count":s["upper"],"actual_errors":sum(s["model"].predict(w)!=int(w not in seen) for w in domain()),"domain_size":len(domain()),"distinct_observations":len(seen),"condition_violated":"truth chosen using known audit seed; independence absent"}
# GF(2) elimination independently implemented via integer row bitsets.
def rank(M):
    rows=[sum((x&1)<<i for i,x in enumerate(r)) for r in M]; basis={}
    for v in rows:
        while v:
            h=v.bit_length()-1
            if h in basis:v^=basis[h]
            else:basis[h]=v;break
    return len(basis)
result["delayed_hankel"]=[]
for L in (2,4,8,12,16,24):
    f=lambda i,j:int(i+j==L)
    k=(L-1)//2
    tiny=[[f(i,j) for j in range(k+1)] for i in range(k+1)]
    full=[[f(i,j) for j in range(L+1)] for i in range(L+1)]
    result["delayed_hankel"].append({"L":L,"truncated_side":k+1,"truncated_rank":rank(tiny),"full_side":L+1,"full_rank":rank(full),"proof":"anti-diagonal permutation matrix has determinant 1 mod 2"})
# LFSR transition on four bits, x^4+x+1 primitive recurrence.
def step(x):return ((x<<1)&15)^(((x>>3)^(x&1))&1)
orbit=[1]
while step(orbit[-1])!=1:
    z=step(orbit[-1]);assert z not in orbit;orbit.append(z)
assert len(orbit)==15
def output(x):return x&1
H=[[output(orbit[(i+j)%15]) for j in range(15)] for i in range(15)]
sigs={tuple(output(orbit[(i+j)%15]) for j in range(15)) for i in range(15)}
# Symbol 0 advances one step; symbol 1 advances twice. Compare vector-state and Moore orbit table for all reachable joint pairs.
visited={(1,0)};todo=[(1,0)];edges=0
while todo:
    x,i=todo.pop();assert output(x)==output(orbit[i])
    for a in (0,1):
        y=step(x) if a==0 else step(step(x));j=(i+a+1)%15;pair=(y,j)
        if pair not in visited:visited.add(pair);todo.append(pair)
        edges+=1
result["lfsr"]={"orbit":orbit,"moore_min_states":len(sigs),"linear_rank":rank(H),"joint_product_pairs":len(visited),"joint_edges_verified":edges}
# Exact amplitudes represented as Gaussian integers over sqrt(2)^h.
# Python complex only stores integers here (no conversion to irrational floating factors).
def gate(name,state):
    x,y,h=state
    if name=="H":return x+y,x-y,h+1
    if name=="I":return x,y,h
    if name=="Z":return x,-y,h
    if name=="S":return x,1j*y,h
    if name=="Sdg":return x,-1j*y,h
    raise AssertionError(name)
def probability(state,axis):
    x,y,h=state;den=2**h
    if axis=="Z":a,b=x,y
    elif axis=="X":a,b=x+y,x-y;den*=2
    elif axis=="Y":a,b=x-1j*y,x+1j*y;den*=2
    def sq(z):return int(z.real)**2+int(z.imag)**2
    return [str(Fraction(sq(a),den)),str(Fraction(sq(b),den))]
def simulate(circuit):
    st=(1+0j,0+0j,0);trace=[]
    for g in circuit:st=gate(g,st);trace.append({"gate":g,**{a:probability(st,a) for a in "ZXY"}})
    return trace
result["phase_sensitive_witness"]={c:simulate(c.split()) for c in ("H I H","H Z H","H S H","H Sdg H")}
assert result["phase_sensitive_witness"]["H I H"][1]["Z"]==result["phase_sensitive_witness"]["H Z H"][1]["Z"]==["1/2","1/2"]
assert result["phase_sensitive_witness"]["H I H"][-1]["Z"]==["1","0"]
assert result["phase_sensitive_witness"]["H Z H"][-1]["Z"]==["0","1"]
assert result["phase_sensitive_witness"]["H S H"][-1]["Z"]==result["phase_sensitive_witness"]["H Sdg H"][-1]["Z"]==["1/2","1/2"]
assert result["phase_sensitive_witness"]["H S H"][-1]["Y"]==["0","1"]
assert result["phase_sensitive_witness"]["H Sdg H"][-1]["Y"]==["1","0"]
print(json.dumps(result,indent=2))
