"""Fail-closed representation admission gate (R8).
It verifies hash-pinned evidence and explicit contract against a trusted policy.
A successful gate is not proof by itself: independent domain checker receipts
must be produced/replayed outside this metadata evaluator. Never executes code
from the submitted manifest. The policy must be frozen independently.
"""
import json, hashlib, re, sys, argparse
from pathlib import Path
HEX=re.compile(r'^[0-9a-f]{64}$')
SCHEMA='axiom-representation-contract/v1'
MANDATORY={'exact_linear_tensor','frobenius_chart','stem_metric_units','arithmetic_quotient','integral_lattice','quantum_semantics','decoder','hybrid_model'}
VERDICTS={'exact_scope','finite_validation','blocked','not_applicable'}
class Refusal(ValueError):pass
def require(x,msg):
    if not x:raise Refusal(msg)
def strict_json(p):
    def pairs(xs):
        d={}
        for k,v in xs:
            require(k not in d,'duplicate key');d[k]=v
        return d
    return json.loads(p.read_text(),object_pairs_hook=pairs,parse_constant=lambda k:(_ for _ in ()).throw(Refusal('nonfinite')))
def digest(p):
    h=hashlib.sha256()
    with open(p,'rb')as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def keys(d,expected):
    require(type(d)==dict and set(d)==set(expected),'unexpected or missing fields')
def checked(root,ref):
    keys(ref,('path','sha256'));p=Path(ref['path'])
    require(not p.is_absolute() and '..' not in p.parts,'path escape')
    p=(root/p).resolve()
    require(p.is_relative_to(root) and p.is_file(),'missing/unsafe evidence')
    require(type(ref['sha256'])==str and HEX.fullmatch(ref['sha256']) and digest(p)==ref['sha256'],'evidence hash mismatch')
    return p
def nonempty(x):return type(x)==str and bool(x.strip())
def evaluate(path,policy_path,policy_sha):
    path=Path(path).resolve();root=path.parent;policy_path=Path(policy_path).resolve()
    require(policy_sha==digest(policy_path),'trusted policy hash mismatch')
    policy=strict_json(policy_path);manifest=strict_json(path)
    keys(policy,('schema','scopes'));keys(manifest,('schema','release','policy_sha256','tracks','promotion'))
    require(policy['schema']==manifest['schema']==SCHEMA,'schema mismatch')
    require(manifest['policy_sha256']==policy_sha,'policy mismatch')
    require(nonempty(manifest['release']),'release identity missing')
    require(type(policy['scopes'])==dict and set(policy['scopes'])==MANDATORY,'scope policy incomplete')
    require(type(manifest['tracks'])==list,'tracks must be list')
    seen={}
    for t in manifest['tracks']:
        keys(t,('scope','contract','verdict','evidence','limitations'))
        s=t['scope'];require(s in MANDATORY and s not in seen,'unknown or duplicate scope')
        spec=policy['scopes'][s]
        keys(spec,('contract','admitted_verdicts','required_evidence_sha256'))
        # Exact agreement with independently frozen domain/field/axes/invariant/semantic scope.
        require(t['contract']==spec['contract'],'contract field/order/semantic mismatch: '+s)
        require(t['verdict'] in VERDICTS and t['verdict'] in spec['admitted_verdicts'],'unsupported verdict: '+s)
        require(nonempty(t['limitations']),'missing declared limitation')
        require(type(t['evidence'])==list and bool(t['evidence']),'no evidence: '+s)
        refs=[]
        for r in t['evidence']:
            checked(root,r);refs.append(r['sha256'])
        require(len(refs)==len(set(refs)),'duplicate evidence')
        require(set(spec['required_evidence_sha256'])<=set(refs),'required domain evidence absent: '+s)
        seen[s]=t['verdict']
    require(set(seen)==MANDATORY,'mandatory scopes absent')
    p=manifest['promotion'];keys(p,('request_global_equivalence','request_complete_decoder','request_general_model'))
    require(all(type(v)==bool for v in p.values()),'promotion flag type')
    # This representation gate never promotes universal, physical, complete decoder or general LLM claims.
    # Those require distinct prelocked application release evidence, independent of this gate.
    blocked=[k for k,v in p.items() if v]
    return dict(schema=SCHEMA,release=manifest['release'],integrity_pass=True,scoped_admissions=seen,global_promotion_eligible=False,unsupported_claims=blocked,claims_valid=not blocked,
                interpretation='Integrity and scoped domain evidence only; not a theorem prover or proof of universal representation sufficiency.')
def main():
    p=argparse.ArgumentParser();p.add_argument('manifest');p.add_argument('policy');p.add_argument('--policy-sha256',required=True);a=p.parse_args()
    try:
        r=evaluate(a.manifest,a.policy,a.policy_sha256)
    except (Refusal,OSError,ValueError,TypeError,KeyError) as e:
        print(json.dumps({'integrity_pass':False,'claims_valid':False,'reason':str(e)},indent=2));sys.exit(2)
    print(json.dumps(r,indent=2));sys.exit(0 if r['claims_valid'] else 3)
if __name__=='__main__':main()
