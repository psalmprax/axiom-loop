"""Fresh actual 10M offset replay of checkpointed candidates against R1 oracle.

R1/R2 native fixture generation must have been run as documented. We never
write into the frozen fixture. All candidates come from the exact program output.
"""
from pathlib import Path
import argparse, json, struct, os, subprocess, tempfile
from tile_program import digest
ROOT=Path(__file__).resolve().parents[2]

def run(program,fixture,rounds,out):
    p=Path(program)
    d=json.loads(p.read_text())
    if d["layout"]["qubits"] not in (100_000,10_000_000):raise ValueError("supported native study widths")
    tags=("primary","heldout")
    refs={tag:json.loads((fixture/"output"/(tag+"-v3-receipt.json")).read_text()) for tag in tags}
    templates={t["source_sha256"]:t for t in d["templates"]}
    temp=tempfile.TemporaryDirectory()
    try:
        w=Path(temp.name)
        for tag in tags:
            ref=refs[tag]
            src=fixture/"output"/(tag+"-v3-optimized.json.gz")
            import gzip
            with gzip.open(src,"rt") as f:orig=json.load(f)
            h=digest(orig)
            if ref["v3_sha256"]!=h:raise ValueError("frozen receipt mismatch")
            t=templates.get(h)
            if t is None:
                # Single-template 100K can use the untouched heldout as an unused arm.
                best=orig
            else:
                best=json.loads((p.parent/(t["best_sha256"]+".json")).read_text())
                if digest(best)!=t["best_sha256"] or best["qubits"]!=100000 or best["measure"]!=orig["measure"]:raise ValueError("candidate identity mismatch")
            target=w/("native-"+tag);target.mkdir()
            for f in ("source.bin","strong.bin","v2.bin","oracle.bin"):
                (target/f).symlink_to((fixture/("native-"+tag)/f).resolve())
            with (target/"v3.bin").open("wb") as fd:
                fd.write(struct.pack("<II",100000,len(best["gates"])))
                buf=bytearray()
                for g in best["gates"]:
                    if g[0]=="CX":buf.extend(struct.pack("<IIII",0,*g[1:],0))
                    elif g[0]=="CCX":buf.extend(struct.pack("<IIII",1,*g[1:]))
                    else:raise ValueError("native arithmetic supports CX/CCX only")
                fd.write(buf)
        binary=w/"stream_replay"
        subprocess.run(["g++","-O3","-std=c++17",str(fixture/"stream_replay.cpp"),"-o",str(binary)],check=True)
        mode="mixed" if d["layout"]["qubits"]==10_000_000 else "primary"
        if mode=="mixed" and d["layout"]["pattern"]!=[digest(json.loads(gzip.open(fixture/"output"/(t+"-v3-optimized.json.gz"),"rt").read())) for t in tags]:raise ValueError("native mixed study pattern mismatch")
        if mode=="primary" and d["layout"]["pattern"]!=[refs["primary"]["v3_sha256"]]:raise ValueError("native primary study pattern mismatch")
        result=json.loads(subprocess.check_output([str(binary),str(w),mode,str(rounds),str(d["layout"]["qubits"]//100_000)],text=True))
        assert result["qubits"]==d["layout"]["qubits"] and result["arms"][-1]["gates"]==d["metrics"]["after"]["gates"] and result["arms"][-1]["CCX"]==d["metrics"]["after"]["toffoli_like"]
        result["checkpoint_program_sha256"]=d["program_sha256"];result["candidate_hashes"]=[t["best_sha256"] for t in d["templates"]];result["native_candidate_arm"]="v3 label in inherited replay code denotes current checkpointed candidate"
        Path(out).write_text(json.dumps(result,indent=2));return result
    finally:temp.cleanup()
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("program",type=Path);p.add_argument("--fixture",type=Path,default=ROOT/"qos-r2/compiler");p.add_argument("--rounds",type=int,default=2);p.add_argument("--out",type=Path,required=True);a=p.parse_args();print(json.dumps(run(a.program,a.fixture,a.rounds,a.out),indent=2))
