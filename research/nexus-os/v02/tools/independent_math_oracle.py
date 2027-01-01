#!/usr/bin/env python3
"""Independent R14 bounded discovery oracle; standard-library Fraction RREF.

This checks the promised *finite-data* contract, not universal mathematical
truth. Candidate generation is independent of the Rust algorithms.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import itertools
import json
import math
import random
from collections import Counter
from dataclasses import dataclass, asdict
from fractions import Fraction
from pathlib import Path
from typing import Sequence

MAX_ABS = 1_000_000
MAX_LEN = 64
I64_MAX = (1 << 63) - 1
VERSION = 1
SEED = 21071401

@dataclass(frozen=True)
class Case:
    label: str
    kind: int
    train: int
    values: tuple[int, ...]
    group: str
    # Only for deliberate stress cases, where the safe native bounds may
    # preclude a mathematically well-defined output.
    conservative: bool = False

def rref(rows):
    a = [[Fraction(x) for x in row] for row in rows]
    if not a:
        return a, []
    nr, nc = len(a), len(a[0])
    pivots = []
    r = 0
    for j in range(nc):
        p = next((i for i in range(r, nr) if a[i][j]), None)
        if p is None:
            continue
        a[r], a[p] = a[p], a[r]
        lead = a[r][j]
        a[r] = [v / lead for v in a[r]]
        for k in range(nr):
            if k != r and a[k][j]:
                f = a[k][j]
                a[k] = [v - f * w for v, w in zip(a[k], a[r])]
        pivots.append(j)
        r += 1
        if r == nr:
            break
    return a, pivots

def unique_linear(rows: Sequence[Sequence[int]], rhs: Sequence[int], dim: int):
    if len(rows) < dim + 1 or len(rows) != len(rhs):
        return None
    a, pivots = rref([list(row) + [v] for row, v in zip(rows, rhs)])
    if len(pivots) != dim or pivots != list(range(dim)):
        return None
    return tuple(a[i][-1] for i in range(dim))

def homogeneous_1d(rows, dim):
    if len(rows) < dim:
        return None
    a, pivots = rref(rows)
    if len(pivots) != dim - 1:
        return None
    j, = set(range(dim)) - set(pivots)
    v = [Fraction(0)] * dim
    v[j] = Fraction(1)
    for i, p in enumerate(pivots):
        v[p] = -a[i][j]
    return v

def rational_coefficients(vals):
    denom = math.lcm(*(v.denominator for v in vals))
    c = [int(v * denom) for v in vals]
    assert denom > 0
    assert math.gcd(denom, *c) == 1
    return c, denom

def primitive(vals):
    c, _ = rational_coefficients(vals)
    g = math.gcd(*c)
    assert g > 0
    c = [v // g for v in c]
    if next(v for v in c if v) < 0:
        c = [-v for v in c]
    return c

def output_acceptable(coeffs, d):
    return 0 < d <= I64_MAX and all(-(1 << 63) <= v <= I64_MAX for v in coeffs)

def valid_case(c):
    if c.kind not in (1, 2, 3) or type(c.train) is not int:
        return False
    if not 0 < len(c.values) <= MAX_LEN:
        return False
    if any(type(v) is not int or abs(v) > MAX_ABS for v in c.values):
        return False
    if c.kind == 3 and len(c.values) % 2:
        return False
    n = len(c.values) // 2 if c.kind == 3 else len(c.values)
    return {1:2,2:3,3:3}[c.kind] <= c.train < n and n - c.train >= 2

def polynomial(values, train):
    for dim in range(1, 7):
        rows = [[math.comb(n, k) for k in range(dim)] for n in range(train)]
        c = unique_linear(rows, values[:train], dim)
        if c is None:
            continue
        if any(v.denominator != 1 for v in c):
            return None
        coeff = [int(v) for v in c]
        if all(sum(v * math.comb(n, k) for k, v in enumerate(coeff)) == values[n]
               for n in range(train, len(values))):
            return coeff, 1
        # Failing a genuinely minimal determined training model may not
        # be rescued by choosing a more elaborate family from the holdout:
        # any determined polynomial fitting the same training data is identical.
        return None
    return None

def recurrence(values, train):
    for order in range(1, 3):
        rows = [[values[i-j-1] for j in range(order)] for i in range(order, train)]
        c = unique_linear(rows, values[order:train], order)
        if c is None:
            continue
        if all(sum(v * values[i-j-1] for j, v in enumerate(c)) == values[i]
               for i in range(train, len(values))):
            return rational_coefficients(c)
        # A failed holdout may never steer the selection to another model.
        return None
    return None

def features(p, dim):
    x, y = p
    if dim == 3:
        return [1, x, y]
    return [1, x, y, x*x, x*y, y*y]

def geometry(values, train):
    pts = list(zip(values[::2], values[1::2]))
    t = pts[:train]
    if len(set(pts)) != len(pts):
        return None
    for dim in (3, 6):
        rows = [features(p, dim) for p in t]
        vals = homogeneous_1d(rows, dim)
        if vals is None:
            continue
        c = primitive(vals)
        if all(sum(a*b for a, b in zip(c, features(p, dim))) == 0 for p in pts[train:]):
            return c, 1
        # Once the training geometry is uniquely determined, the holdout
        # serves as a falsifier, not a way to tune the geometry.
        return None
    return None

def oracle(c: Case):
    if not valid_case(c):
        return None
    n = len(c.values) // 2 if c.kind == 3 else len(c.values)
    a = [c.kind, 2, 0, c.train, n-c.train, 0, 0, 0, 0, 0, 0, 0]
    model = {1: polynomial, 2: recurrence, 3: geometry}[c.kind](c.values, c.train)
    if model is not None:
        coeff, denom = model
        if output_acceptable(coeff, denom):
            a = [c.kind, 1, len(coeff), c.train, n-c.train, denom] + coeff + [0]*(6-len(coeff))
    return a

def points_case(label, ps, train, group, conservative=False):
    return Case(label, 3, train, tuple(itertools.chain.from_iterable(ps)), group, conservative)

def cases():
    rng = random.Random(SEED)
    out = []
    # Every degree separately exercised, with shifted sequence origins,
    # nontrivial negative coefficients, and independently mutated holdout.
    for deg in range(6):
        for k in range(24):
            d = deg + 1
            c = [rng.randint(-30, 30) for _ in range(d)]
            if not c[-1]:
                c[-1] = -13
            train = d + 1 + (k % 3)
            n = train + 2 + k % 4
            offset = rng.randint(-3, 3)
            # Shifted Newton sequence: generalized signed binomial.
            def choose(v, j):
                return math.prod(v-i for i in range(j)) // math.factorial(j)
            seq = tuple(sum(co*choose(i+offset,j) for j,co in enumerate(c)) for i in range(n))
            out.append(Case(f"poly-d{deg}-{k}",1,train,seq,"positive"))
            b = list(seq); b[-1] += 1 if b[-1] < MAX_ABS else -1
            out.append(Case(f"poly-d{deg}-{k}-holdout-defect",1,train,tuple(b),"negative"))
    out += [
        Case("poly-under-sampled-quintic",1,6,tuple(i**5 for i in range(8)),"ambiguous"),
        Case("poly-sextic",1,8,tuple(i**6 for i in range(10)),"negative"),
        Case("poly-64constant-near-bound",1,62,(999999,)*64,"stress"),
        Case("poly-64linear-near-bound",1,60,tuple(999999-25000*i for i in range(64)),"stress"),
        Case("poly-signed-alternating-at-cap",1,62,tuple((-1)**i*MAX_ABS for i in range(64)),"negative"),
    ]
    # Rational geometric ratios; integer sequences remain exact.
    for k in range(80):
        a,b = rng.choice([(0,1),(1,1),(-1,1),(2,1),(-2,1),(3,2),(-3,2),(1,2),(-1,2),(2,3)])
        n = 6 + k%2
        scale = rng.choice([-3,-2,-1,1,2,3])
        vals = tuple(scale*(a**i)*(b**(n-1-i)) for i in range(n))
        train = n-2
        out.append(Case(f"rec-geometric-{k}",2,train,vals,"positive"))
        v=list(vals);v[-1]+=1
        out.append(Case(f"rec-geometric-{k}-holdout-defect",2,train,tuple(v),"negative"))
    # Select only truly order-two trajectories; do not assume seed
    # parameters are identifiable from a degenerate observed prefix.
    for k in range(100):
        a,b = rng.randint(-3,3), rng.choice([-3,-2,-1,1,2,3])
        v=[rng.choice([-3,-2,-1,1,2,3]),rng.randint(-4,4)]
        n=8+k%3
        while len(v)<n: v.append(a*v[-1]+b*v[-2])
        train=n-2
        model=recurrence(v,train)
        if model is None or len(model[0])!=2: continue
        out.append(Case(f"rec-two-{k}",2,train,tuple(v),"positive"))
        v[-1]+=1
        out.append(Case(f"rec-two-{k}-holdout-defect",2,train,tuple(v),"negative"))
    # Rational order-two recurrences generated by two distinct integer
    # exponential modes after a common denominator rescaling.
    for k in range(30):
        lam, mu = rng.sample([-3,-2,-1,1,2,3],2)
        d=rng.choice([2,3])
        n=8
        scale=rng.choice([-3,-2,-1,1,2,3])
        vals=tuple((scale*lam**i+mu**i)*d**(n-1-i) for i in range(n))
        if max(map(abs,vals))>MAX_ABS: continue
        model=recurrence(vals,6)
        if model and len(model[0])==2:
            out.append(Case(f"rec-rational-two-{k}",2,6,vals,"positive"))
            v=list(vals);v[-1]+=1
            out.append(Case(f"rec-rational-two-{k}-defect",2,6,tuple(v),"negative"))
    out.extend([
        Case("rec-zero-unidentifiable",2,6,(0,)*8,"ambiguous"),
        Case("rec-two-under-sampled",2,4,(1,1,2,3,5,8),"ambiguous"),
        Case("rec-random-no-law",2,6,(7,2,-9,4,0,8,-2,3),"negative"),
        Case("rec-long-zero-after-nonzero",2,62,(MAX_ABS,)+(0,)*63,"stress"),
        Case("rec-large-alternating",2,62,tuple((-1)**i *MAX_ABS for i in range(64)),"stress"),
    ])
    # Linear loci: arbitrary integer directions, translated, shuffled.
    for k in range(64):
        v=(rng.randint(-9,9),rng.randint(-9,9))
        if v==(0,0): v=(1,0)
        x,y=rng.randint(-50,50),rng.randint(-50,50)
        t=rng.sample(range(-20,21),8)
        pts=[(x+j*v[0],y+j*v[1]) for j in t]
        train=5
        out.append(points_case(f"geo-line-{k}",pts,train,"positive"))
        z=pts[-1]
        bad=(z[0]+(1 if v[1] else 0),z[1]+(0 if v[1] else 1))
        out.append(points_case(f"geo-line-{k}-defect",pts[:-1]+[bad],train,"negative"))
    # Nonlinear: distinct parameter points on a parabola, circle or
    # rectangular hyperbola under arbitrary unimodular affine transforms.
    circle=[(3,4),(4,3),(-3,4),(-4,3),(3,-4),(4,-3),(-3,-4),(-4,-3),(5,0),(-5,0),(0,5),(0,-5)]
    hyperbola=[(v,60//v) for v in [-60,-30,-20,-15,-12,-10,-6,-5,-4,-3,-2,-1,1,2,3,4,5,6,10,12,15,20,30,60]]
    for family in ("parabola","circle","hyperbola"):
        for k in range(32):
            if family=="parabola":
                src=[(t,t*t) for t in rng.sample(range(-15,16),9)]
            else: src=rng.sample(circle if family=="circle" else hyperbola,9)
            # det=1: independent affine rotation/shear, including skew charts.
            shear=rng.randint(-4,4)
            sx,sy=rng.randint(-40,40),rng.randint(-40,40)
            pts=[(x+shear*y+sx,y+sy) if k%2 else (y+shear*x+sx,-x+sy) for x,y in src]
            out.append(points_case(f"geo-{family}-{k}",pts,7,"positive"))
            z=pts[-1];bad=(z[0]+1,z[1])
            c=points_case(f"geo-{family}-{k}-defect",pts[:-1]+[bad],7,"negative")
            # Move until the holdout point genuinely violates the law, instead
            # of assuming a one-step perturbation is always off-curve.
            while geometry(c.values,c.train) is not None:
                bad=(bad[0]+1,bad[1]); c=points_case(c.label,pts[:-1]+[bad],7,"negative")
            out.append(c)
    out.extend([
        points_case("geo-repeated-point-ambiguous",[(1,2)]*8,6,"ambiguous"),
        points_case("geo-holdout-repeats-training",[(i,i*i) for i in range(6)]+[(0,0),(1,1)],6,"ambiguous"),
        points_case("geo-holdout-only-one-fresh-point",[(i,i) for i in range(5)]+[(8,8),(8,8)],5,"ambiguous"),
        points_case("geo-underdetermined",[(i,i*i) for i in range(7)],5,"ambiguous"),
        points_case("geo-general-position",[(i,i**3+i) for i in range(9)],7,"negative"),
        points_case("geo-near-cap-line",[(900000-100*i,-999999+101*i) for i in range(9)],7,"stress"),
        points_case("geo-large-translation-parabola",[(999000+t,999000+t*t) for t in range(-4,5)],7,"stress",True),
        points_case("geo-large-translation-circle",[(998000+100*x,-998000+100*y) for x,y in circle[:9]],7,"stress",True),
        points_case("geo-large-cubic-no-law",[(999900+t,995000+t**3) for t in range(-4,5)],7,"negative",True),
    ])
    # Cases with valid buffers but invalid format; structural rejection
    # must leave all output words unchanged.
    out += [
        Case("bad-kind",99,4,(1,2,3,4,5,6),"malformed"),
        Case("bad-negative-train",1,-1,(1,2,3,4,5,6),"malformed"),
        Case("bad-zero-train",2,0,(1,2,3,4,5,6),"malformed"),
        Case("bad-poly-too-short-train",1,1,(4,4,4,4),"malformed"),
        Case("bad-rec-too-short-train",2,2,(1,2,4,8),"malformed"),
        Case("bad-geo-too-short-train",3,2,(1,2,2,3,3,4,4,5),"malformed"),
        Case("bad-holdout-too-short",1,4,(1,2,3,4,5),"malformed"),
        Case("bad-empty",1,1,(),"malformed"),
        Case("bad-length-cap",2,62,tuple(range(65)),"malformed"),
        Case("bad-value-cap",1,4,(1,2,3,4,5,MAX_ABS+1),"malformed"),
        Case("bad-negative-bound",1,4,(1,2,-MAX_ABS-1,4,5,6),"malformed"),
        Case("bad-i64-min",2,4,(1,2,-(1<<63),4,5,6),"malformed"),
        Case("bad-train-end",1,6,(1,2,3,4,5,6),"malformed"),
        Case("bad-conic-odd-length",3,3,(1,2,3,4,5,6,7,8,9,10,11),"malformed"),
    ]
    # Ensure panel contains the labels it advertises.
    for c in out:
        e=oracle(c)
        if c.group=="positive":
            assert e is not None and e[1]==1, (c,e)
        if c.group in ("negative","ambiguous"):
            assert e is not None and e[1]==2,(c,e)
        if c.group=="malformed":
            assert e is None,c
    assert len({c.label for c in out})==len(out)
    # Count distinct actual ABI input/partition combinations only.
    unique = {}
    for c in out:
        unique.setdefault((c.kind,c.train,c.values),c)
    return list(unique.values())

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()

def certificate(c: Case, receipt: list[int]):
    body={"version":VERSION,"case":asdict(c),"receipt":receipt}
    # Consistent round trip JSON (tuple vs list is immaterial).
    return {"body":body,"digest":digest(body)}

def verify_certificate(cert, expected_case: Case | None = None):
    """False on malformed/binding/semantic errors; never trust digest alone."""
    try:
        if set(cert)!={"body","digest"} or cert["digest"]!=digest(cert["body"]): return False
        body=cert["body"]
        if set(body)!={"version","case","receipt"} or type(body["version"]) is not int or body["version"]!=VERSION: return False
        d=body["case"]
        if set(d)!={"label","kind","train","values","group","conservative"}: return False
        if type(d["kind"]) is not int or type(d["conservative"]) is not bool: return False
        if type(d["label"]) is not str or type(d["group"]) is not str: return False
        c=Case(**{**d,"values":tuple(d["values"])})
        if expected_case is not None and c!=expected_case: return False
        receipt=body["receipt"]
        if not isinstance(receipt,list) or len(receipt)!=12 or any(type(x) is not int for x in receipt): return False
        exp=oracle(c)
        return bool(exp and exp[1]==1 and receipt==exp)
    except (KeyError,TypeError,ValueError,ArithmeticError,OverflowError):
        return False

def exercise_tamper(c, y):
    import copy
    a=certificate(c,list(y))
    assert verify_certificate(a,c)
    z=copy.deepcopy(a); z["body"]["receipt"][6]+=1
    assert not verify_certificate(z,c) # invalid digest
    z["digest"]=digest(z["body"])
    assert not verify_certificate(z,c) # resealed false candidate
    q=copy.deepcopy(a); q["body"]["case"]["values"]=list(c.values)
    q["body"]["case"]["values"][-1]+=1
    q["digest"]=digest(q["body"])
    assert not verify_certificate(q,c) # resealed different data
    v=copy.deepcopy(a);v["body"]["case"]["train"]-=1
    v["digest"]=digest(v["body"])
    assert not verify_certificate(v,c) # resealed different split
    u=copy.deepcopy(a);u["body"]["receipt"][2]=7;u["digest"]=digest(u["body"])
    assert not verify_certificate(u,c) # wrong shape
    return 5

def call_native(f,c):
    values=(ctypes.c_int64*max(1,len(c.values)))(*c.values)
    out=(ctypes.c_int64*12)(*([123456789]*12))
    rc=f(c.kind,c.train,values,len(c.values),out)
    return rc,list(out)

def run(library=None, output=None):
    f=None
    replay=None
    if library:
        so=ctypes.CDLL(str(Path(library).resolve()))
        f=so.nx_math_discover
        f.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.POINTER(ctypes.c_int64),ctypes.c_uint32,ctypes.POINTER(ctypes.c_int64)]
        f.restype=ctypes.c_int32
        replay=so.nx_math_replay
        replay.argtypes=f.argtypes
        replay.restype=ctypes.c_int32
    summary=Counter(); panel=cases(); records=[]; err=[]
    for c in panel:
        e=oracle(c)
        rc,y=(0,e) if e is not None else (1,[123456789]*12)
        if f: rc,y=call_native(f,c)
        summary[f"kind{c.kind}:{c.group}"]+=1
        if e is None:
            if rc!=1 or y!=[123456789]*12: err.append((c.label,"malformed",e,rc,y))
        else:
            if rc!=0: err.append((c.label,"valid-return",e,rc,y))
            elif e[1]==1 and y==e:
                summary["exact_admitted"]+=1
                summary["tamper_rejected"]+=exercise_tamper(c,y)
                if replay:
                    def check_native_replay(v, candidate, train=c.train, kind=c.kind):
                        a=(ctypes.c_int64*len(v))(*v)
                        b=(ctypes.c_int64*12)(*candidate)
                        return replay(kind,train,a,len(v),b)
                    if check_native_replay(c.values,y)!=1: err.append((c.label,"native-replay-admission"))
                    else: summary["native_replay_admitted"]+=1
                    for j in range(12):
                        bad=list(y); bad[j]+=1
                        if check_native_replay(c.values,bad)!=0:
                            err.append((c.label,"native-replay-mutated-field",j))
                        else: summary["native_replay_field_mutation_refused"]+=1
                    bad_values=list(c.values)
                    if c.kind==3:
                        # Deliberately move geometry holdout to a training point,
                        # which violates the independent split distinctness rule
                        # even when residual remains zero.
                        bad_values[-2:]=bad_values[:2]
                    else:
                        bad_values[-1]+=1 if bad_values[-1]<MAX_ABS else -1
                    if check_native_replay(bad_values,y)!=0: err.append((c.label,"native-replay-mutated-holdout"))
                    else: summary["native_replay_holdout_mutation_refused"]+=1
                    if check_native_replay(c.values,y,train=c.train-1)!=0: err.append((c.label,"native-replay-mutated-split"))
                    else: summary["native_replay_split_mutation_refused"]+=1
            elif e[1]==2 and y==e:
                summary["exact_abstention"]+=1
                if replay:
                    a=(ctypes.c_int64*len(c.values))(*c.values)
                    b=(ctypes.c_int64*12)(*y)
                    if replay(c.kind,c.train,a,len(c.values),b)!=0:err.append((c.label,"abstention-replay"))
                    else: summary["native_replay_abstention_refused"]+=1
            elif e[1]==1 and c.conservative and y==[c.kind,2,0,c.train,e[4],0,0,0,0,0,0,0]:
                summary["conservative_safe_refusal"]+=1
            else:
                err.append((c.label,"oracle-mismatch",e,rc,y))
        records.append({"case":asdict(c),"expected":e,"observed":y,"rc":rc})
    if f:
        # Additional raw pointer malformed controls. No undefined C buffers:
        # use exactly allocated correct storage, and null pointers.
        vals=(ctypes.c_int64*6)(1,2,3,4,5,6)
        out=(ctypes.c_int64*12)(*([123456789]*12))
        if f(1,4,None,6,out)!=1 or list(out)!=[123456789]*12:err.append(("null-input",))
        if f(1,4,vals,6,None)!=1:err.append(("null-output",))
        summary["ffi_pointer_controls"]+=2
        # These are valid residual identities without a unique mathematical
        # model. Both the independently rank-certified native replay and
        # the external Fraction oracle must refuse them.
        scope=[
            (Case("zero-rec-ambiguous-replay",2,6,(0,)*8,"scope"),[2,1,1,6,2,1,3,0,0,0,0,0]),
            (points_case("line-nonminimal-quadratic",[(i,0) for i in range(8)],6,"scope"),[3,1,6,6,2,1,0,0,0,0,0,1]),
        ]
        for c,r in scope:
            a=(ctypes.c_int64*len(c.values))(*c.values)
            b=(ctypes.c_int64*12)(*r)
            if replay(c.kind,c.train,a,len(c.values),b)!=0:err.append((c.label,"native-rank-gate-failed"))
            else:summary["scope_counterexamples_native_refused"]+=1
            if verify_certificate(certificate(c,r),c):err.append((c.label,"independent-uniqueness-gate-failed"))
            else:summary["scope_counterexamples_independent_refused"]+=1
        # Raw pointer controls on replay are return false, not malformed=1.
        good=(ctypes.c_int64*12)(1,1,2,4,2,1,1,1,0,0,0,0)
        if replay(1,4,None,6,good)!=0:err.append(("replay-null-input",))
        if replay(1,4,vals,6,None)!=0:err.append(("replay-null-receipt",))
        summary["ffi_replay_pointer_controls"]+=2
    report={"schema":VERSION,"seed":SEED,"library_mode":bool(f),"cases":len(panel),"counts":dict(sorted(summary.items())),"failures":err,"records":records}
    if output:
        Path(output).write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="records"},indent=2))
    if err:
        raise SystemExit(1)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--library", help="Actual linked shared library exporting nx_math_discover")
    p.add_argument("--output",help="JSON full receipt destination")
    a=p.parse_args()
    run(a.library,a.output)
