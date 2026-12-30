"""Re-run pinned five-repo reference cases with new CRT rational bridge in place of exact scalar direct evaluator."""
from pathlib import Path
import sys,json
R=Path(__file__).parent
sys.path.insert(0,str(R.parents[1]/'bridge1000/integration'))
import replay_repositories as old
# Remove ambiguity: this module has a different fully-qualified name when invoked as main.
import modular_bridge as modular
from representation_bridge import certify as scalar_certify,verify as scalar_verify
def certify(spec):
    return modular.certify(spec) if spec['semiring']=='rational' else scalar_certify(spec)
def verify(spec,c):
    return modular.verify(spec,c) if spec['semiring']=='rational' else scalar_verify(spec,c)
old.certify=certify;old.verify=verify
rows={}
for name,run in [('AXIOM-GTC',old.gtc),('SCIENTIA-X',old.scientia),('AXIOM-LOOP',old.loop),('APEDP',old.apedp),('MAG-GRAV',old.mag)]:
    rows[name]=run()
    print(name,len(rows[name]),'passed')
out={'scope':'previous pinned repo reference cases rerun with exact CRT contraction for the signed rational factor paths; nonrational LOOP guard and chart tests remain original scalar regression','counts':{k:len(v)for k,v in rows.items()},'total':sum(map(len,rows.values())),'rows':rows}
(R/'repo-crt-replay.json').write_text(json.dumps(out,indent=2)+'\n')
