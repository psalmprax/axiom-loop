"""Combine independent representation admission and application release gate.
Call only after domain checkers were executed; never substitutes for them.
"""
import argparse,json,sys,importlib.util
from pathlib import Path
from representation_gate import evaluate,digest,require,Refusal
def combine(representation,application):
    require(representation['release']==application['release'],'release identity mismatch')
    ready=representation['integrity_pass'] and representation['claims_valid'] and all(s in ('exact_scope','finite_validation') for s in representation['scoped_admissions'].values())
    return {'release':representation['release'],'representation_ready':ready,'application_evidence_valid':application['evidence_valid'],'release_eligible':ready and application['release_eligible'],'claims_valid':ready and application['promotions_valid'],'representation':representation,'application':application}
def main():
    p=argparse.ArgumentParser();p.add_argument('representation');p.add_argument('policy');p.add_argument('application');p.add_argument('--policy-sha256',required=True);p.add_argument('--application-lock-sha256');p.add_argument('--release-gate',required=True,help='Trusted installed existing AXIOM application gate, not a path from a submitted manifest');a=p.parse_args()
    try:
        r=evaluate(a.representation,a.policy,a.policy_sha256)
        spec=importlib.util.spec_from_file_location('axiom_release_gate',Path(a.release_gate).resolve());mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        app=mod.evaluate(a.application)
        if app['release_eligible'] or not app['promotions_valid']:
            require(a.application_lock_sha256 is not None and a.application_lock_sha256==app['benchmark_lock_sha256'],'external application lock required')
        out=combine(r,app)
    except (Refusal,OSError,ValueError,TypeError,KeyError) as e:
        print(json.dumps({'claims_valid':False,'release_eligible':False,'error':str(e)},indent=2));sys.exit(2)
    print(json.dumps(out,indent=2));sys.exit(0 if out['claims_valid'] else 3)
if __name__=='__main__':main()
