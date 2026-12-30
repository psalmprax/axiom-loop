"""Independent explicit same-group-word witnesses for each invertible rejected action;
plus small exhaustive finite-group controls, outside the 1600 case count.
"""
from group_descent import *

def group_word(G,gens,w):
 g=G.e
 for j in w:g=G.mul(g,gens[j])
 return g

def matrix_word(S,w,p):
 T=np.eye(S[0].shape[0],dtype=np.int64)
 for j in w:T=T@S[j]%p
 return T

def witness(F,G,gens,chi,As):
 S=[lin(F,A,chi[g])for g,A in zip(gens,As)];p=F.p
 # Independent canonical group words formed without looking at candidate semilinear operators.
 for i,g in enumerate(gens):
  L=(i,);R0=G.words[g]
  if not np.array_equal(matrix_word(S,L,p),matrix_word(S,R0,p)):break
 else:
  for g,h in product(G.elements,repeat=2):
   L=G.words[g]+G.words[h];R0=G.words[G.mul(g,h)]
   if not np.array_equal(matrix_word(S,L,p),matrix_word(S,R0,p)):break
  else:raise AssertionError('no relation witness')
 x,y=group_word(G,gens,L),group_word(G,gens,R0);assert x==y
 U,V=matrix_word(S,L,p),matrix_word(S,R0,p);basis=int(np.flatnonzero(np.any(U!=V,axis=0))[0]);assert not np.array_equal(U[:,basis],V[:,basis])
 return {'word_left_generator_indices':L,'word_right_generator_indices':R0,'equal_abstract_group_element':x,'differing_Fp_basis_index':basis,'left_expanded_output':U[:,basis].tolist(),'right_expanded_output':V[:,basis].tolist(),'same_abstract_element_unequal_native_action':True}

def main():
 checks=[]
 for c in json.loads((R/'cases.json').read_text()):
  q=c['criterion'];
  if 'valid_action'not in q or q['valid_action']or not q['invertible']:continue
  x=c['input'];F=getfield(x['p'],x['m']);assert tuple(x['modulus_coefficients_low_to_high'])==F.mod;G=getgroup(x['group']);gens=list(map(tuple,x['generators']));chi={tuple(g):v for g,v in x['scalar_character']};w=witness(F,G,gens,chi,x['actions']);checks.append({'id':c['id'],'family':x['family'],**w})
 assert len(checks)==650
 # Minimal V4 rank2 over F2 exhaustive local involutions; no scalar action.
 F=getfield(2,2);G=getgroup('Cp2-2');gens=G.generators+[G.mul(*G.generators)];chi={g:0 for g in G.elements};J=[[1,1],[0,1]];As=[eye(2),eye(2),J];c,o,_=check(F,G,gens,chi,As);assert c['all_orders']and c['commuting_when_required']and c['all_pairwise_overlaps']and not c['valid_action'];w=witness(F,G,gens,chi,As)
 small=[];F2=getfield(2,2)
 for bits in product(range(2),repeat=4):
  A=[list(bits[:2]),list(bits[2:])]
  if inv(F2,A)is not None and mm(F2,A,A)==eye(2):small.append(A)
 assert len(small)==4
 ct=Counter()
 for As2 in product(small,repeat=3):
  a,b,_=check(F2,G,gens,chi,list(As2));ct['pairs']+=1;assert a['all_orders']and a['all_pairwise_overlaps'];ct['commuting']+=a['commuting_when_required'];ct['valid']+=a['valid_action'];ct['commuting_relation_failures']+=a['commuting_when_required']and not a['valid_action']
 assert dict(ct)=={'pairs':64,'commuting':22,'valid':10,'commuting_relation_failures':12}
 # Faithful scalar character quotient, nontrivial linear kernel: valid action, only proper invariant subspace descends.
 chi2={g:g[0]for g in G.elements};B=eye(3);B[0][1]=1;As3=[eye(3),B,B];c2,o2,_=check(F,G,gens,chi2,As3);assert c2['valid_action']and not c2['effective_full_descent']and o2['kernel_invariant_K_dimension']==2 and o2['whole_group_invariant_Fp_dimension']==2
 summary={'invertible_invalid_relation_witnesses':len(checks),'witnesses':checks,'direct_triple_conflict':{'field':F.meta(),'group':G.name,'generators':gens,'actions':[eye(2),eye(2),J],'scalar_character':[(g,0)for g in G.elements],'criterion':c,'independent':o,'witness':w},'exhaustive_prime_coefficients_V4_rank2':dict(ct),'direct_valid_but_non_effective':{'field':F.meta(),'group':G.name,'generators':gens,'actions':As3,'scalar_character':[(g,chi2[g])for g in G.elements],'criterion':c2,'independent':o2},'scope':'Explicit certificate extraction plus supplemental controls, not additional numbered cases'}
 (R/'relation-witnesses.json').write_text(json.dumps(summary,separators=(',',':'))+'\n');print({k:v for k,v in summary.items()if k not in ('witnesses','direct_triple_conflict','direct_valid_but_non_effective')},flush=True)
if __name__=='__main__':main()
