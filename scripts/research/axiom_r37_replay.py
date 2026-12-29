"""Reproduce all eight actual-source R37 certified splices; no remote access."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from axiom_r37_commuting_splice import splice, sha

ROOT=Path(__file__).resolve().parents[2]
EVIDENCE=ROOT/'docs/evidence/axiom-r37-decoder'

def replay(source,output):
    if output.exists():raise ValueError('output must be new')
    manifest=json.loads((EVIDENCE/'passes.json').read_text())
    if sha(source)!=manifest[0]['splice']['source_sha256']:raise ValueError('source digest')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        tmp=Path(tmp); binary=tmp/'verify'
        subprocess.run(['g++','-std=c++17','-O3',str(ROOT/'scripts/native/axiom_r37_commuting_pairs.cpp'),'-o',str(binary)],check=True)
        for i,row in enumerate(manifest):
            packed=EVIDENCE/row['proof_file']
            if sha(packed)!=row['compressed_proof_sha256']:raise ValueError('compressed proof digest')
            raw=gzip.decompress(packed.read_bytes())
            if hashlib.sha256(raw).hexdigest()!=row['proof_sha256']:raise ValueError('proof digest')
            proof=tmp/'proof';proof.write_bytes(raw);drops=tmp/'drops'
            result=subprocess.run([binary,'verify',source,proof,drops],check=True,capture_output=True,text=True)
            if json.loads(result.stderr)!=row['verification']:raise ValueError('verification receipt mismatch')
            candidate=output if i==len(manifest)-1 else tmp/f'candidate-{i}'
            actual=json.loads(json.dumps(splice(source,candidate,drops)))
            if actual!=row['splice']:raise ValueError('splice receipt mismatch')
            if source.parent==tmp:source.unlink()
            source=candidate
            print(f"pass {row['pass']}: {actual['candidate_operations']} instructions; digest verified",flush=True)
    return sha(output)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args()
    print(replay(a.source.resolve(),a.output.resolve()))
