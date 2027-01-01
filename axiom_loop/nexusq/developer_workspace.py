"""Host Python/CLI bindings to the actual no_std NEXUS compiler and sparse core.

No native guest CPython, remote hardware, or fallback simulation. QASM imports
are a strict finite gate subset with one register and complete terminal readout.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
from .language import Program, CompileError, ARITY, compile_source
from .qasm import export_qasm, import_qasm

OPS=("H","X","Y","Z","S","SDG","T","TDG","CX","CZ","SWAP","CCX","CCZ")
SOURCE_CAP=4096
GATE_CAP=64
TRACE_CAP=64
RESERVED_QASM=set("""OPENQASM include def defcal gate extern box let input output const mutable
qubit bit int uint float angle bool duration stretch complex array void measure reset barrier delay
if else end while for in switch case default break continue return ctrl negctrl inv pow gphase
durationof sizeof true false pi tau euler""".split()) | {x.lower() for x in ARITY} | {"id","p","rx","ry","rz","u","U","ch","cp","crx","cry","crz","cu","sxdg","sx"}
ZERO=(F(0),)*4
ONE=(F(1),F(0),F(0),F(0))
I=(F(0),F(0),F(1),F(0))
R=(F(0),F(1,2),F(0),F(0))

class NativeRefusal(ValueError):
    """Bounded compiler/executor refused; no substitute result."""

def digest(data:bytes)->str:
    return hashlib.sha256(data).hexdigest()

def neg(x):
    return tuple(-a for a in x)

def add(x,y):
    return tuple(a+b for a,b in zip(x,y))

def mul(x,y):
    # Q(sqrt(2), i) polynomial coefficients, independent of native Amp code.
    out=[F(0)]*4
    for j,a in enumerate(x):
        if not a:continue
        for k,b in enumerate(y):
            if not b:continue
            u=(j&1)+(k&1);v=(j>>1)+(k>>1)
            out[(u%2)+2*(v%2)]+=a*b*(2 if u==2 else 1)*(-1 if v==2 else 1)
    return tuple(out)

def gate_column(op,i):
    if op=="H":return ((0,R),(1,neg(R) if i else R))
    if op=="X":return ((1-i,ONE),)
    if op=="Y":return ((1-i,neg(I) if i else I),)
    if op in ("Z","S","SDG","T","TDG"):
        phase={"Z":neg(ONE),"S":I,"SDG":neg(I),"T":(F(0),F(1,2),F(0),F(1,2)),
               "TDG":(F(0),F(1,2),F(0),F(-1,2))}[op]
        return ((i,phase if i else ONE),)
    if op=="CX":return ((i^(2 if i&1 else 0),ONE),)
    if op=="CZ":return ((i,neg(ONE) if i==3 else ONE),)
    if op=="SWAP":return ((((i&1)<<1)|((i&2)>>1),ONE),)
    if op=="CCX":return ((i^(4 if i&3==3 else 0),ONE),)
    if op=="CCZ":return ((i,neg(ONE) if i==7 else ONE),)
    raise NativeRefusal("unknown exact gate")

def column(gates,wires,initial):
    idx={q:i for i,q in enumerate(wires)}
    state={initial:ONE}
    for op,*qs in gates:
        masks=[1<<idx[q] for q in qs]
        outside=~sum(masks);out={}
        for word,amp in state.items():
            local=sum(int(bool(word&m))<<i for i,m in enumerate(masks))
            for target,coefficient in gate_column(op,local):
                dst=(word&outside)|sum(m for i,m in enumerate(masks) if target>>i&1)
                out[dst]=add(out.get(dst,ZERO),mul(coefficient,amp))
        state={w:v for w,v in out.items() if v!=ZERO}
    return state

def expanded(gates):
    out=[]
    for op,*qs in gates:
        if op=="CCZ":out.extend([("H",qs[2]),("CCX",*qs),("H",qs[2])])
        else:out.append((op,*qs))
    return tuple(out)

def exact_equivalence(a:Program,b:Program)->dict:
    """Full-unitary equality including global phase, not only clean-state readout."""
    if a.width!=b.width or a.copies!=b.copies:
        raise NativeRefusal("different width/stream semantics")
    wires=sorted({q for p in (a,b) for _,*qs in p.gates for q in qs})
    if expanded(a.gates)==expanded(b.gates):
        # Prove precisely the only introduced local rewrite in stdgates.inc,
        # tensor extension preserves exact identity on untouched wires.
        for i in range(8):
            if column((("CCZ",0,1,2),),(0,1,2),i)!=column((("H",2),("CCX",0,1,2),("H",2)),(0,1,2),i):
                raise ArithmeticError("local CCZ certificate failed")
        result={"method":"ordered_gate_identity_and_exact_local_CCZ","local_columns":8,"full_operator_equal":True}
        if len(wires)<=4:
            for i in range(1<<len(wires)):
                if column(a.gates,wires,i)!=column(b.gates,wires,i):raise NativeRefusal("phase/operator mismatch")
            result["full_basis_columns"]=1<<len(wires)
        return result
    if len(wires)>4:
        raise NativeRefusal("full-unitary equivalence exceeds four active-wire audit cap")
    for i in range(1<<len(wires)):
        if column(a.gates,wires,i)!=column(b.gates,wires,i):
            raise NativeRefusal("phase/operator mismatch")
    return {"method":"exact_Qsqrt2i_full_basis_columns","full_basis_columns":1<<len(wires),"full_operator_equal":True}

def strict_import_qasm(text,name="qasm_import"):
    """Build on maintained parser, also reject reserved register identifiers."""
    p=import_qasm(text,name=name)
    statements=re.sub(r"//[^\n]*","",text).split(";")
    for stmt in statements[2:4]:
        match=re.fullmatch(r"\s*(qubit|bit)\s*\[\s*[0-9]{1,2}\s*\]\s+([A-Za-z_][A-Za-z_0-9]{0,63})\s*",stmt)
        if match is None or match[2] in RESERVED_QASM:
            raise CompileError("reserved/unsupported QASM register name")
    return p

def render_nq(program:Program)->str:
    if type(program) is not Program:raise CompileError("validated Program required")
    # Use a fixed NQ register name, independent of arbitrary source identifiers.
    out=[f"quantum fn {program.name}()"+(f"->bits[{program.width}]" if program.copies is None else "")+"{",
         f"q=qubits[{program.width}]();"]
    out.extend(op+"("+",".join(f"q[{i}]" for i in qs)+");" for op,*qs in program.gates)
    out.extend(["return measure(q);" if program.copies is None else f"ens=repeat_independent(q,copies={program.copies});execute_stream(ens);","}"])
    return "\n".join(out)+"\n"

@dataclass(frozen=True)
class NativeCompile:
    source_sha256:str
    program:Program
    original_gate_count:int
    rewrites:int
    equivalence:dict

@dataclass(frozen=True)
class NativeDistribution:
    exponent:int
    outcomes:tuple[tuple[int,int,int],...]
    program_sha256:str
    scope:str="native_freestanding_sparse_zero_state_terminal_Z"

def positive(a,b):
    if a>=0 and b>=0:return True
    if a<=0 and b<=0:return False
    return a*a>=2*b*b if a>=0 else 2*b*b>=a*a

class NativeWorkspace:
    """Two isolated executables, built from declared no_std native source."""
    def __init__(self,compiler:Path,sparse:Path):
        self.compiler=Path(compiler).resolve();self.sparse=Path(sparse).resolve()
        for p in (self.compiler,self.sparse):
            if not p.is_file():raise NativeRefusal("native executable unavailable")
        self.identity={"compiler_sha256":digest(self.compiler.read_bytes()),"sparse_sha256":digest(self.sparse.read_bytes())}

    def _invoke(self,exe,args,payload,expected_size):
        # Refuse accidental binary upgrades after establishing this workspace identity.
        expected=self.identity["compiler_sha256" if exe==self.compiler else "sparse_sha256"]
        if digest(exe.read_bytes())!=expected:raise NativeRefusal("native executable changed")
        try:r=subprocess.run([str(exe),*args],input=payload,capture_output=True,check=True,timeout=5)
        except (OSError,subprocess.SubprocessError) as exc:raise NativeRefusal("native child refused, failed or timed out") from exc
        if len(r.stdout)!=expected_size:raise NativeRefusal("native ABI response size")
        return r.stdout

    def _emit(self,source,opt):
        raw=source.encode("ascii")
        out=self._invoke(self.compiler,[str(int(opt))],raw,284)
        status,width,n,old,rewrites,copies=struct.unpack_from("<iIIIIQ",out)
        if status:
            if out[4:]!=bytes([0xa5])*280:raise ArithmeticError("compiler refusal changed descriptor")
            raise NativeRefusal("native compiler rejected bounded source")
        if not 0<=n<=old<=GATE_CAP or not 1<=width<=64:
            raise NativeRefusal("native compiler descriptor limits")
        gates=[]
        for i in range(GATE_CAP):
            opcode,*w=struct.unpack_from("4B",out,28+i*4)
            if i>=n:
                if opcode or any(w):raise NativeRefusal("native descriptor tail")
                continue
            if opcode<1 or opcode>len(OPS):raise NativeRefusal("native opcode")
            op=OPS[opcode-1]
            if any(w[ARITY[op]:]):raise NativeRefusal("native operand tail")
            gates.append((op,*w[:ARITY[op]]))
        return width,tuple(gates),copies or None,old,rewrites

    def compile(self,source:str,*,optimize:bool=False)->NativeCompile:
        if type(source) is not str or len(source)>SOURCE_CAP or not source.isascii() or type(optimize) is not bool:
            raise NativeRefusal("ASCII native source/option budget")
        try:
            expected=compile_source(source)
        except CompileError as exc:
            # Exercise actual native refusal; parser agreement is not assumed.
            try:self._emit(source,False)
            except NativeRefusal:raise NativeRefusal(f"NEXUS-Q diagnosis: {exc}") from exc
            raise ArithmeticError("native compiler accepted malformed host grammar") from exc
        width,gates,copies,old,rewrites=self._emit(source,optimize)
        p=Program(expected.name,width,gates,copies)
        if not optimize and (p!=expected or old!=len(gates) or rewrites):
            raise ArithmeticError("native unoptimized IR differs from host grammar")
        if old!=len(expected.gates):raise NativeRefusal("native original-gate count mismatch")
        if optimize and len(gates)>len(expected.gates):raise NativeRefusal("native optimization increased gate count")
        proof=exact_equivalence(expected,p)
        return NativeCompile(digest(source.encode("ascii")),p,old,rewrites,proof)

    def run(self,program:Program)->NativeDistribution:
        if type(program) is not Program or len(program.gates)>GATE_CAP:
            raise NativeRefusal("native gate budget")
        if program.copies is not None:
            raise NativeRefusal("distribution API is one clean preparation; use separate stream service")
        b=bytearray(struct.pack("<II",program.width,len(program.gates)))
        for op,*q in program.gates:b.extend(bytes([OPS.index(op)+1,*q,*([0]*(3-len(q)))]))
        b.extend(bytes((GATE_CAP-len(program.gates))*4))
        out=self._invoke(self.sparse,[],bytes(b),780)
        status,exp,n=struct.unpack_from("<iII",out)
        if status==0:
            if out[4:]!=bytes([0xa5])*776:raise ArithmeticError("sparse refusal changed output")
            raise NativeRefusal("native support/exponent/operand limit")
        if status!=1 or not 0<=exp<=20 or not 1<=n<=32:raise NativeRefusal("native distribution descriptor")
        rows=tuple((struct.unpack_from("<Q",out,524+i*8)[0],*struct.unpack_from("<qq",out,12+i*16)) for i in range(n))
        if out[12+n*16:524]!=bytes([0xa5])*((32-n)*16) or out[524+n*8:]!=bytes([0xa5])*((32-n)*8):
            raise NativeRefusal("native output tail")
        labels=[r[0] for r in rows]
        if labels!=sorted(set(labels)) or labels[-1]>=1<<program.width or any((a,b)==(0,0) or not positive(a,b) for _,a,b in rows):
            raise NativeRefusal("native probability label/positivity invariant")
        if sum(a for _,a,_ in rows)!=1<<exp or sum(b for _,_,b in rows)!=0:
            raise NativeRefusal("native probability normalization")
        return NativeDistribution(exp,rows,program.digest)

    def trace(self,compiled:NativeCompile)->dict:
        if type(compiled) is not NativeCompile or compiled.program.copies is not None:
            raise NativeRefusal("trace requires compiled single preparation")
        p=compiled.program;steps=[]
        if len(p.gates)>TRACE_CAP:raise NativeRefusal("trace gate budget")
        for i in range(len(p.gates)+1):
            prefix=Program(p.name,p.width,p.gates[:i])
            try:d=self.run(prefix)
            except NativeRefusal as exc:
                return {"complete":False,"first_refused_prefix":i,"gate":p.gates[i-1] if i else None,
                        "reason":str(exc),"steps":steps,"scope":"actual compiled native terminal-Z distributions; not non-destructive measurement or phase tomography"}
            steps.append({"index":i,"gate":None if i==0 else p.gates[i-1],"exponent":d.exponent,"outcomes":d.outcomes})
        return {"complete":True,"steps":steps,"scope":"actual compiled native terminal-Z distributions; not non-destructive measurement or phase tomography"}

    def roundtrip(self,source:str)->dict:
        native=self.compile(source)
        if native.program.copies is not None:raise NativeRefusal("QASM stream semantics unsupported")
        qasm=export_qasm(native.program);imported=strict_import_qasm(qasm,name=native.program.name)
        second=self.compile(render_nq(imported))
        proof=exact_equivalence(native.program,second.program)
        return {"qasm":qasm,"from_native":native.program.digest,"roundtrip_native":second.program.digest,
                "equivalence":proof,"backend_identity":dict(self.identity)}

def main():
    """Host command-line inspection; never invokes an unverified hardware route."""
    import argparse
    from dataclasses import asdict
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler",type=Path,required=True)
    parser.add_argument("--sparse",type=Path,required=True)
    parser.add_argument("source",type=Path)
    parser.add_argument("--format",choices=("nq","qasm"),default="nq")
    parser.add_argument("--trace",action="store_true")
    parser.add_argument("--optimize",action="store_true")
    args=parser.parse_args()
    try:
        # Fixed-size bounded read (not stat-then-unbounded allocation).
        with args.source.open("rb") as f:raw=f.read(SOURCE_CAP+1)
        if len(raw)>SOURCE_CAP:raise NativeRefusal("input exceeds native source budget")
        text=raw.decode("ascii")
        if args.format=="qasm":text=render_nq(strict_import_qasm(text))
        w=NativeWorkspace(args.compiler,args.sparse)
        c=w.compile(text,optimize=args.optimize)
        result={"native_compilation":asdict(c),"backend_identity":w.identity,
                "physical_qpu":False,"gpu":False,"native_guest_execution":False}
        try:result["native_distribution"]=asdict(w.run(c.program))
        except NativeRefusal as exc:result["native_distribution_refused"]=str(exc)
        if args.trace:result["trace"]=w.trace(c)
        if c.program.copies is None:
            result["qasm_roundtrip"]=w.roundtrip(text)
        print(json.dumps(result,indent=2))
    except (ValueError,OSError) as exc:parser.exit(2,f"refused: {exc}\n")

if __name__=="__main__":
    main()
