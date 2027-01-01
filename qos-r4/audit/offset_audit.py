"""Fresh independent actual 10M repeated-offset replay; no gate materialization
beyond two 100K candidate templates, but every distinct offset is executed."""
from pathlib import Path
import tempfile,subprocess,struct,json,gzip,hashlib
P=Path(__file__).resolve().parent
ROOT=P.parents[1]
def sha(c):return hashlib.sha256(json.dumps(c,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def main():
 with tempfile.TemporaryDirectory()as t:
    w=Path(t);paths=[];pins=[];oracles=[]
    for tag in ('primary','heldout'):
        cand=ROOT/'qos-r2/compiler/output'/f'{tag}-v3-optimized.json.gz'
        with gzip.open(cand,'rt')as f:c=json.load(f)
        p=w/(tag+'.bin');paths.append(p);pins.append(sha(c))
        assert c['qubits']==100000 and c['measure']==[]
        with p.open('wb')as f:
            f.write(struct.pack('<I',len(c['gates'])))
            for op,*q in c['gates']:
                f.write(struct.pack('<IIII',0,*q,0)if op=='CX'else struct.pack('<IIII',1,*q)if op=='CCX'else(_ for _ in()).throw(ValueError(op)))
        blocks=json.loads((ROOT/'qos100k/compiler/output'/f'{tag}-blocks.json').read_text())
        p=w/(tag+'-oracle.bin');oracles.append(p);g=[]
        for block in blocks:
            a=block['control']
            for y,row in zip(block['outputs'],block['rows']):
                for j,b in enumerate(block['inputs']):
                    if row>>j&1:g.append((1,a,b,y))
        with p.open('wb')as f:
            f.write(struct.pack('<I',len(g)))
            for x in g:f.write(struct.pack('<IIII',*x))
    exe=w/'replay';subprocess.run(['g++','-O3','-std=c++17',str(P/'offset_replay.cpp'),'-o',str(exe)],check=True)
    r=json.loads(subprocess.check_output([str(exe),*map(str,paths+oracles)]))
    assert r['gates_replayed']==44379900 and r['ccx_replayed']==1146400 and r['physical_wire_positions']==10000000
    r.update(candidate_hashes=pins,scope='actual 100 independently sampled disjoint offset tiles, two frozen R2/R3 incumbents; R4 matches only if its output hashes are equal; not dense quantum state or universal optimality')
    (P/'offset-independent.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
if __name__=='__main__':main()
