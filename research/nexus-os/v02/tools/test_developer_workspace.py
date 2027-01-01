"""Fresh phase-sensitive host developer integration, actual no_std compiler/core.
Run against repository after applying additive workspace patch. Stdlib+NumPy."""
from dataclasses import replace
from fractions import Fraction as F
import hashlib, importlib.util, json, math, random, struct, subprocess, sys
from pathlib import Path
import numpy as np


def main(repo,module,compiler,sparse,receipt):
    sys.path.insert(0,str(repo.resolve()))
    # Standalone patch validation can point at the additive module without
    # editing the parent checkout; after apply use the repository file.
    from axiom_loop.nexusq.language import Program, CompileError, ARITY
    spec=importlib.util.spec_from_file_location("axiom_loop.nexusq.developer_workspace",module)
    m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    w=m.NativeWorkspace(compiler,sparse)
    examples={
        "bell":(2,(("H",0),("CX",0,1))),
        "ghz":(3,(("H",0),("CX",0,1),("CX",0,2))),
        "interference":(1,(("H",0),("T",0),("H",0))),
        "grover_two_wire":(2,(("H",0),("H",1),("CZ",0,1),("H",0),("H",1),("X",0),("X",1),("CZ",0,1),("X",0),("X",1),("H",0),("H",1))),
        "reversible_carry":(3,(("X",0),("X",1),("CCX",0,1,2))),
        "phase_kickback":(3,(("H",0),("H",1),("X",2),("H",2),("CCX",0,1,2),("H",0),("H",1))),
        "all_phase_families":(4,(("X",0),("Y",1),("H",2),("S",2),("SDG",2),("T",2),("TDG",2),("CCZ",0,1,2),("SWAP",2,3))),
        "wide_sparse":(64,(("H",63),("T",63),("H",63),("CX",63,0),("CCZ",0,1,63))),
    }
    # Independent NumPy explicit dense matrix code for small programs. Use
    # numeric tolerance only for this cross-check; exact Qsqrt2i proof separate.
    sm={"H":np.array([[1,1],[1,-1]])/np.sqrt(2),
        "X":np.array([[0,1],[1,0]]),"Y":np.array([[0,-1j],[1j,0]]),
        "Z":np.diag([1,-1]),"S":np.diag([1,1j]),"SDG":np.diag([1,-1j]),
        "T":np.diag([1,np.exp(1j*np.pi/4)]),"TDG":np.diag([1,np.exp(-1j*np.pi/4)])}
    def local(op):
        if op in sm:return sm[op]
        d=1<<ARITY[op];U=np.zeros((d,d),complex)
        for i in range(d):
            j=i;phase=1
            if op=="CX" and i&1:j=i^2
            elif op=="CZ" and i==3:phase=-1
            elif op=="SWAP":j=((i&1)<<1)|((i&2)>>1)
            elif op=="CCX" and i&3==3:j=i^4
            elif op=="CCZ" and i==7:phase=-1
            U[j,i]=phase
        return U
    def dense(p):
        wires=sorted({q for _,*qs in p.gates for q in qs})
        if len(wires)>4:raise ValueError("oracle cap")
        pos={q:i for i,q in enumerate(wires)}
        dim=1<<len(wires);U=np.eye(dim,dtype=complex)
        for op,*qs in p.gates:
            bits=[1<<pos[q] for q in qs];A=local(op);E=np.zeros((dim,dim),complex)
            for i in range(dim):
                l=sum(bool(i&b)<<j for j,b in enumerate(bits));base=i&~sum(bits)
                for j,v in enumerate(A[:,l]):
                    E[base|sum(b for k,b in enumerate(bits) if j>>k&1),i]=v
            U=E@U
        return wires,U
    cases=[];checked_cols=0;worst=0.;native_probs=0;trace_steps=0
    rng=random.Random(1371370)
    for i in range(48):
        n=rng.randint(1,4)
        g=[]
        for _ in range(rng.randint(4,14)):
            op=rng.choice([x for x in ARITY if ARITY[x]<=n])
            g.append((op,*rng.sample(range(n),ARITY[op])))
        examples[f"fresh_{i}"]=(n,tuple(g))
    for name,(n,g) in examples.items():
        p=Program(name,n,g);src=m.render_nq(p)
        raw=w.compile(src);assert raw.program==p
        optimized=w.compile(src,optimize=True)
        rt=w.roundtrip(src)
        imported=m.strict_import_qasm(rt["qasm"],name=name)
        wires,U=dense(p);wi,V=dense(imported)
        assert wires==wi
        e=float(np.max(np.abs(U-V)));worst=max(worst,e);assert e<1e-12
        checked_cols+=len(U)
        x=w.run(p)
        exact={sum((j>>i&1)<<q for i,q in enumerate(wires)):abs(v)**2 for j,v in enumerate(U[:,0])}
        produced={label:(a+b*math.sqrt(2))/2**x.exponent for label,a,b in x.outcomes}
        for label in set(exact)|set(produced):
            e=abs(exact.get(label,0.)-produced.get(label,0.));worst=max(worst,e);assert e<1e-12
            native_probs+=1
        if name in ("bell","interference","all_phase_families","wide_sparse"):
            tr=w.trace(raw);assert tr["complete"] and len(tr["steps"])==len(g)+1
            trace_steps+=len(tr["steps"])
            for i,t in enumerate(tr["steps"]):
                pr=Program(name,n,g[:i]);pw,PU=dense(pr)
                oracle={sum((j>>k&1)<<q for k,q in enumerate(pw)):abs(v)**2 for j,v in enumerate(PU[:,0])}
                actual={l:(a+b*math.sqrt(2))/2**t["exponent"] for l,a,b in t["outcomes"]}
                assert all(abs(oracle.get(l,0)-actual.get(l,0))<1e-12 for l in set(oracle)|set(actual))
        cases.append({"name":name,"width":n,"gates":len(g),"optimized_gates":len(optimized.program.gates),"outcomes":x.outcomes,"exp":x.exponent,"roundtrip":rt["equivalence"]})
    def refused(fn):
        try:fn()
        except (m.NativeRefusal,CompileError):return True
        raise AssertionError("invalid input accepted")
    q='OPENQASM 3.0;include "stdgates.inc";qubit[2] q;bit[2] c;'
    negatives={
      "mid_measure":lambda:m.strict_import_qasm(q+"c=measure q;h q[0];c=measure q;"),
      "reset":lambda:m.strict_import_qasm(q+"reset q[0];c=measure q;"),
      "parameter":lambda:m.strict_import_qasm(q+"rx(0.1) q[0];c=measure q;"),
      "untrusted_include":lambda:m.strict_import_qasm(q.replace("stdgates.inc","evil.inc")+"c=measure q;"),
      "classical_control":lambda:m.strict_import_qasm(q+"if(c){x q[0];};c=measure q;"),
      "reserved_name":lambda:m.strict_import_qasm(q.replace("q;","measure;")+"c=measure measure;"),
      "aliased_wires":lambda:m.strict_import_qasm(q+"cx q[1],q[1];c=measure q;"),
      "partial_measure":lambda:m.strict_import_qasm(q+"c[0]=measure q[0];"),
      "extra_statement":lambda:m.strict_import_qasm(q+"c=measure q; x q[0];"),
      "out_of_range":lambda:m.strict_import_qasm(q+"h q[2]; c=measure q;"),
      "non_ascii":lambda:w.compile("quantum fn β(){}"),
      "native_source_limit":lambda:w.compile(" "*4097),
      "bad_nq":lambda:w.compile("quantum fn z()->bits[1]{q=qubits[1]();X(q[1]);return measure(q);}"),
      "native_support_cap":lambda:w.run(Program("wide",6,tuple(("H",i) for i in range(6)))),
      "native_exp_cap":lambda:w.run(Program("exp",1,(("T",0),)*21)),
      "stream_export":lambda:w.roundtrip(m.render_nq(Program("stream",2,(("H",0),),10))),
      "phase_loss":lambda:m.exact_equivalence(Program("x",1,(("X",0),("Z",0),("X",0))),Program("y",1,(("Z",0),))),
      "phase_flip_same_probability":lambda:m.exact_equivalence(Program("x",1,(("H",0),)),Program("y",1,(("H",0),("Z",0)))),
    }
    assert all(refused(fn) for fn in negatives.values())
    support=w.compile(m.render_nq(Program("trace_cap",6,tuple(("H",i) for i in range(6)))))
    tr=w.trace(support);assert not tr["complete"] and tr["first_refused_prefix"]==6 and len(tr["steps"])==6
    # Validate direct sparse-driver ABI guard separately (malformed wire/padding).
    bad=struct.pack("<II4B",2,1,9,0,0,0)+bytes(63*4)
    assert subprocess.run([str(sparse.resolve())],input=bad,capture_output=True).returncode!=0
    result={"scope":"host native no_std compiler and sparse core; exact full operator QASM equivalence; no QPU/guest CPython",
       "source_sha256":hashlib.sha256(module.read_bytes()).hexdigest(),"backend_identity":w.identity,
       "examples_and_fresh_holdouts":len(cases),"phase_sensitive_columns_numeric_crosscheck":checked_cols,
       "native_probability_entries":native_probs,"actual_prefix_steps":trace_steps,
       "max_numpy_oracle_error":worst,"negative_controls_refused":list(negatives),
       "first_unsupported_prefix":tr["first_refused_prefix"],"direct_abi_invalid_rejected":True,"cases":cases}
    receipt.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="cases"},indent=2))

if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
