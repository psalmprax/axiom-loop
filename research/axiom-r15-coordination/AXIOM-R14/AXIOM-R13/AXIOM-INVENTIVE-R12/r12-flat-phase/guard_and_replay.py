"""Conservative resource guard plus independent exact R4 amplitude replay."""
import argparse,json,hashlib
from pathlib import Path
from phase_portfolio import METRICS
from scientia_x.quantum_path_discovery import compile_circuit,rmul,zeta,scale

def run(root,receipt):
    source={x['id']:x for x in json.load(open(root/'r11-receipt.json'))['rows']}
    rows=[];checks=0
    for f in receipt['rows']:
        a,b=f['incumbent'],f['selected'];improved=f['method']!='R11_incumbent'
        safe=all(b[k]<=a[k] for k in METRICS)
        out={'id':f['id'],'family':f['family'],'incumbent':a,'native_selected':b,
             'guarded_selected':b if safe else a,'depth_regression':b['depth']>a['depth'],
             'guard_preserves_incumbent':not safe or not improved}
        if improved:
            table=f.get('table',source.get(f['id'],{}).get('table'))
            assert table is not None
            n=f['n'];g=[tuple(x) for x in f['gates']]
            q=compile_circuit(n,[('H',j) for j in range(n)]+g,term_budget=200000,max_paths=2048)
            for x,e in enumerate(table):
                z=q.amplitude(x,branch_budget=20000)
                assert z.hadamards>=n and (z.hadamards-n)%2==0
                assert rmul(z.numerator,zeta(f['global_phase']))==scale(zeta(e),1<<((z.hadamards-n)//2))
                checks+=1
            out['independent_R4_checks']=len(table)
        rows.append(out)
    return {'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'independent_R4_checks':checks,'rows':rows,
            'guard':'retain exact R11 incumbent if selected R12 candidate worsens any declared metric; no re-search'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('fixtures',type=Path);p.add_argument('receipt',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    a.out.write_text(json.dumps(run(a.fixtures,json.loads(a.receipt.read_text())),indent=2)+'\n')
