"""Replay the preserved R3 selected mathematical certificates, not search timings.
The DQI trace panels additionally require the pinned large KMB and lifetime files.
"""
import argparse,gzip,json
from pathlib import Path
from axiom_loop.research.omega_qdc_scalable import replay,replay_whole_zx
from axiom_loop.research.omega_qdc_external import check
from apedp_dyn.omega_qdc_scalable import clifford_equal,verify_linear,monomial_equal,resources
from apedp_dyn.omega_qdc_angle import verify_rz
from apedp_dyn.omega_qdc_qec import verify_graph_encoder
from apedp_dyn.omega_qdc_hardware import verify_schedule
from apedp_dyn.omega_qdc_certificate import digest

def require(a,b):
    if digest(a)!=digest(b):raise ValueError('replay mismatch')

def study(root):
    def get(name):
        with gzip.open(root/('qdc-r3-'+name+'.json.gz'),'rt') as f:return json.load(f)
    counts={}
    def add(k):counts[k]=counts.get(k,0)+1
    s=get('scalable')
    for row in s['scalable_certificates']:
        require(clifford_equal(row['width'],row['source'],row['target']),row['certificate']);add('clifford')
    for row in s['source']+s['affine']:
        replay(row['receipt']);add('circuit')
        if 'depth_receipt' in row:replay(row['depth_receipt']);add('depth_capped')
    e=get('external')
    portfolio={k:0 for k in ('t','cx','gates','depth')}
    for row in e['rows']:
        r=row['internal'];replay(r);n=row['width'];choices=[r['selected']]
        for backend,b in row['backends'].items():
            c=b['selected']
            if c is None:continue
            g,p=check(n,row['source'],c['gates']);require(g,c['gates']);require(p['certificate'],c['certificate']['certificate']);require(resources(n,g),c['resources']);add(backend);choices.append(c)
        best=min(choices,key=lambda c:tuple(c['resources'][k] for k in portfolio))
        for k in portfolio:portfolio[k]+=best['resources'][k]
    o=get('other')
    for row in o['angles']:
        for a in row['arms']:
            c=a['selected'];require(verify_rz(*row['angle'],c['gates']),c['certificate']);add('angle')
    for row in o['codes']:
        for c in row['candidates']:
            require(verify_graph_encoder(c['n'],c['edges'],c['word'],c['checks'],c['logical_wire'],c['encoder']),c['certificate']);add('qec')
    for r in o['instruments']:replay(r);add('instrument')
    h=get('hardware')
    for row in h['pairs']:
        for key in ('baseline','selected'):
            c=row[key];p=c['plan'];n=h['width'];inv={v:u for u,v in enumerate(c['layout'])}
            logical=[(op,*(inv[q] for q in qq)) for op,*qq in c['gates']]
            require(monomial_equal(n,h['source'],logical),c['logical_proof']);require(verify_schedule(n,c['gates'],p['profile'],p['schedule']),p['certificate']);add('hardware')
    b=get('budget')
    for rows in (b['training'],b['evaluation'],b['equal_attempt_control']):
        for x in rows:
            p=x.get('problem') or b['evaluation'][x['case']]['problem']
            for a in x['arms'].values():
                require(verify_linear(p,a['gates']),a['certificate']);require(resources(p['qubits'],a['gates']),a['selected']);add('budget')
    replay_whole_zx(get('whole-zx'));add('whole_zx')
    return {'replayed':counts,'portfolio':portfolio}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('evidence',type=Path);a=p.parse_args();print(json.dumps(study(a.evidence),indent=2))
