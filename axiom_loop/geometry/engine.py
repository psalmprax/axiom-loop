"""AXIOM-GEO R1 experimental unified engine and certificate boundary."""
from fractions import Fraction
from dataclasses import asdict
from .charts import discover,verify,anf_baseline,symmetry_generators,linear_symmetry_group,Certificate
from .invariants import infer,rank,signature
from .normal_forms import normal_form,evaluate
from .rules import Policy,apply_policy,learn
from .reversible import compile_certificate
from .transfer import RuleAtlas
from .field_geometry import discover_tensor,verify_field,verify_terms
from .paired_geometry import recover_pair,verify_pair
from .algebra_geometry import discover_product_algebra,verify_product_algebra

class GeometryEngine:
    """Discover within explicit grammars; retain ambiguity and honest refusals."""
    def boolean(self,n,target,*,rule='balanced',beam=24,max_gates=6,max_dimension=9,products_cap=2_000_000,policy=None,atlas=None):
        opts=dict(beam=beam,max_gates=max_gates,max_dimension=max_dimension,products_cap=products_cap)
        baseline=anf_baseline(n,target)
        if policy:
            if isinstance(policy,dict):policy=Policy(**policy)
            c,m=apply_policy(n,target,policy,**opts)
        else:
            c,m=discover(n,target,rule=rule,**opts)
            if c is None or c.and_count>=baseline.and_count:c=baseline
        atlas_hit=False
        if atlas is not None:
            if isinstance(atlas,dict):atlas=RuleAtlas.from_dict(atlas)
            candidate=atlas.lookup(n,target)if n<=4 else None
            atlas_hit=candidate is not None
            if candidate and candidate.and_count<c.and_count:c=candidate
        if not verify(c,target):raise AssertionError("independent scalar verifier")
        _,cost=compile_certificate(c)
        return dict(kind='boolean',input_bits=n,target=list(target),searched_rule=m['rule'],
                    baseline=baseline.to_dict(),certificate=c.to_dict(),cost=cost,search=m,
                    improved=c.and_count<baseline.and_count,atlas_hit=atlas_hit,verified=True)
    def invariant(self,transformations,*,field='Q',max_trials=10000):
        if field not in ('Q','GF2'):raise ValueError('field')
        p=2 if field=='GF2'else None
        r=[infer(transformations,kind,p,max_trials)for kind in ('symmetric','alternating')]
        # Do not silently select one when multiple nondegenerate families exist.
        return dict(kind='invariant',field=field,forms=r,
                    candidates=[x['kind']for x in r if x['nondegenerate']],
                    ambiguous=sum(x['nondegenerate']for x in r)>1,
                    verified=True)
    def signed_permutation(self,n,p,phase,old_cost):
        c=normal_form(n,tuple(p),phase,old_cost)
        return dict(kind='signed_permutation',input_bits=n,original_cost=old_cost,certificate=c,
                    improved=c is not None,verified=c is not None,
                    refusal=None if c is not None else 'no smaller normal form in supported grammar')
    def field_tensor(self,table,*,limit=4096):
        result=discover_tensor(table,limit=limit)
        if not result['recognized']:
            alternative=discover_product_algebra(table,limit=limit)
            if alternative is not None:result=alternative
        return dict(kind='field_tensor',verified=bool(result['recognized']),**result)
    def paired_tensor(self,table,full_rank_masks):
        c=recover_pair(table,full_rank_masks)
        return dict(kind='paired_tensor',verified=c is not None and verify_pair(table,c),certificate=c)
    def train_atlas(self,panel,**budget):
        policies=learn(panel,**budget);p=policies[0];atlas=RuleAtlas()
        for n,t in panel:
            c,_=apply_policy(n,t,p,**budget);atlas.add(c,t)
        return dict(kind='atlas',policy=asdict(p),atlas=atlas.to_dict(),indexed_charts=len(atlas.index),transforms=atlas.transforms,verified=True)
    def train(self,panel,**budget):
        return [asdict(x)for x in learn(panel,**budget)]

def verify_receipt(problem,receipt):
    """Separate receipt verifier; no search, policy, or incumbent trusted."""
    kind=problem['kind']
    if kind!=receipt.get('kind'):return False
    if kind=='boolean':
        d=receipt['certificate'];c=Certificate(d['input_bits'],tuple(map(tuple,d['gates'])),tuple(d['outputs']))
        if c.input_bits!=problem['input_bits'] or not verify(c,problem['target']):return False
        return receipt.get('cost')==compile_certificate(c)[1]
    if kind=='signed_permutation':
        c=receipt.get('certificate')
        if not c:return False
        n=problem['input_bits'];nf=c['normal']
        if c['cost']!=len(nf['phase_products'])+len(nf['translations'])or c['cost']>=problem['old_cost']:return False
        return all(evaluate(n,nf,x)==(problem['permutation'][x],problem['phase']>>x&1)for x in range(1<<n))
    if kind=='field_tensor':
        if receipt.get('geometry')=='product_fields':return verify_product_algebra(problem['table'],receipt)
        return receipt.get('recognized',False) and verify_field(problem['table'],receipt['certificate']) and verify_terms(problem['table'],receipt['terms'])
    if kind=='paired_tensor':
        c=receipt.get('certificate')
        return c is not None and verify_pair(problem['table'],c)
    if kind=='atlas':
        rules=receipt['atlas']['rules'];panel=problem['panel']
        if len(rules)!=len(panel):return False
        for row,source in zip(rules,panel):
            n,target=source
            d=row['certificate'];c=Certificate(d['input_bits'],tuple(map(tuple,d['gates'])),tuple(d['outputs']))
            if c.input_bits!=n or list(row['target'])!=list(target)or not verify(c,target):return False
        return True
    if kind=='invariant':
        p=2 if problem.get('field','Q')=='GF2'else None
        ff=lambda x:(int(x)&1)if p==2 else Fraction(x)
        A=[[[ff(v)for v in row]for row in m]for m in problem['transformations']];n=len(A[0])
        for item in receipt['forms']:
            typ=item['kind']
            if typ not in ('symmetric','alternating'):return False
            entries=[(a,b)for a in range(n)for b in range(a if typ=='symmetric'else a+1,n)]
            equations=[]
            sg=1 if typ=='symmetric'else -1
            # Assemble constraint coefficients directly from coordinate indices,
            # independently of the inference solver's matrix basis transforms.
            for m in A:
                for i in range(n):
                    for j in range(n):
                        row=[]
                        for a,b in entries:
                            v=m[a][i]*m[b][j]-int(i==a and j==b)
                            if a!=b:v+=sg*(m[b][i]*m[a][j]-int(i==b and j==a))
                            row.append(ff(v))
                        equations.append(row)
            exact_dim=len(entries)-rank(equations,p)
            if exact_dim!=item['invariant_space_dimension']or len(item['basis'])!=exact_dim:return False
            flat=[[ff(G[a][b])for a,b in entries]for G in item['basis']]
            if rank(flat,p)!=exact_dim:return False
            for G in item['basis']+([item['witness']]if item['witness']else []):
                G=[[ff(v)for v in r]for r in G]
                if len(G)!=n or any(len(r)!=n for r in G):return False
                if item['kind']=='symmetric'and any(G[i][j]!=G[j][i]for i in range(n)for j in range(n)):return False
                if item['kind']=='alternating'and (any(G[i][i]for i in range(n))or any(ff(G[i][j]+G[j][i])for i in range(n)for j in range(n))):return False
                for m in A:
                    for i in range(n):
                        for j in range(n):
                            if ff(sum(m[k][i]*G[k][l]*m[l][j]for k in range(n)for l in range(n)))!=G[i][j]:return False
            if item['witness']:
                G=[[ff(v)for v in r]for r in item['witness']]
                if rank(G,p)!=item['witness_rank']or item['nondegenerate']!=(rank(G,p)==n):return False
                if p is None and typ=='symmetric'and tuple(item['signature'])!=signature(G):return False
            elif item['nondegenerate']or item['witness_rank']!=0:return False
        return True
    raise ValueError('kind')
