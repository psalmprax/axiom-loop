"""Exact conditional outer-code ladder; NEVER a direct hardware certificate.

A tile is bad if more than t disjoint child tiles are bad. Every child
can corrupt all k prior logical lanes; a distance-(2t+1) CSS BCH code on
each lane still corrects up to t bad child indices. Disjoint physical
location sets make child bad-event witnesses independent, conditional on
ideal outer codeword preparation and noiseless classical decoding.
"""
from dataclasses import dataclass
from fractions import Fraction
from functools import cmp_to_key
from itertools import combinations_with_replacement
from math import comb
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"qos-nexus-qec/rate-bound"))
import bch_codes as bch
bch.PRIMITIVE.update({4:0x13,8:0x11d,9:0x211,10:0x409,11:0x805})
N=10_000_000
DIGITS=24
TARGETS=(50,100,250,500,1000,10000,1000000)
SCOPE="conditional terminal X/Z basis readouts; disjoint independent inner circuits, ideal outer codeword preparation and noiseless classical decoding; physical outer encoding and live gates not certified"


def req(ok,reason):
    if not ok:raise ValueError(reason)


@dataclass(frozen=True)
class Upper:
    """Positive exact outward decimal: m * 10**(-e), with bounded mantissa."""
    m:int
    e:int

    @staticmethod
    def rounded(m,e):
        req(type(m) is int and m>0 and type(e) is int,"decimal domain")
        drop=max(0,len(str(m))-DIGITS)
        if drop:
            den=10**drop
            m=(m+den-1)//den;e-=drop
        if len(str(m))>DIGITS:
            m=(m+9)//10;e-=1
        while m%10==0:m//=10;e-=1
        return Upper(m,e)

    @staticmethod
    def from_fraction(q):
        req(0<q<=1,"probability")
        e=max(0,DIGITS+len(str(q.denominator))-len(str(q.numerator)))
        m=(q.numerator*10**e+q.denominator-1)//q.denominator
        return Upper.rounded(m,e)

    def power_subset(self,n,t):
        req(1<=t<n,"code radius")
        return Upper.rounded(comb(n,t+1)*self.m**(t+1),self.e*(t+1))

    def times(self,n):
        req(type(n) is int and n>0,"positive multiplicity")
        return Upper.rounded(self.m*n,self.e)

    def key(self):
        # Exponent of leading digit, then same-width significand.
        s=str(self.m)
        return len(s)-1-self.e,self.m*10**(DIGITS-len(s))

    def le_power(self,digits):
        return self.key()<=Upper(1,digits).key()

    def json(self):
        return {"mantissa":self.m,"decimal_exponent":self.e,
                "scientific":f"{self.m}e{-self.e:+d}"}


def digest_file(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def source_inner():
    rows=[]
    pins=json.loads((ROOT/"sources.json").read_text())
    for d in (13,31,41,51):
        q=[];pins2={}
        for basis in "xz":
            p=ROOT/f"qos-nexus-qec-r6/certificate/optimized-{basis}{d}.json"
            if not p.exists():p=ROOT/f"qos-nexus-qec-r5/certificate/optimized-{basis}{d}.json"
            actual=digest_file(p)
            req(pins[str(p.relative_to(ROOT))]==actual,"frozen source drift")
            x=json.loads(p.read_text())
            req(x["passed"] and x["distance"]==d and x["basis"]==basis
                and x["physical_qubits"]==2*d*d-1,"inner identity")
            pins2[basis]=actual;q.append(Fraction(x["per_memory_upper"]))
        rows.append((d,2*d*d-1,Upper.from_fraction(max(q)),pins2))
    manifest=json.loads((ROOT/"r7/manifest.json").read_text())
    q=[];pins2={}
    for basis in "xz":
        p=ROOT/f"r7/evidence/high-distance-{basis}.json"
        actual=digest_file(p)
        req(manifest[str(p.relative_to(ROOT/"r7"))]==actual,"R7 source drift")
        x=json.loads(p.read_text())
        req(x["distance"]==101 and x["basis"]==basis and x["physical_qubits"]==20401
            and Fraction(x["risk_upper"])==Fraction(x["finite"])+Fraction(x["tail"]),"R7 axis")
        pins2[basis]=actual;q.append(Fraction(x["risk_upper"]))
    rows.append((101,20401,Upper.from_fraction(max(q)),pins2))
    return rows


def geometry(m,t):
    n=(1<<m)-1;poly=bch.PRIMITIVE[m]
    alpha=[bch.gf_pow(2,j,m,poly) for j in range(n)]
    req(set(alpha)==set(range(1,n+1)) and bch.gf_pow(2,n,m,poly)==1,"field generator")
    # Independent generator multiplication and inverses. Every nonzero
    # field element appears once, and product with its inverse is one.
    req(all(bch.gf_mul(a,alpha[-i%n],m,poly)==1 for i,a in enumerate(alpha)),"field inverses")
    raw=[]
    for e in range(1,2*t,2):
        vals=[alpha[e*j%n] for j in range(n)]
        for bit in range(m):raw.append(sum(1<<j for j,x in enumerate(vals) if x>>bit&1))
    H=list(bch.row_basis(raw).values())
    k=n-2*len(H)
    if k<=0 or any(bch.dot(a,b) for a in H for b in H):return None
    # All consecutive exponents 1..2t must be covered by odd roots and
    # Frobenius orbits. Vandermonde on distinct nonzero support then
    # excludes every nonzero classical word of weight <= 2t.
    covered=set()
    for e in range(1,2*t,2):
        for _ in range(m):covered.add(e%n);e=2*e%n
    req(set(range(1,2*t+1))<=covered,"BCH root coverage")
    req(all(bch.in_span(H,x) for x in raw),"root matrix span")
    return dict(m=m,t=t,n=n,k=k,distance_lower=2*t+1,
                H_sha256=hashlib.sha256(json.dumps(H).encode()).hexdigest())


def order(a,b):
    # For exact unrounded log bounds, c/(power-1) ascending minimizes
    # composition constant at fixed multiset. The outward rounding also
    # occurs in this canonical order; no claim optimal over all orders.
    x=comb(a["n"],a["t"]+1)**b["t"]
    y=comb(b["n"],b["t"]+1)**a["t"]
    return (x>y)-(x<y)


def evaluate(inner,seq):
    d,phys,p,pins=inner
    n=k=1;steps=[]
    for c in seq:
        p=p.power_subset(c["n"],c["t"])
        n*=c["n"];k*=c["k"]
        steps.append(p.json())
    tiles=(N+k-1)//k
    upper=p.times(2*tiles)
    return dict(inner_distance=d,inner_physical_slots=phys,
                inner_certificate_pins=pins,inner_upper=inner[2].json(),
                levels=[dict(c) for c in seq],level_uppers=steps,
                inner_blocks_per_tile=n,capacity_per_tile=k,tiles=tiles,
                physical_inner_slots=phys*n*tiles,logical_capacity=k*tiles,
                joint_probability_upper=upper.json()),upper


def verified_r8_inner():
    """Additional admitted direct circuits, with independent APEDP receipts."""
    rows=source_inner()
    for d in (151,201,251):
        q=[];pins={}
        for b in "xz":
            p=HERE/f"evidence/{b}{d}.json"
            a=json.loads(p.read_text())
            v=json.loads((HERE/f"evidence/apedp-{b}{d}.json").read_text())
            req(a["basis"]==b and a["distance"]==d and a["physical_qubits"]==2*d*d-1
                and v["passed"] is True and v["basis"]==b and v["distance"]==d
                and v["per_memory_upper"]==a["per_memory_upper"]
                and v["quotient_sha256"]==a["quotient_sha256"]
                and v["vector_sha256"]==a["vector_sha256"],"R8 independent admission")
            q.append(Fraction(a["per_memory_upper"]));pins[b]=digest_file(p)
        u=json.loads((HERE/f"evidence/union{d}.json").read_text())
        req(u["source_sha256"]==pins and Fraction(u["union_10M_probability"])==
            min(1,sum(q)*N),"R8 exact union source")
        rows.append((d,2*d*d-1,Upper.from_fraction(max(q)),pins))
    return rows


def search(sources=None):
    # Finite bounded catalogue including higher-rate codes, verified
    # exactly by CSS algebra and Vandermonde root coverage.
    catalogue=[]
    for m in (3,5,6,7,8,9,10):
        for t in (1,2,3,4,5,6,7,9,11,15,19,23,27,31):
            if 2*t>=(1<<m)-1:continue
            c=geometry(m,t)
            if c is not None:catalogue.append(c)
    catalogue.sort(key=cmp_to_key(order))
    # Restrict the portfolio to radius/rate frontier per n and target
    # through exact search, not billions of redundant permutations.
    # All single codes and all pairs/triples/quadruples are tested. Longer ladders
    # repeat a single code to avoid a combinatorial explosion.
    inner=source_inner() if sources is None else sources;best={};evaluations=0
    def check(seq):
        nonlocal evaluations
        n=k=1
        for c in seq:
            n*=c["n"];k*=c["k"]
        tiles=(N+k-1)//k
        for source in inner:
            evaluations+=1
            cost=source[1]*n*tiles
            targets=[t for t in TARGETS if t not in best or cost<=best[t][0][0]]
            if not targets:
                continue
            q=source[2]
            for c in seq:q=q.power_subset(c["n"],c["t"])
            q=q.times(2*tiles)
            for target in targets:
                if q.le_power(target+2): # target is expressed in percent
                    old=best.get(target);score=(cost,q.key(),len(seq))
                    if old is None or score<old[0]:
                        row,independent=evaluate(source,seq)
                        req(q==independent and row["physical_inner_slots"]==cost,"search replay")
                        best[target]=(score,row)
    for length in (1,2,3,4):
        for seq in combinations_with_replacement(catalogue,length):check(seq)
    for c in catalogue:
        for length in range(5,13):check([c]*length)
    req(set(best)==set(TARGETS),"finite portfolio did not meet requested ladder")
    return dict(scope=SCOPE,evaluations=evaluations,
                code_catalogue=catalogue,portfolio_scope="all canonical multisets of 1–4 layers plus single-code repetitions of depth 5–12; exact cost pruning, no global architecture optimality",targets=[dict(target_percent_exponent=t,**best[t][1]) for t in TARGETS],
                family_theorem="For any fixed verified code with a=t+1>1, C=binomial(n,a), p0*C**(1/(a-1))<1 implies p_l<=C**((a**l-1)/(a-1))*p0**(a**l) -> 0; resource n**l, capacity k**l. Exact rounded bounds checked separately; no zero error or noisy outer operations.")


def arbitrary(target):
    """For every finite positive target exponent, find a verified ladder.
    A fixed admitted BCH construction is enough; no unbounded search.
    """
    req(type(target) is int and target>0,"positive finite target exponent")
    source=next(r for r in source_inner() if r[0]==31)
    c=geometry(9,15)
    req(c is not None,"fixed BCH code geometry")
    p=source[2]
    # Check C*p0**t < 1, sufficient for strictly contracting recurrence
    # q_(i+1) <= C*q_i**(t+1). The unrounded formula tends to zero.
    C=comb(c["n"],c["t"]+1)
    contraction=Upper.rounded(C*p.m**c["t"],p.e*c["t"])
    req(contraction.key()<Upper(1,0).key(),"contraction")
    levels=[]
    while True:
        row,q=evaluate(source,levels)
        if q.le_power(target+2):break
        nxt=p.power_subset(c["n"],c["t"])
        req(nxt.key()<p.key(),"rounded recurrence did not contract")
        p=nxt;levels.append(c)
    return dict(scope=SCOPE,target_percent_exponent=target,
                fixed_code=c,initial_contraction_upper=contraction.json(),
                depth=len(levels),**row)


def test_decoders(report,folder):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    codes={(c["m"],c["t"]) for r in report["targets"] for c in r["levels"]}
    decoded=[]
    for m,t in sorted(codes):
        c=bch.code(m,t);g=geometry(m,t)
        H=[int(x,16) for x in c["H"]]
        req(g["k"]==c["k"] and hashlib.sha256(json.dumps(H).encode()).hexdigest()==g["H_sha256"],"code implementation")
        tag=f"n{c['n']}-t{t}"
        with (folder/(tag+"-decoder.txt")).open("w") as f:
            f.write(f"{c['n']} {c['k']} {t} {m} {c['primitive_polynomial']}\n")
            for key in ("logical_X","logical_Z"):
                masks=[int(v,16) for v in c[key]]
                for i in range(c["n"]):
                    ls=[j for j,v in enumerate(masks) if v>>i&1]
                    f.write(str(len(ls))+" "+" ".join(map(str,ls))+"\n")
        decoded.append(dict(m=m,t=t,n=c["n"],k=c["k"],matrix_sha256=bch.digest(c),
                            decoder_sha256=digest_file(folder/(tag+"-decoder.txt"))))
    manifest=folder/"test.txt"
    manifest.write_text(str(len(decoded))+"\n"+"\n".join(f"1 1 n{c['n']}-t{c['t']}" for c in decoded)+"\n")
    binary=folder/"decode"
    subprocess.run(["g++","-O3","-std=c++17",str(ROOT/"qos-nexus-qec-r5/composition/inner_bch_decode.cpp"),"-o",str(binary)],check=True)
    actual=json.loads(subprocess.check_output([str(binary),str(folder),"test","x","0","2027010101",str(manifest)],text=True))
    req(actual["passed"] and actual["actual_correctable_cases"]==100*sum(c["t"]+1 for c in decoded),"actual decoder tests")
    return dict(codes=decoded,**actual)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--target-percent-exponent",type=int)
    parser.add_argument("--r8-sources",action="store_true")
    args=parser.parse_args()
    if args.target_percent_exponent is not None:
        report=arbitrary(args.target_percent_exponent)
    else:
        report=search(verified_r8_inner() if args.r8_sources else None)
        with tempfile.TemporaryDirectory() as work:report["decoder_verification"]=test_decoders(report,work)
    print(json.dumps(report,indent=2))
