"""Small content-addressed, independently transportable research receipts."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha(data):return hashlib.sha256(data).hexdigest()
def load_joint():
    root=HERE/"evidence"
    d=json.loads((root/"joint.json").read_text())
    for name in ("training","final"):
        if name in d:continue
        d[name]=[]
        for row in d[name+"_parts"]:
            f=root/row["file"];raw=f.read_bytes()
            if sha(raw)!=row["sha256"]:raise ValueError("evidence digest")
            d[name]+=json.loads(raw)
    return d
def split_joint():
    root=HERE/"evidence";p=root/"joint.json";d=json.loads(p.read_text())
    for name,size in (("training",6),("final",1)):
        rows=d.pop(name);parts=[]
        for i in range(0,len(rows),size):
            f=root/f"joint-{name}-{i//size:02}.json"
            raw=(json.dumps(rows[i:i+size],separators=(",",":"))+"\n").encode()
            f.write_bytes(raw);parts.append(dict(file=f.name,sha256=sha(raw)))
        d[name+"_parts"]=parts
    p.write_text(json.dumps(d,indent=2)+"\n")
if __name__=="__main__":split_joint()
