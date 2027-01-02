"""Replay self-contained, pinned experiment bundle. One disjoint track per job."""
from pathlib import Path
import subprocess as sp, tempfile, zipfile, hashlib, sys, os, json, shutil, math
BASE=Path(__file__).parent
def run(args,cwd,stdout=None):
    print("RUN",args,flush=True)
    sp.run(args,cwd=cwd,check=True,stdout=stdout,env={**os.environ,"OPENBLAS_NUM_THREADS":"1","MPLCONFIGDIR":"/tmp/formula-mpl"})
def cmp_json(a,b,abs_tol=1e-8,rel_tol=1e-6):
    def compare(x,y,p=""):
        assert type(x)==type(y),p
        if isinstance(x,dict):
            assert x.keys()==y.keys(),p
            for k in x:compare(x[k],y[k],p+"/"+k)
        elif isinstance(x,list):
            assert len(x)==len(y),p
            for i,(l,r) in enumerate(zip(x,y)):compare(l,r,p+"/"+str(i))
        elif isinstance(x,float):assert math.isclose(x,y,abs_tol=abs_tol,rel_tol=rel_tol),(p,x,y)
        else:assert x==y,(p,x,y)
    compare(json.loads(Path(a).read_text()),json.loads(Path(b).read_text()))
def main(track):
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)
        z=p/"bundle.zip";z.write_bytes(b"".join(x.read_bytes()for x in sorted(BASE.glob("formula-evidence.zip.part*"))))
        assert hashlib.sha256(z.read_bytes()).hexdigest()==(BASE/"BUNDLE_SHA256.txt").read_text().split()[0]
        with zipfile.ZipFile(z)as f:
            assert f.testzip() is None
            assert all(not Path(n).is_absolute() and ".." not in Path(n).parts for n in f.namelist())
            f.extractall(p)
        if track=="A":
            q=p/"A-geometry";run(["sha256sum","-c","FROZEN_SHA256.txt"],q)
            with (q/"replay.json").open("w")as f:run([sys.executable,"escape.py"],q,f)
            cmp_json(q/"receipt.json",q/"replay.json")
        elif track=="B":
            q=p/"B-qec";run(["sha256sum","-c","FROZEN_SHA256.txt"],q);run(["sha256sum","-c","EVIDENCE_SHA256.txt"],q)
            # Exact simulator reseeding is platform-dependent. Archived local
            # audit includes 60 actual batch reseeds. Hosted deterministic audit
            # verifies stored chronological forecasting and future-data controls.
            import gzip
            (q/"receipt.json").write_bytes(gzip.decompress((q/"receipt.json.gz").read_bytes()))
            run([sys.executable,"portable_audit.py"],q)
        elif track=="C":
            q=p/"C-conditional";run(["sha256sum","-c","SHA256SUMS.txt"],q)
            run([sys.executable,"verify.py"],q);run([sys.executable,"conditional.py","--out","replay.json"],q)
            cmp_json(q/"receipt.json",q/"replay.json")
        elif track=="D":
            q=p/"D-transfer";run(["sha256sum","-c","FROZEN_SHA256.txt"],q);run(["sha256sum","-c","BLIND_FROZEN_SHA256.txt"],q)
            for entry in json.loads((q/"pinned/MANIFEST.json").read_text()):
                data=(q/"pinned"/entry["path"]).read_bytes()
                assert hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==entry["sha"]
            old=(q/"receipt.json").read_bytes();blind=(q/"blind_receipt.json").read_bytes()
            run([sys.executable,"test_transfer.py"],q);run([sys.executable,"blind_router.py"],q)
            assert old==(q/"receipt.json").read_bytes() and blind==(q/"blind_receipt.json").read_bytes()
        elif track=="E":
            q=p/"E-qlike";run(["sha256sum","-c","FROZEN_SHA256.txt"],q);run([sys.executable,"-m","unittest","-v","test_benchmark"],q)
            import gzip
            (q/"receipt.json").write_bytes(gzip.decompress((q/"receipt.json.gz").read_bytes()))
            run([sys.executable,"benchmark.py","replay.json"],q);run([sys.executable,"verify_replay.py","receipt.json","replay.json"],q)
        elif track=="F":
            q=p/"F-discovery";run(["sha256sum","-c","EVIDENCE_SHA256.txt"],q)
            # All four snapshots are exact public Git blobs verified by root;
            # portable replay uses semantic guards, not BLAS-sensitive bytes.
            run([sys.executable,"portable_replay.py"],q)
        elif track=="root":
            q=p/"root";run(["sha256sum","-c","FROZEN_SHA256.txt"],q);run([sys.executable,"-m","unittest","-v","test_admission"],q)
        else:raise ValueError(track)
        print(track,"passed")
if __name__=="__main__":main(sys.argv[1])
