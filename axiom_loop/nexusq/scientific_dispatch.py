"""Fail-closed scientific host router for the bounded NEXUS-QOS tool suite.

The fixed registry is not an executable plugin system. Exact companion/source
pins and locally built native artifact digests are integrity checks in a trusted
local environment, not malicious-host attestation. Backend-specific cost models
are incomparable across domains; a verified retention/abstention is not an improvement.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import os
from contextlib import contextmanager
from .language import canonical

ROOT=Path(__file__).resolve().parents[2]
PKG=Path(__file__).resolve().parent/"scientific"
V02=ROOT/"research/nexus-os/v02"
REQUEST="nexus.scientific.operation.v1"
RESULT="nexus.scientific.result.v1"
MANIFEST="nexus.scientific.native-build.v1"
MAX_JSON=8_000_000
ADAPTERS={
 "simulation.structured_terminal":("structured","3933c5fcc0b93040555da45941dc8c80d53fbc08675fd7583bf4de346f491940"),
 "gtc.matrix_exact":("tensor_backend","0874dfd7f8c6834a500954833ad146b19d062338359fdb47825d8e86e450dc8d"),
 "gtc.scientific_inference":("tensor_backend","0874dfd7f8c6834a500954833ad146b19d062338359fdb47825d8e86e450dc8d"),
 "discovery.implicit_polynomial":("discovery.app","cc2796c9a532a5dc51d09dfee9849f6a113ddd1add351a6eb84b701c33f27dd5"),
 "qec.exact_span_map":("qec_backend","ba55df6153563d4f89814006c1b1007ea6ace3b80039acbac650f9e1df71ab03"),
 "quantum.compiler.optimize":("compiler_backend","673aca45dce79307bfd424187af7874455c583b6b2b101acbdebed5868c6311c"),
 "optimization.shortest_paths":("optimization_backend","c089a725a674daa0034ff954597e5bacfed88c8e14eda5acc572f735920744ed"),
}
RECURSIVE="recursive.improvement"
FLEET_SHA="2079f17b463fc19b951273f453cf69c487e318ca9a27efff216c62e0d8d8547a"
NATIVE_OPS={"gtc.matrix_exact","gtc.scientific_inference","qec.exact_span_map","quantum.compiler.optimize"}
NATIVE_SOURCES={
 "research/nexus-os/v02/rust/geometry.rs":"c42dbd8bf4520daf366fd5e6c6ad1f26b18f02a026062ecc6f5af9aa807d4439",
 "research/nexus-os/v02/rust/geometry_harness.rs":"31a5360f98d046b870782a369dbe174cd77addea9ff580093bccceeec8ffe55d",
 "research/nexus-os/v02/rust/qec.rs":"63d5b6b809d62e187cbb37180affd67e8d672bc97235c2d0e07c05262a2fe979",
 "research/nexus-os/v02/rust/qec_compact.rs":"ff39354aa249f16828d63c8d96574a37ee9b16f7e6904c0281df3a1cd8300b58",
 "research/nexus-os/v02/rust/compiler.rs":"e0e17cb0430021a04bd2fed852fcc9ac40a5f9bff019987e3f3c2699679bd94e",
 "research/nexus-os/v02/rust/discover.rs":"48e2a1d8655389f5643390af6dc38bf6291c314068bc951c760023a62d687995",
 "research/nexus-os/v02/rust/discover_harness.rs":"e1bfc0b3a8613763c217b3108c79b408b2260f91f5cb16d97be6cf94ca61f923",
 "research/nexus-os/v02/tools/scientific_geo_driver.cpp":"11c83a11b8ca376eb89627b6b872e97de145e1849592ebb8805e135ae3882072",
 "research/geo-integrated-refeed/matrix.hpp":"103552574b706041a65ae4d351140bd07444511283d5f7ddc6a619f0c1ced361",
}
ARTIFACTS={"libgeometry.so","libqec.so","libqec-compact.so","libnexus_discover.so","geo-driver"}
COMPILER_PINS={
 "axiom_gtc.r40_phase_compiler":("35648177ffb38c3be4214e40ffac79d6a7a99c7b6490fe149ba0e6f51053c898","48bdba63f2eef0767a376922ddfc889f42065448"),
 "axiom_gtc.continuous_heisenberg":("c0d9bf1cc01cfda9be1f1beb328c4c3ce49f82a8f958cc7d71168c2c3afefb2f","48bdba63f2eef0767a376922ddfc889f42065448"),
 "apedp_dyn.omega_qdc_unitary":("82b2a85eac32dd858b8bcd99c61cdc9cbaf7cb35ebf47f8d45b2479e9d8a4fb4","592f0d201cd85c4242fdec9afab0e28d6fcc46de"),
 "apedp_dyn.omega_qdc_certificate":("341db6ae188d508b7842f27fe4b13005c4fdf254158b964cfc11716d1e44e83f","592f0d201cd85c4242fdec9afab0e28d6fcc46de"),
}

class Refusal(ValueError): pass

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(data):return hashlib.sha256(canonical(data)).hexdigest()
def descriptor(operation,params):return {"schema":REQUEST,"operation":operation,"input_sha256":digest(params),"params":params}

def _pairs(items):
    out={}
    for key,value in items:
        if key in out:raise Refusal("duplicate JSON key")
        out[key]=value
    return out

def read_json(path,cap=MAX_JSON):
    path=Path(path)
    if path.is_symlink():raise Refusal("symlink input refused")
    with path.open("rb") as f:data=f.read(cap+1)
    if len(data)>cap:raise Refusal("JSON byte bound")
    try:return json.loads(data,object_pairs_hook=_pairs,parse_float=lambda _:(_ for _ in ()).throw(Refusal("exact request requires integer or rational string")),parse_constant=lambda _:(_ for _ in ()).throw(Refusal("nonfinite JSON")))
    except RecursionError as exc:raise Refusal("JSON nesting bound") from exc

def atomic_json(path,data):
    path=Path(path)
    if path.is_symlink():raise Refusal("symlink output refused")
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".nexus-science-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(canonical(data)+b"\n");f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
        dfd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(dfd)
        finally:os.close(dfd)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def validate(request):
    if type(request) is not dict or set(request)!={"schema","operation","input_sha256","params"} or request["schema"]!=REQUEST or type(request["operation"]) is not str or request["operation"] not in ADAPTERS.keys()|{RECURSIVE} or type(request["params"]) is not dict or type(request["input_sha256"]) is not str or request["input_sha256"]!=digest(request["params"]):raise Refusal("operation/schema/input identity refused")
    return request["operation"],request["params"]

def _source_files():
    for path,expected in NATIVE_SOURCES.items():
        if sha(ROOT/path)!=expected:raise Refusal(f"native source pin changed: {path}")
    return dict(NATIVE_SOURCES)

def _artifact_manifest(directory):
    if directory is None:raise Refusal("native build required: nexusq scientific --build-native DIR")
    root=Path(directory).resolve();m=read_json(root/"manifest.json",100_000)
    if type(m) is not dict or set(m)!={"schema","sources","artifacts","rustc_version","cxx_version"} or m["schema"]!=MANIFEST or type(m["sources"]) is not dict or m["sources"]!=_source_files() or type(m["artifacts"]) is not dict or set(m["artifacts"])!=ARTIFACTS or any(type(v) is not str or len(v)!=64 or any(c not in "0123456789abcdef" for c in v) for v in m["artifacts"].values()) or any(type(m[k]) is not str or len(m[k])>512 for k in ("rustc_version","cxx_version")):raise Refusal("native build manifest mismatch")
    for name,expected in m["artifacts"].items():
        p=root/name
        if p.is_symlink() or not p.is_file() or sha(p)!=expected:raise Refusal("native artifact integrity mismatch")
    return root,m

def build_native(directory,rustc=None,cxx=None):
    """Build only fixed audited source files; exact existing directory reused."""
    sources=_source_files();out=Path(directory).resolve()
    if (out/"manifest.json").exists():
        _,m=_artifact_manifest(out);return {**m,"reused_build":True}
    if out.exists() and any(out.iterdir()):raise Refusal("native build directory is not empty and has no valid manifest")
    out.mkdir(parents=True,exist_ok=True)
    r=os.path.abspath(rustc or shutil.which("rustc") or "rustc");c=os.path.abspath(cxx or shutil.which("g++") or "g++")
    if not Path(r).is_file() or not Path(c).is_file():raise Refusal("trusted local Rust and C++ compilers required")
    def run(args):
        try:return subprocess.run(args,cwd=ROOT,check=True,capture_output=True,text=True,timeout=120)
        except subprocess.CalledProcessError as e:raise Refusal("native source build failed: "+(e.stderr or "")[-500:]) from e
    with tempfile.TemporaryDirectory(prefix="nexus-native-",dir=out) as td:
        d=Path(td)
        for name,src in (("libgeometry.so","geometry_harness.rs"),("libqec.so","qec.rs"),("libqec-compact.so","qec_compact.rs"),("libnexus_discover.so","discover_harness.rs")):
            run([r,"--edition=2021","--crate-type","cdylib","-C","opt-level=3","-C","overflow-checks=yes",str(V02/"rust"/src),"-o",str(d/name)])
        run([c,"-std=c++17","-O3","-Wall","-Wextra","-Werror","-I",str(ROOT/"research/geo-integrated-refeed"),str(V02/"tools/scientific_geo_driver.cpp"),"-o",str(d/"geo-driver")])
        m={"schema":MANIFEST,"sources":sources,"artifacts":{n:sha(d/n) for n in sorted(ARTIFACTS)},"rustc_version":run([r,"--version"]).stdout.strip(),"cxx_version":run([c,"--version"]).stdout.splitlines()[0]}
        for n in ARTIFACTS:os.replace(d/n,out/n)
        atomic_json(out/"manifest.json",m)
    _artifact_manifest(out);return {**m,"reused_build":False}

def _check_external_pins(pins):
    checked={}
    for name,(expected,commit) in pins.items():
        spec=importlib.util.find_spec(name)
        if spec is None or spec.origin is None or sha(spec.origin)!=expected:raise Refusal(f"required pinned companion not available: {name}")
        checked[name]={"source_sha256":expected,"source_commit":commit}
    return checked

def _adapter(operation):
    name,expected=ADAPTERS[operation];path=PKG/(name.replace(".","/")+".py")
    if sha(path)!=expected:raise Refusal("adapter source pin changed")
    m=importlib.import_module(f"axiom_loop.nexusq.scientific.{name}")
    if Path(m.__file__).resolve()!=path.resolve() or sha(m.__file__)!=expected:raise Refusal("adapter module origin changed")
    return m,expected

def capabilities(native_dir=None):
    try:_artifact_manifest(native_dir);ready=True;reason=None
    except (ValueError,OSError) as exc:ready=False;reason=str(exc)
    ops={}
    for op in sorted(ADAPTERS.keys()|{RECURSIVE}):
        available=op not in NATIVE_OPS or ready;why=None if available else reason
        if op==RECURSIVE:available=False;why="requires explicit trusted workdir and exact GTC checkout"
        if available and op=="simulation.structured_terminal":
            try:
                _check_external_pins({"axiom_gtc.exact_frame_simulator":("601ca605bd3e220adea196eb5864751a9ddfd06a3251f747b0981784c337cb6a","48bdba63f2eef0767a376922ddfc889f42065448"),"apedp_dyn.nexus_qwp_r14":("c757d4db2963b5e5a75ba5609b4f4b9482765060a064e4f4430861dcebf57bef","592f0d201cd85c4242fdec9afab0e28d6fcc46de")})
            except (ValueError,ImportError,OSError) as exc:available=False;why=str(exc)
        if available and op=="quantum.compiler.optimize":
            try:_check_external_pins(COMPILER_PINS)
            except (ValueError,ImportError,OSError) as exc:available=False;why=str(exc)
        if available and op in ("simulation.structured_terminal","discovery.implicit_polynomial") and importlib.util.find_spec("numpy") is None:available=False;why="NumPy host dependency unavailable"
        if available and op in ADAPTERS:
            name,expected=ADAPTERS[op]
            if sha(PKG/(name.replace(".","/")+".py"))!=expected:available=False;why="adapter source changed"
        ops[op]={"available_with_current_host_config":available,"reason":why,"native_build_required":op in NATIVE_OPS,"native_artifacts_verified":ready if op in NATIVE_OPS else None,"execution_needs_exact_companion_pins":op in ("simulation.structured_terminal","quantum.compiler.optimize",RECURSIVE)}
    return {"schema":"nexus.scientific.capabilities.v1","native_guest":{"structured_terminal":"actual bounded dense <=5-wire factor, symbolic independent repeats","classical":"bounded exact typed kernel evaluator","quantum":"bounded isolated dense/sparse user executor","objective_plans":"native typed planning only; external verification required","host_router_in_guest":False},"host_operations":ops,"native_build_status":"verified" if ready else "unavailable","native_build_reason":reason,"physical_qpu":False,"gpu":False,"native_cpython_guest":False,"general_hardware_quantum_advantage":False}

@contextmanager
def _checkpoint_lock(path):
    if path is None:yield;return
    import fcntl
    p=Path(path)
    if p.is_symlink():raise Refusal("symlink checkpoint refused")
    p.parent.mkdir(parents=True,exist_ok=True);lock=p.with_name(p.name+".lock")
    fd=os.open(lock,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);yield
    finally:os.close(fd)


def _fleet(params,workdir,gtc_root,rustc):
    if set(params)-{"max_jobs","anchor"} or "max_jobs" not in params or type(params["max_jobs"]) is not int or not 0<=params["max_jobs"]<=6 or ("anchor" in params and (type(params["anchor"]) is not str or len(params["anchor"])!=64)):raise Refusal("recursive fleet parameter domain")
    if workdir is None or gtc_root is None:raise Refusal("recursive fleet requires trusted workdir and exact GTC checkout")
    if (Path(workdir)/"checkpoint.sqlite").exists() and "anchor" not in params:raise Refusal("resume requires previous exact checkpoint anchor")
    gtc=Path(gtc_root).resolve()
    p=subprocess.run(["git","-C",str(gtc),"rev-parse","HEAD"],capture_output=True,text=True,timeout=10)
    if p.returncode or p.stdout.strip()!="48bdba63f2eef0767a376922ddfc889f42065448" or subprocess.run(["git","-C",str(gtc),"diff","--quiet","HEAD","--","src/axiom_gtc"],capture_output=True,timeout=10).returncode:raise Refusal("recursive fleet requires clean exact GTC stage source commit")
    script=V02/"tools/optimizer_fleet.py"
    if sha(script)!=FLEET_SHA:raise Refusal("fleet source pin changed")
    args=[sys.executable,str(script),"--work",str(Path(workdir).resolve()),"--v02",str(V02),"--loop",str(ROOT),"--gtc",str(Path(gtc_root).resolve()),"--rustc",os.path.abspath(rustc or shutil.which("rustc") or "rustc"),"--max-jobs",str(params["max_jobs"])]
    if "anchor" in params:args.extend(["--anchor",params["anchor"]])
    completed=subprocess.run(args,cwd=ROOT,capture_output=True,text=True,timeout=240)
    if completed.returncode:raise Refusal("bounded fleet refused input/anchor or failed verification: "+completed.stderr[-500:])
    report=json.loads(completed.stdout,object_pairs_hook=_pairs)
    if type(report.get("fresh_jobs")) is not int or type(report.get("reused_jobs")) is not int or report["fresh_jobs"]>params["max_jobs"] or report["fresh_jobs"]+report["reused_jobs"]!=report["completed"] or not 0<=report["completed"]<=6 or type(report.get("anchor")) is not str:raise Refusal("fleet result accounting")
    return {"schema":RESULT,"operation":RECURSIVE,"source_sha256":FLEET_SHA,"backend":"existing bounded independently verified optimization fleet","scope":"host incremental finite portfolio; all selections local to matched panels, no production default change","verified":True,"status":"checkpoint_reused" if not report["fresh_jobs"] else "campaign_completed","metrics":{k:report[k] for k in ("fresh_jobs","reused_jobs","completed","total")},"exact_result":{"anchor":report["anchor"],"records":report["records"]},"proof":{"fleet_report":report,"checkpoint_integrity":"fleet independently replays saved identities and proof receipts; source changes refused","source_commit":"48bdba63f2eef0767a376922ddfc889f42065448","general_recursive_improvement":False}}

def _normal(request,out,adapter_sha,extra_proof):
    op=request["operation"]
    mandatory={"schema","operation","source_sha256","backend","scope","verified","status","metrics","exact_result","proof"}
    if type(out) is not dict or not mandatory<=out.keys() or (out["operation"]!=("implicit_polynomial" if op=="discovery.implicit_polynomial" else op)) or out["schema"]!=("nexus.scientific.discovery.v1" if op=="discovery.implicit_polynomial" else RESULT) or type(out["verified"]) is not bool or type(out["metrics"]) is not dict or type(out["proof"]) is not dict or type(out["status"]) is not str or type(out["source_sha256"]) is not str or len(out["source_sha256"])!=64 or any(type(out[k]) is not str for k in ("backend","scope")) or ("input_sha256" in out and out["input_sha256"]!=request["input_sha256"]):raise Refusal("backend result contract")
    if not out["verified"] and out["exact_result"] is not None:raise Refusal("unverified backend result carried data")
    receipt={k:out[k] for k in mandatory};receipt.update(schema=RESULT,operation=op,input_sha256=request["input_sha256"])
    receipt["proof"]={**receipt["proof"],"router_adapter_sha256":adapter_sha,**extra_proof,"admission_policy":"exact independent verification required; backend-specific matched cost only; no cross-domain speed ranking","exact_result_sha256":digest(receipt["exact_result"]) if receipt["verified"] else None}
    receipt["result_sha256"]=digest(receipt)
    return receipt

def dispatch(request,*,native_dir=None,checkpoint=None,workdir=None,gtc_root=None,rustc=None):
    op,params=validate(request);extra={};source=None
    try:
        if checkpoint is not None:
            for d in (native_dir,workdir):
                if d is not None and Path(checkpoint).resolve().is_relative_to(Path(d).resolve()):raise Refusal("checkpoint cannot overwrite native build or fleet files")
        if checkpoint is not None and op not in ("discovery.implicit_polynomial","quantum.compiler.optimize"):raise Refusal("checkpoint option unsupported for this route; use bounded route-specific lineage")
        if op==RECURSIVE:
            source=FLEET_SHA;out=_fleet(params,workdir,gtc_root,rustc)
        else:
            if op=="quantum.compiler.optimize":extra["companion_pins"]=_check_external_pins(COMPILER_PINS)
            if op in NATIVE_OPS:
                root,m=_artifact_manifest(native_dir);extra["native_build_manifest_sha256"]=digest(m)
            mod,source=_adapter(op)
            if op=="simulation.structured_terminal":out=mod.run(params)
            elif op in ("gtc.matrix_exact","gtc.scientific_inference"):
                out=mod.dispatch(op,params,library=root/"libgeometry.so",source=V02/"rust/geometry.rs",input_sha256=request["input_sha256"])
            elif op=="qec.exact_span_map":
                ref=V02/"tools/qec_reference.py"
                if sha(ref)!="43bccc3eb73c5a4d73a176ab0f1dc4af6f78228725a5a221ede740c5da885939":raise Refusal("QEC oracle source pin changed")
                out=mod.execute(request,library_path=root/"libqec.so",reference_path=ref,compact_library_path=root/"libqec-compact.so")
            elif op=="quantum.compiler.optimize":
                with _checkpoint_lock(checkpoint):out=mod.run_operation(request,library=root/"libnexus_discover.so",geo_driver=root/"geo-driver",checkpoint=checkpoint)
            elif op=="discovery.implicit_polynomial":
                if set(params)&{"schema","operation"}:raise Refusal("discovery cannot override route contract")
                q={"schema":mod.SCHEMA,"operation":mod.OPERATION,**params}
                with _checkpoint_lock(checkpoint):
                    old=read_json(checkpoint) if checkpoint is not None and Path(checkpoint).exists() else None
                    out=mod.run(q,checkpoint=old)
                    if checkpoint is not None and out["verified"] and old is None:atomic_json(checkpoint,mod.checkpoint_for(out))
                extra["companion_sources"]={"SCIENTIA-X":{"source_commit":"22c78833616574d350e3bed8a3dfd945a75c5146","vendored_exact_source_pins":mod.PINS}}
            elif op=="optimization.shortest_paths":
                if set(params)-{"vertex_count","source","edges","checkpoint"} or not {"vertex_count","source","edges"}<=params.keys():raise Refusal("optimization parameter schema")
                inner=mod.descriptor({k:params[k] for k in ("vertex_count","source","edges")},params.get("checkpoint"))
                out=mod.run_operation(inner);extra["normalized_backend_graph_sha256"]=inner["input_sha256"]
                if out["verified"] and out["exact_result"]["input_sha256"]!=inner["input_sha256"]:raise Refusal("normalized graph result identity mismatch")
                if out["verified"]:out["exact_result"]["checkpoint"]=mod.make_checkpoint({k:inner["params"][k] for k in ("vertex_count","source","edges")},out["proof"])
            else:raise Refusal("unavailable route")
        return _normal(request,out,source,extra)
    except (ValueError,TypeError,ArithmeticError,ImportError,OSError,RuntimeError,AssertionError,KeyError,subprocess.SubprocessError) as exc:
        result={"schema":RESULT,"operation":op,"input_sha256":request["input_sha256"],"source_sha256":source or sha(__file__),"backend":"fail-closed scientific router","scope":"no result admitted","verified":False,"status":"refused","metrics":{},"exact_result":None,"proof":{"reason":str(exc)[:1000],"router_adapter_sha256":source}}
        result["result_sha256"]=digest(result);return result

def add_cli(sub):
    p=sub.add_parser("scientific",help="bounded verified scientific host router")
    p.add_argument("request",nargs="?",type=Path);p.add_argument("--output",type=Path)
    p.add_argument("--capabilities",action="store_true");p.add_argument("--build-native",type=Path);p.add_argument("--native-dir",type=Path);p.add_argument("--checkpoint",type=Path);p.add_argument("--workdir",type=Path);p.add_argument("--gtc-root",type=Path);p.add_argument("--rustc",type=Path);p.add_argument("--cxx",type=Path)
    return p

def cli(a):
    if sum((a.request is not None,a.capabilities,a.build_native is not None))!=1:raise Refusal("select exactly request, --capabilities, or --build-native")
    files=[Path(x) for x in (a.request,a.output,a.checkpoint) if x is not None]
    for i,x in enumerate(files):
        for y in files[:i]:
            if x.resolve()==y.resolve() or (x.exists() and y.exists() and os.path.samefile(x,y)):raise Refusal("request/output/checkpoint paths must be distinct")
    if a.checkpoint is not None:
        lock=Path(a.checkpoint).with_name(Path(a.checkpoint).name+".lock")
        if any(Path(x).resolve()==lock.resolve() or (Path(x).exists() and lock.exists() and os.path.samefile(x,lock)) for x in (a.request,a.output) if x is not None):raise Refusal("request/output cannot replace checkpoint lock")
    for p in (a.output,a.checkpoint):
        if p is not None:
            for d in (a.native_dir,a.build_native,a.workdir):
                if d is not None and Path(p).resolve().is_relative_to(Path(d).resolve()):raise Refusal("output/checkpoint cannot overwrite native build or fleet files")
    if a.build_native is not None:out=build_native(a.build_native,a.rustc,a.cxx)
    elif a.capabilities:out=capabilities(a.native_dir)
    else:out=dispatch(read_json(a.request),native_dir=a.native_dir,checkpoint=a.checkpoint,workdir=a.workdir,gtc_root=a.gtc_root,rustc=a.rustc)
    if a.output:atomic_json(a.output,out)
    else:print(json.dumps(out,indent=2,allow_nan=False))
    return 0 if out.get("verified",True) else 2
