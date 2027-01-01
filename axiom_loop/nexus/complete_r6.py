"""Private R6 full 889Q literal commuting Clifford cancellation replay."""
from pathlib import Path
import contextlib,hashlib,json,shutil,subprocess,tempfile,sys,zipfile,gzip

HERE=Path(__file__).resolve().parent
PINS={
 "f1cost52.kmb":"2279b0f8f7162783ef23529f09a835bb1938127480e743aaea6164a151b36060",
 "components/AXIOM-R13-Cost58-Fourier-Arithmetic-Evidence.zip":"7f2b3dd3ce8003167c13af1d3d330ec64696827a86af7fcfe0ff3938b81b21ad",
 "narrow/narrow-delivery/peer/stream_depth_tag.cpp":"39e283410c59aaf034fd933d3ed57c3500cf3012921a61e9de130accfaab8dea",
 "contest/contest/kickmix/kickmix.so":"c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e",
 "contest/contest/verifiers/dqi/verify_submission_dqi.py":"f14274bc0943fb9769ddb01131be6063191a15009fe1caf1d4bdd9fd25194e65"}
EXPECTED={
 "cost52":{"source":"2279b0f8f7162783ef23529f09a835bb1938127480e743aaea6164a151b36060","candidate":"69125120a53eb04af8608ce6626d51e6113b1404700ccb1cded67519147945df","gzip":"c67fe70ef5575a82bec0b151f8f5a35a096efc52dc3595bcaec18e391e837a47","pairs":3085623,"old":55831241,"new":49659995,"T":334716,"depth":39539,"indices":"d2a56cdc29fd1d37ec0fceab6b8890aad0fe599b0b0cc961da6338cd2d1f0706"},
 "cost58":{"source":"90576c7f55b5f2a596c3e5ad83e3414489e1e62407e627195f29603d05c97cac","candidate":"66927a3a273f74a9ae43ee24be2f00cc3547c25e9c6b34644fe401d78c192f7b","gzip":"450b5433688ab6234ce3123e2f6de1a607519a8a93c67631a77c3df6bbc568bd","pairs":3085617,"old":55830995,"new":49659761,"T":334710,"depth":39595,"indices":"897cd21a07148532ea11d739e9d093a680db6c8e7017af222115763d9508daff"}}
FILES=("complete_r6.py","scan_clifford_cancel.cpp","verify_pairs_reverse.cpp","build_cancelled.py","native_paired.py","r6-complete-artifact-pins.json")
def sha(p):
    with open(p,"rb")as f:return hashlib.file_digest(f,"sha256").hexdigest()
def run(cmd,*,cwd=None,log=None,timeout=240):
    p=subprocess.run([str(x)for x in cmd],cwd=cwd,capture_output=True,timeout=timeout)
    if log is not None:Path(log).write_bytes(p.stdout+p.stderr)
    if p.returncode:raise ValueError("889Q command refused: "+p.stderr.decode(errors="replace")[-2000:])
    return p.stdout

def verify_output(out):
    out=Path(out)
    results={}
    for tag,e in EXPECTED.items():
        b=json.loads((out/f"{tag}-build.json").read_bytes())
        n=json.loads((out/f"{tag}-native.json").read_bytes())
        depth=json.loads((out/f"{tag}-cancelled-depth.json").read_bytes())
        source_depth=json.loads((out/f"{tag}-source-depth.json").read_bytes())
        ver=(out/f"{tag}-verify.log").read_text()
        assert f"verified_pairs {e['pairs']} checked_endpoints {2*e['pairs']}"in ver
        assert b["source_sha256"]==e["source"]and b["candidate_sha256"]==e["candidate"]and b["verified_indices_sha256"]==e["indices"]
        assert b["old_instructions"]==e["old"]and b["candidate_instructions"]==e["new"]and b["static_T_like"]==e["T"]and b["width"]==889
        assert b["removed_instructions"]==2*e["pairs"]and b["register_registry_equal"]and b["HMR_classical_write_stream_unmodified"]and b["unchanged_retained_operand_columns_readback"]
        assert depth["reaction_depth"]==source_depth["reaction_depth"]==e["depth"]and depth["instructions"]==e["new"]and source_depth["instructions"]==e["old"]
        assert n["source_sha256"]==e["source"]and n["candidate_sha256"]==e["candidate"]and n["all_output_digests_and_active_T_equal"]and n["static_T_like"]==e["T"]
        assert [p["seed_sequence"]for p in n["panels"]]==[301230114500,20261231131507]
        for p in n["panels"]:
            assert p["shots_each"]==4096 and p["failure_count_each"]==0 and p["mask_errors_each"]==0 and p["candidate_active_instructions"]<p["source_active_instructions"]
            assert len(p["batches"])==2 and all(r["equal_outputs"]for r in p["batches"])
            for r in p["batches"]:
                a,c=r["source"],r["candidate"]
                keys=("value_errors","raw_phase_errors","exclusive_phase_errors","mask_errors","ancilla_errors","active_T_total","value_digest","ancilla_digest","mask_digest","phase_digest","value_error_indices","raw_phase_error_indices","mask_error_indices")
                assert all(a[k]==c[k]for k in keys)
                assert not any(a[k]for k in ("value_errors","raw_phase_errors","exclusive_phase_errors","mask_errors","ancilla_errors"))
        gz=out/f"{tag}-cancelled.kmb.gz"
        # Content proof additionally verifies decompressed native bytes, not just
        # a gzip digest; no dependence on gzip implementation's compression level.
        with gzip.open(gz,'rb')as f:raw=hashlib.file_digest(f,"sha256").hexdigest()
        assert raw==e["candidate"]
        results[tag]={"build":b,"native":n,"source_streaming_depth":source_depth,"candidate_streaming_depth":depth,
                      "candidate_gzip_sha256":sha(gz),"gzip_bytes":gz.stat().st_size,"independent_verified_pairs":e["pairs"]}
    return results

def run_study(repos):
    root=Path(repos["artifacts"]).resolve();out=Path(repos["study_output"]).resolve();out.mkdir(parents=True,exist_ok=True)
    if json.loads((HERE/"r6-complete-artifact-pins.json").read_bytes())!=PINS:raise ValueError("private artifact manifest mismatch")
    for name,want in PINS.items():
        p=(root/name).resolve()
        if not p.is_relative_to(root)or not p.is_file()or sha(p)!=want:raise ValueError("private source pin mismatch "+name)
    native=shutil.which("python3.13");compiler=shutil.which("g++");gzi=shutil.which("gzip")
    if not(native and compiler and gzi):raise ValueError("native compiler/python/gzip unavailable")
    with tempfile.TemporaryDirectory(prefix="r6-complete-")as td:
        w=Path(td);prior=w/"cost58-prior";prior.mkdir()
        archive=root/"components/AXIOM-R13-Cost58-Fourier-Arithmetic-Evidence.zip"
        with zipfile.ZipFile(archive)as z:
            for name in ("splice_full_10.py","original-trace6.kmb","fourier10-trace6.kmb"):(prior/name).write_bytes(z.read(name))
        src52=root/"f1cost52.kmb"
        s=prior/"splice_full_10.py"
        old="/workspace/scratch/116716db6685/billion-anchor/f1cost52.kmb"
        code=s.read_text()
        if code.count(old)!=1:raise ValueError("pinned reconstruction source anchor changed")
        s.write_text(code.replace(old,str(src52)))
        run([sys.executable,s],cwd=prior,log=out/"cost58-rebuild.log")
        src58=prior/"f1cost52-fourier10.kmb"
        if sha(src58)!=EXPECTED["cost58"]["source"]:raise ValueError("Cost58 reconstruction changed")
        for source,binary in (("scan_clifford_cancel.cpp","scan"),("verify_pairs_reverse.cpp","verify")):
            run([compiler,"-O3","-std=c++17",HERE/source,"-o",w/binary],log=out/(binary+"-compile.log"))
        run([compiler,"-O3","-std=c++17",root/"narrow/narrow-delivery/peer/stream_depth_tag.cpp","-o",w/"depth"],log=out/"depth-compile.log")
        for tag,src in (("cost52",src52),("cost58",src58)):
            tab=w/f"{tag}-pairs.tsv";ix=w/f"{tag}-remove.bin";cand=w/f"{tag}-cancelled.kmb"
            run([w/"scan",src,tab,"0"],log=out/f"{tag}-scan.log")
            run([w/"verify",src,tab,ix],log=out/f"{tag}-verify.log")
            run([sys.executable,HERE/"build_cancelled.py",src,ix,cand,w/f"{tag}-build.json"],log=out/f"{tag}-build.log")
            shutil.copyfile(w/f"{tag}-build.json",out/f"{tag}-build.json")
            run([w/"depth",src],log=out/f"{tag}-source-depth.json")
            run([w/"depth",cand],log=out/f"{tag}-cancelled-depth.json")
            # Pinned actual paired sampler, 8192 shots per source and candidate.
            run([native,HERE/"native_paired.py",root,tag,w/f"{tag}-native.json"],log=out/f"{tag}-native.log")
            shutil.copyfile(w/f"{tag}-native.json",out/f"{tag}-native.json")
            with (out/f"{tag}-cancelled.kmb.gz").open("wb")as f:
                subprocess.run([gzi,"-1","-n","-c",str(cand)],stdout=f,check=True,timeout=180)
            # No raw competition binary, original kit or giant scan ledgers
            # copied to the durable output; only new generated candidates.
    result=verify_output(out)
    return {"passed":True,"scope":"actual complete Cost52 and Cost58 889Q Clifford commutation cancellation: exact source-bound gate equivalence, paired original official sampler and compact native simulator; same-panel core score and streaming reaction depth unchanged; no benchmark promotion",
            "complete_decoder":True,"score_improvement":False,"admitted":False,"width":889,"results":result,
            "sources":[{"path":"axiom_loop/nexus/"+x,"sha256":sha(HERE/x)}for x in FILES],"private_source_pins":PINS}

if __name__=="__main__":
    if len(sys.argv)==3:print(json.dumps(run_study({"artifacts":sys.argv[1],"study_output":sys.argv[2]}),sort_keys=True))
    else:raise SystemExit("complete_r6.py ARTIFACT_ROOT OUTPUT")
