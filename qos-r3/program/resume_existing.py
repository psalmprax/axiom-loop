"""Resume a stored circuit by source hash, without resupplying its source file."""
import argparse,json,sqlite3,sys
from contextlib import closing
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"qos-r3/optimizer"))
from checkpoint_optimizer import run,verify_selection,semantics_identity,_lineage,_load
from semantic_proof import digest

def resume(db_path,source_sha=None,*,max_new_passes=64):
    p=Path(db_path).resolve()
    if not p.is_file():raise ValueError("checkpoint database missing")
    # Read-only lookup before optimization; no implicit selection of an old
    # semantics lineage and no source supplied from an external path.
    with closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True)) as db:
        rows=db.execute("SELECT lineage,source FROM jobs WHERE semantics=?",(digest(semantics_identity()),)).fetchall()
        available=[(lin,sha) for lin,sha in rows if lin==_lineage(sha)]
        if source_sha is None:
            if len(available)!=1:raise ValueError("specify source hash; zero or multiple compatible lineages")
            source_sha=available[0][1]
        if ( _lineage(source_sha),source_sha) not in available:raise ValueError("no compatible saved lineage")
        source=_load(db,source_sha)
    r=run(source,p,max_new_passes=max_new_passes)
    if not verify_selection(source,r["circuit"],r["receipt"]):raise ValueError("resumed selection verification failed")
    return r
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",type=Path,required=True);p.add_argument("--source-sha");p.add_argument("--passes",type=int,default=64);p.add_argument("--out",type=Path)
    a=p.parse_args();r=resume(a.db,a.source_sha,max_new_passes=a.passes)
    if a.out:
        from tile_program import write_atomic
        write_atomic(a.out,r)
    print(json.dumps({k:r["receipt"][k] for k in ("source_sha256","best_sha256","state","cursor","accepted","rejected","best_metric")},indent=2))
if __name__=="__main__":main()
