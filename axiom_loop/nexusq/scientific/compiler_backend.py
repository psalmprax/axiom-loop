"""Finite scientific backend: exact Clifford+T/CCX portfolio, host only."""
from __future__ import annotations
from functools import lru_cache
from pathlib import Path
import hashlib,json,subprocess,time,itertools,os
from axiom_loop.nexusq.language import Program,ARITY
from axiom_loop.nexusq.developer_workspace import render_nq,exact_equivalence,NativeRefusal
from axiom_loop.nexusq import discover as dl
from apedp_dyn import omega_qdc_unitary as ap
from axiom_gtc import r40_phase_compiler as gtc
from axiom_gtc.continuous_heisenberg import PhaseAngle
SCHEMA="nexus.scientific.operation.v1"
RESULT="nexus.scientific.result.v1"
OP="quantum.compiler.optimize"
MAX_GATES=64
MAX_WIDTH=4
ORDER=("ccx","ccz","native_t","native_cx","native_t_depth","native_depth","gates","logical_depth","peak_workspace","native_gates")
P={"T":1,"S":2,"Z":4,"SDG":6,"TDG":7}
PHASES={0:(),1:("T",),2:("S",),3:("S","T"),4:("Z",),5:("Z","T"),6:("SDG",),7:("TDG",)}
POLICY="""discover fn optimize_circuit(circuit: Circuit){ objective { minimize toffoli_count; minimize peak_workspace; minimize execution_cost; } constraints { preserve mathematical_equivalence; preserve quantum_phase; preserve output_contract; } search budget = 32; verify using APEDP; return best_verified_candidate; }"""
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
def sha(v):return hashlib.sha256(canonical(v)).hexdigest()
def file_sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def operation(width,gates,budget=24):
    params={"width":width,"gates":[list(g) for g in gates],"budget":budget}
    return {"schema":SCHEMA,"operation":OP,"input_sha256":sha(params),"params":params}
def parse(req):
    if type(req) is not dict or set(req)!={"schema","operation","input_sha256","params"} or req["schema"]!=SCHEMA or req["operation"]!=OP:raise ValueError("operation schema")
    q=req["params"]
    if type(q) is not dict or set(q)!={"width","gates","budget"}:raise ValueError("typed parameters")
    n,g,b=q["width"],q["gates"],q["budget"]
    if type(n) is not int or not 1<=n<=MAX_WIDTH or type(b) is not int or not 4<=b<=64 or type(g) is not list or len(g)>MAX_GATES or any(type(x) is not list or not 2<=len(x)<=4 for x in g):
        raise ValueError("circuit/resource budget")
    p=Program("scientific",n,tuple(tuple(x) for x in g))
    if type(req["input_sha256"]) is not str or req["input_sha256"]!=sha(q):raise ValueError("operation source identity")
    return p,b
def metrics(p):
    ready=[0]*p.width
    for _,*qs in p.gates:
        d=1+max(ready[q] for q in qs)
        for q in qs:ready[q]=d
    r=ap.resources(p.width,tuple(dl.lower_native(p.gates)))
    return {"ccx":sum(x[0]=="CCX" for x in p.gates),"ccz":sum(x[0]=="CCZ" for x in p.gates),
            "native_t":r["t"],"native_cx":r["cx"],"native_t_depth":r["t_depth"],"native_depth":r["depth"],
            "gates":len(p.gates),"logical_depth":max(ready),"peak_workspace":p.width,"native_gates":r["gates"]}
def dominates(new,old):
    return all(new[k]<=old[k] for k in ORDER) and any(new[k]<old[k] for k in ORDER)
def vector(m):return tuple(m[k] for k in ORDER)
def fullproof(original,candidate):
    if original.width!=candidate.width or original.copies!=candidate.copies:raise ValueError("interface")
    return dl.verify_apedp(original,candidate,ap)
def program(p,g):
    return Program(p.name,p.width,tuple(g),p.copies)
@lru_cache(maxsize=16384)
def commute(a,b):
    if not set(a[1:])&set(b[1:]):return True
    # Pure local exact independent Q(sqrt2,i) checker, including phase.
    wires=sorted(set(a[1:])|set(b[1:]))
    if len(wires)>4:return False
    mp={x:i for i,x in enumerate(wires)}
    x=tuple((g[0],*(mp[i] for i in g[1:])) for g in (a,b))
    try:exact_equivalence(Program("a",len(wires),x),Program("b",len(wires),x[::-1]));return True
    except NativeRefusal:return False
def pair(a,b):
    return dl._pair(a,b)
def new_local(p):
    g=p.gates
    for i,a in enumerate(g):
        # Local nonlinear geometry identities; entire candidate replay is mandatory.
        if i+2<len(g):
            b,c=g[i+1:i+3]
            if a[0]==c[0] and a[0] in ("CX","CCX","CCZ") and pair(a,c)==() and b[0]=="X":
                if a[0]=="CCZ" and b[1] in a[1:]:
                    other=[x for x in a[1:] if x!=b[1]]
                    yield "signed-conjugation",program(p,g[:i]+(b,("CZ",*other))+g[i+3:])
                elif b[1] in a[1:-1]:
                    target=a[-1]
                    other=[x for x in a[1:-1] if x!=b[1]]
                    delta=("X",target) if not other else ("CX",other[0],target)
                    yield "control-complement",program(p,g[:i]+(b,delta)+g[i+3:])
        # Commute exact overlapping gates, never skip an unresolved dependency.
        for j in range(i+1,len(g)):
            b=g[j];replace=pair(a,b)
            if replace is not None:
                yield "exact-commuting-pair",program(p,g[:i]+replace+g[i+1:j]+g[j+1:])
            if not commute(a,b):break
def blocks(g,allowed):
    i=0
    while i<len(g):
        if g[i][0] not in allowed:i+=1;continue
        j=i+1
        while j<len(g) and g[j][0] in allowed:j+=1
        if j-i>=2:yield i,j
        i=j
def geo_candidates(p,driver):
    for i,j in blocks(p.gates,{"CX","SWAP"}):
        c=[]
        for op,a,b in p.gates[i:j]:
            c.extend([(a,b)] if op=="CX" else [(a,b),(b,a),(a,b)])
        msg=f"{p.width} {len(c)}\n"+"".join(f"{a} {b}\n" for a,b in c)
        r=subprocess.run([str(driver)],input=msg,text=True,capture_output=True,check=True,timeout=5)
        rows=r.stdout.splitlines();n=int(rows[0]);q=tuple(("CX",*map(int,s.split())) for s in rows[1:])
        if len(q)!=n or n>MAX_GATES:raise ValueError("GEO response")
        yield "actual-GEO-linear-window",program(p,p.gates[:i]+q+p.gates[j:])
def gtc_candidates(p):
    for i,j in blocks(p.gates,{"CX","SWAP","CZ",*P}):
        rows=[]
        for op,*q in p.gates[i:j]:
            rows.append(("R",0,1<<q[0],PhaseAngle.pi(P[op],4)) if op in P else (op,*q))
        try:r=gtc.compile_phase(p.width,tuple(rows),enable_span=True)
        except (ValueError,ArithmeticError):continue
        for route,o in sorted(r["options"].items()):
            g=[]
            for op,*q in o["circuit"]:
                if op=="CX":g.append((op,*q))
                elif op=="R" and q[0]==0 and q[1].bit_count()==1 and q[2].r==0 and (q[2].p*4).denominator==1:
                    g.extend((z,q[1].bit_length()-1) for z in PHASES[int(q[2].p*4)%8])
                else:break
            else:
                if len(p.gates)-j+i+len(g)<=MAX_GATES:yield "actual-GTC-R40:"+route,program(p,p.gates[:i]+tuple(g)+p.gates[j:])
def baseline(original,library,geo_driver):
    """Existing portfolio, lexicographic best across raw-safe verified routes.

    Refeed the selected incumbent through existing LOOP/GEO/GTC up to three
    deterministic passes. No new overlapping identities participate.
    """
    rows=[];best=original;bm=metrics(best);raw=metrics(original)
    start=time.perf_counter();seen={original.digest};loop_evals=0
    for _ in range(3):
        prior=best.digest
        actual=dl.discover(POLICY,render_nq(best),library)
        loop_evals+=actual["evaluated"]
        proposals=[("actual-LOOP-discover32",Program.from_dict(actual["selected"]))]
        proposals.extend(("actual-LOOP:"+r["origin"],Program.from_dict(r["candidate"])) for r in actual["history"] if r["proof"]["status"]=="CERTIFIED")
        proposals.extend(geo_candidates(best,geo_driver));proposals.extend(gtc_candidates(best))
        for route,p in proposals:
            if p.digest in seen:continue
            seen.add(p.digest)
            m=metrics(p)
            if not dominates(m,raw):
                rows.append({"route":route,"status":"resource_refused","metrics":m});continue
            try:proof=fullproof(original,p)
            except (ValueError,ArithmeticError) as e:
                rows.append({"route":route,"status":"exact_refused","reason":str(e)});continue
            rows.append({"route":route,"status":"verified","metrics":m,"digest":p.digest})
            # Select lexicographically best among raw-safe candidate routes;
            # additional new optimization must dominate this strongest
            # admitted incumbent componentwise (not merely improve one cost).
            if vector(m)<vector(bm):best,bm=p,m
        if prior==best.digest:break
    return best,bm,rows,time.perf_counter()-start,loop_evals

def identity(library,geo_driver):
    import inspect
    modules={"loop":dl,"apedp":ap,"gtc":gtc}
    return {"library":file_sha(library),"geo_driver":file_sha(geo_driver),
            "compiler_backend":file_sha(__file__),
            **{k:file_sha(inspect.getfile(m)) for k,m in modules.items()}}
def run_operation(req,*,library,geo_driver,checkpoint=None):
    original,budget=parse(req)
    library=Path(library).resolve();geo_driver=Path(geo_driver).resolve()
    ids=identity(library,geo_driver)
    binding=sha({"operation":req,"sources":ids})
    start=time.perf_counter()
    incumbent,im,baseline_rows,old_elapsed,old_evals=baseline(original,library,geo_driver)
    baseproof=fullproof(original,incumbent)
    result=incumbent;bm=im
    proof=baseproof;rows=[];resumed=False
    cp=Path(checkpoint) if checkpoint else None
    if cp and cp.exists():
        if cp.is_symlink():raise ValueError("checkpoint symlink")
        with cp.open("rb") as f:raw=f.read(131073)
        if len(raw)>131072:raise ValueError("checkpoint budget")
        old=json.loads(raw)
        if type(old) is not dict or set(old)!={"schema","binding","incumbent","selected","proof"} or old["schema"]!=RESULT or old["binding"]!=binding or old["incumbent"]!=incumbent.to_dict():raise ValueError("checkpoint source/incumbent mismatch")
        result=Program.from_dict(old["selected"]);bm=metrics(result);proof=fullproof(original,result)
        if proof!=old["proof"] or (result.digest!=incumbent.digest and not dominates(bm,im)):raise ValueError("checkpoint proof/metrics mismatch")
        resumed=True
    else:
        visited={incumbent.digest};evaluated=0
        # The declared budget counts all new distinct candidate inspections,
        # including resource refusals. Greedy hill-climb with exact replay,
        # no assertion of global-optimality.
        while evaluated<budget:
            improved=False
            for route,c in itertools.chain(new_local(result),geo_candidates(result,geo_driver),gtc_candidates(result)):
                if c.digest in visited:continue
                visited.add(c.digest);evaluated+=1
                m=metrics(c)
                if dominates(m,bm):
                    try:p=fullproof(original,c)
                    except (ValueError,ArithmeticError) as e:rows.append({"route":route,"status":"refused_exact","reason":str(e)})
                    else:
                        rows.append({"route":route,"status":"promoted","before":bm,"after":m,"proof_sha256":sha(p)})
                        result,bm,proof=c,m,p;improved=True;break
                else:rows.append({"route":route,"status":"refused_resource","metrics":m})
                if evaluated>=budget:break
            if not improved:break
        if cp:
            cp.parent.mkdir(parents=True,exist_ok=True)
            data={"schema":RESULT,"binding":binding,"incumbent":incumbent.to_dict(),"selected":result.to_dict(),"proof":proof}
            with cp.open("xb") as f:f.write(canonical(data)+b"\n");f.flush();os.fsync(f.fileno())
    # Last, independent full signed-unitary comparison of actual selected circuit.
    if proof!=fullproof(original,result):raise ArithmeticError("proof replay disagreement")
    return {"schema":RESULT,"operation":OP,"input_sha256":req["input_sha256"],"source_sha256":ids["compiler_backend"],"backend":"AXIOM-LOOP+GEO+GTC exact compiler portfolio",
        "scope":"host finite 1..4 wire full-unitary logical compiler; not hardware cost or global optimum",
        "verified":True,"status":"promoted" if result.digest!=incumbent.digest else "retained_incumbent",
        "metrics":{"conventional_raw":metrics(original),"strongest_admitted_incumbent":im,"selected":bm,
                   "baseline_wall_seconds":old_elapsed,"campaign_wall_seconds":time.perf_counter()-start,
                   "new_candidate_inspections":len(rows),"incumbent_loop_proof_evaluations":old_evals,"checkpoint_reused":resumed},
        "exact_result":result.to_dict(),
        "proof":{"apedp_signed_unitary":proof,"incumbent_apedp":baseproof,"incumbent":incumbent.to_dict(),"sources":ids,
                 "baseline_routes":baseline_rows,"new_routes":rows,"binding":binding}}
