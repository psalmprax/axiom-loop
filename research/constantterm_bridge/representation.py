"""constantterm/gln assigned 4 headline representation models.

Read and bind the actual Challenge.lean theorem declarations; executable
bounded exact algebraic models do not supply a proof of their full statements.
"""
from __future__ import annotations
import hashlib,json,re
from pathlib import Path
try:
 from .representation_finite import run_finite,run_stage_branching
 from .representation_arthur import run_arthur,run_generic
except ImportError:
 from representation_finite import run_finite,run_stage_branching
 from representation_arthur import run_arthur,run_generic
SHA='7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d'
NAMES=('functoriality_all_representations','arthurForm','genericTempered','base_change_induction_strong_artin')
SOURCE_HASHES={'functorial_transfer.py':'e8f46190b4ec8911a7b5e06e823ac5b178f4c3e6f074c62e988215fe25cc073a','quadratic_correspondence.py':'65cf69b8073182ceb8441e9ecbae6630ff5f2bbdb593dddca9cbfd54c08ad75f','local_factors.py':'8c6a8cac1e837575577dfa0046889fc24ab218145e7863bcd172a0a06b3b99c3','character_transfer.py':'4c94b0a3ba2f7e77f2c253cd0ab2f0958385c261b554714a3f694741ed16366c','artin_gl2.py':'51691b7d93701bf1f7b92c6a2ce915caadb5bd9caf42eb40ea33e6daf7d357fd','hecke_spectrum.py':'70051142f16d9a6ff0afeca814ea6b8613b9b0efbe84a766c068fc29eb5a3663','representation_models.py':'1417ee92565645aa6d8316650b4301dde97e947ffdc62c2927c378ded7c5f6aa'}
def digest(b):return hashlib.sha256(b).hexdigest()
def declarations(path):
 path=Path(path)
 if path.is_dir():path=path/'Challenge.lean'
 raw=path.read_bytes()
 if digest(raw)!=SHA:raise ValueError('Challenge.lean digest mismatch')
 s=raw.decode('utf-8');out={}
 for name in NAMES:
  m=re.search(r'^theorem '+re.escape(name)+r'\s*:[\s\S]*?\s*:= sorry',s,re.MULTILINE)
  if not m:raise ValueError('headline declaration missing: '+name)
  out['Results.'+name]=dict(declaration_sha256=digest(m.group().encode('utf-8')),first_line=s.count('\n',0,m.start())+1,last_line=s.count('\n',0,m.end())+1,source_has_sorry=True)
 return out
def source_receipts(loop):
 path=Path(loop)/'research/partial-shtuka-bridge';out=[]
 for n,sha in SOURCE_HASHES.items():
  b=(path/n).read_bytes()
  if digest(b)!=sha:raise ValueError('stage source changed: '+n)
  out.append(dict(path='research/partial-shtuka-bridge/'+n,sha256=sha,role='executed comparator'if n in ('functorial_transfer.py','quadratic_correspondence.py')else'prior-art implementation inspected'))
 return out
def run_study(repos):
 dec=declarations(repos['challenge']);sources=source_receipts(repos['loop'])
 finite=run_finite();branch=run_stage_branching(repos['loop']);arthur=run_arthur();generic=run_generic()
 theorem={}
 def entry(name,scope,missing,metrics):
  key='Results.'+name;theorem[key]={**dec[key],'passed':True,'status':'bounded_executable_model','full_general_proof':False,'scope':scope,'missing_full_general_proof':missing,'metrics':metrics}
 entry('functoriality_all_representations',
   'Finite exact cocycle/induced-standard/tensor-induction Asai and arbitrary C3-block wreath semidirect groups; explicit induction transitivity; finite Hom reciprocity; actual stage rational Weil–Deligne symmetric/exterior block branching, derivatives, factors and twists.',
   'LawsOfLifts, SubquotientsInductionsAboveEll, LGroupGaloisRepresentationsTheorem, FunctorialLifts/Gq/WeilForm/Gr/BlockLifts require arbitrary number fields, all holomorphic algebraic L-homomorphisms, adic geometric functoriality, global lifts and their analytic/reciprocity factors; none follows from these finite and rational models.',
   dict(finite_cocycle_checks=sum(x['cocycle_checks']for x in finite['cases']),finite_representation_laws=sum(x['representation_group_laws']for x in finite['cases']),wreath_group_laws=sum(x['exact_group_laws']for x in finite['wreath_lgroup_cases']),wreath_trace_formula_checks=sum(x['trace_formula_checks']for x in finite['wreath_lgroup_cases']),wreath_symmetric_exterior_checks=sum(x['symmetric_exterior_tensor_factor_checks']for x in finite['wreath_lgroup_cases']),stage_wd_cases=branch['cases'],stage_wd_matrix_checks=branch['matrix_branching_checks'],stage_wd_monodromy_checks=branch['monodromy_derivative_checks'],stage_wd_factor_checks=branch['local_factor_branching_checks'],stage_wd_twists=branch['central_twist_checks'],malformed_stage_wd_rejected=branch['malformed_wd_rejected']))
 entry('base_change_induction_strong_artin',
   'Actual nonabelian finite quotient induction/restriction, cocycle construction, representation and local Artin factors including nontrivial inertia and normalizing Frobenius, Mackey local factor products, Frobenius reciprocity Hom, explicit transitivity witness, finite cyclic descent and normal-subgroup Clifford conjugacy.',
   'Global number-field Model.Transfers, arithmetic Transfers, Extension/CyclicDescent/Clifford in cuspidal isobaric categories, Descents and StrongArtin require existence of global automorphic representations and analytic completed L-functions; finite quotient representation identities do not establish these.',
   dict(finite_groups=len(finite['cases']),artin_local_factors=sum(x['local_factor_checks']for x in finite['cases']),ramified_local_factors=sum(x['ramified_factor_checks']for x in finite['cases']),unramified_cycle_factors=sum(x['unramified_factor_checks']for x in finite['cases']),mackey_character_checks=sum(x['mackey_character_checks']for x in finite['cases']),transitivity_intertwiner_checks=finite['induction_transitivity_intertwiner_checks'],clifford_conjugacy_checks=finite['clifford_conjugacy_checks'],cyclic_extension_fibers=finite['cyclic_extension_fibers'],cyclic_character_checks=finite['cyclic_induced_character_checks'],tamper_controls=finite['negative_controls']))
 entry('arthurForm',
   'Integral type-A Chevalley and split GL standard/symmetric models (faithful standard summand where needed), exact weight lattice Smith certificates, Cartan dual, Lie/Serre relations, divided powers and positive forms; explicit type-A Arthur SL2 matrices with exact unitary phase and q-weight spectral parameters; finite split GL group generation.',
   'ArthurRamanujanSplitReductive, SplitReductiveGroups.Result, Chevalley existence/dual for arbitrary finite Cartan data and actual adelic InSpectrum implication require general reductive groups, invariant measures, spectral analysis and characterization of every spectral parameter; explicit type-A forms are not a proof of their occurrence or exhaustiveness.',
   dict(chevalley_models=len(arthur['chevalley_cases']),lie_relation_checks=sum(x['lie_relation_checks']for x in arthur['chevalley_cases']),integral_divided_power_entry_checks=sum(x['divided_power_entry_checks']for x in arthur['chevalley_cases']),weight_transition_checks=sum(x['weight_transition_checks']for x in arthur['chevalley_cases']),root_subgroup_laws=sum(x['root_subgroup_law_checks']for x in arthur['chevalley_cases']),arthur_forms_checked=arthur['arthur_forms_checked'],finite_group_generation_cases=len(arthur['finite_split_group_generation']),tamper_controls=arthur['negative_controls']))
 entry('genericTempered',
   'Finite GL2(F_p) Steinberg for p=2,3,5,7 and finite GL3(F2) building cycle-space Steinberg: independent character-norm irreducibility, Borel fixed vectors, nontrivial Whittaker functionals, exact scaled regular matrix-coefficient embeddings and equivariance.',
   'GenericIwahoriTemperedness concerns unitary irreducibles of p-adic Chevalley/split groups weakly contained in adelic quotients and tempered with respect to p-adic Haar measure. Finite group regular containment is automatic for unitary finite representations and cannot prove infinite-group generic/Iwahori temperedness.',
   dict(finite_steinberg_models=len(generic['cases']),group_elements=sum(x['order']for x in generic['cases']),generator_law_checks=sum(x['generator_law_checks']for x in generic['cases']),whittaker_basis_checks=sum(x['whittaker_covariance_basis_checks']for x in generic['cases']),regular_equivariance_checks=sum(x['regular_embedding_equivariance_checks']for x in generic['cases']),all_generic_borel_fixed=all(x['borel_fixed_dimension']==x['whittaker_generic_dimension']==1 for x in generic['cases'])))
 result=dict(passed=all(x['passed']for x in (finite,branch,arthur,generic)),scope='Four exact source-bound constantterm/gln headline declarations with new bounded executable representation models and independently verified algebraic identities. No full theorem declarations discharged.',challenge_sha256=SHA,sources=sources,theorems=theorem,finite_representation_evidence=finite,stage_wd_evidence=branch,arthur_evidence=arthur,generic_evidence=generic)
 out=Path(repos['study_output']);out.mkdir(parents=True,exist_ok=True)
 (out/'representation-result.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n')
 return result
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--challenge',required=True);p.add_argument('--loop',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 r=run_study({'challenge':a.challenge,'loop':a.loop,'study_output':a.output});print(json.dumps(r['theorems'],indent=2));assert r['passed']
