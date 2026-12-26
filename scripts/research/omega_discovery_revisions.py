"""Bounded train-only policy revision and falsification-driven equation repair."""
import argparse,json
from fractions import Fraction
from itertools import product
from pathlib import Path
from axiom_loop.research.omega_roadmap_controller import bounded_policy_revision
from scientia_x.omega_discovery_roadmap import discover
from apedp_dyn.omega_discovery_roadmap_certificate import verify_observations

def run(charts,output):
    data={r['content']:r for r in json.loads(charts.read_text())['rows']}
    unique=list(data.values());train=[r for r in unique if int(r['content'][:8],16)%4!=0];test=[r for r in unique if int(r['content'][:8],16)%4==0]
    policy=bounded_policy_revision(train,test,['base_greedy','refined_original','refined_greedy','infinity','shifted_infinity'],'base_original')
    # Post-hoc diagnostic family: repair insufficient polynomial degree using
    # only training contradictions. No confirmation outcomes enter revisions.
    panel=list(product(range(-2,3),repeat=2));future=list(product(range(3,6),repeat=2));rows=[]
    for case in range(36):
        deg=case%3+1
        def target(x,y):return (case+1)*x**deg+(case+2)*y+2
        y=[target(*p) for p in panel];steps=[];found=None
        for d in (1,2,3):
            r=discover(panel,y,degree=d,max_terms=3)
            steps.append({'degree':d,'status':r['status']})
            if r['status']=='UNIQUE':found=r['candidates'][0];break
        assert found is not None
        check=verify_observations(found,future,[target(*p) for p in future]);assert not check['errors']
        rows.append({'true_degree':deg,'selected_degree':steps[-1]['degree'],'steps':steps,'future':check})
    # Deliberately non-family samples: exact exponential over five distinct
    # nonnegative x values cannot be matched by a total-degree <=3 polynomial.
    bad=list(product(range(5),range(5)));y=[Fraction(2)**x+y for x,y in bad]
    negative=[discover(bad,y,degree=d,max_terms=3)['status'] for d in (1,2,3)]
    assert negative==['INCONSISTENT']*3
    output.write_text(json.dumps({'scope':'exploratory offline revision, not general RSI or SSI','policy':policy,'equation_revisions':rows,'nonfamily_control':negative},indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('charts',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.charts,a.output)
