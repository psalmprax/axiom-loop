"""Supplementary direct graph holonomy controls, not additional numbered cases."""
from groupoid import *
F=getfield(2,2);n=2;I=(eye(n),0);J=(unipotent(n),0);S=(eye(n),1);tree=[(0,1),(1,2),(2,3),(0,4)];face=[(0,1,4)];P=[I]*5
out={}
for label,extra in [('trivial',[(0,3,I),(1,4,I)]),('linear_hole',[(0,3,J),(1,4,I)]),('scalar_only',[(0,3,S),(1,4,I)]),('mixed_kernel',[(0,3,S),(1,4,I),(0,2,J)])]:
 E=make_edges(F,n,tree,extra,P);c,o,_=check(F,[n]*5,E,face);assert c['valid_groupoid_data'];out[label]={'input':{**F.meta(),'ranks':[n]*5,'edges':E,'faces':face},'criterion':c,'independent':o}
assert out['trivial']['criterion']['effective_full_gluing']
assert out['scalar_only']['criterion']['effective_full_gluing'] and out['scalar_only']['criterion']['scalar_equalizer_Fp_dimension']==1
assert not out['linear_hole']['criterion']['effective_full_gluing'] and out['linear_hole']['criterion']['components'][0]['kernel_invariant_K_dimension']==1
assert not out['mixed_kernel']['criterion']['effective_full_gluing'] and out['mixed_kernel']['criterion']['components'][0]['kernel_invariant_K_dimension']==1
# One filled triangle invalid locally, same pairwise isos.
E=make_edges(F,n,[(0,1),(1,2)],[(0,2,J)],[I]*3);c,o,_=check(F,[n]*3,E,[(0,1,2)]);assert c['invertible']and c['inverse_compatible']and not c['triangle_cocycles'];out['filled_triangle_defect']={'criterion':c,'independent':o}
(R/'controls.json').write_text(json.dumps(out,indent=2)+'\n');print({k:(v['criterion'].get('scalar_equalizer_Fp_dimension'),v['criterion'].get('global_section_Fp_dimension'),v['criterion'].get('effective_full_gluing'))for k,v in out.items()},flush=True)
