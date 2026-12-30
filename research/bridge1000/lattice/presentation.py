"""Independent integer presentation of both gluing extensions."""
import json,sys
from pathlib import Path
import sympy as sp
from run import P,mat,arr,coords,cat,oracle,nontriv
def present(inp,g,bases):
 L,M=mat(inp['L']),mat(inp['M'])
 A,B,I,J,H,C=(mat(bases[k]) for k in ('A','B','I','J','H','C'))
 # Relations of the quotient of A/L ⊕ B/M by image of I/J.
 X,Y=coords(A,L),coords(B,M)
 p,q=coords(A,I),coords(B,I)
 R=cat(sp.diag(X,Y),p.col_join(-q))
 # The sum map from free A⊕B to H annihilates the glue relations.
 G=cat(coords(H,A),coords(H,B));Q=coords(H,cat(L,M))
 assert G*R==cat(Q,sp.zeros(H.cols,I.cols))
 # E embeds H into its saturation C, retaining all extension data.
 E=coords(C,H);Z=E*Q;assert C*Z==cat(L,M)
 answer,n1=oracle(R);outer,n2=oracle(Z);idx,n3=oracle(E)
 assert nontriv(answer)==nontriv(g['H_K']) and outer==g['C_K'] and idx==g['C_H']
 # Check that the primitive diagonal gluing map has rank equal to I,
 # with no hidden torsion from the kernel of the free sum map.
 D=p.col_join(-q);d,n4=oracle(D);assert d==[1]*I.cols
 diag,n5=oracle(coords(I,J));assert diag==g['I_J']
 return {'first_relation':arr(R),'sum_map':arr(G),'inner_relations':arr(Q),'outer_embedding':arr(E),'final_relations':arr(Z),'primitive_diagonal_kernel':arr(D),'presentation_smith':answer,'independent_minor_count':n1+n2+n3+n4+n5}
def main():
 rows=json.loads((P/'cases.json').read_text());count=0;bad=0
 for z in rows:
  try:
   w=present(z['input'],z['smith'],z['certificate_bases']);z['presentation']=w;count+=w['independent_minor_count']
   if 'paired_input' in z:
    v=present(z['paired_input'],z['paired_smith'],z['paired_certificate_bases']);z['paired_presentation']=v;count+=v['independent_minor_count']
  except Exception as e:z['status']='failed';z['presentation_error']=repr(e);bad+=1
  if z['id']%20==19:print('presentation',z['id'],count,bad,flush=True)
 assert not bad
 tmp=P/'cases.tmp';tmp.write_text(json.dumps(rows,indent=2));tmp.replace(P/'cases.json')
 receipt={'cases':len(rows),'statuses':{k:sum(z['status']==k for z in rows)for k in ('pass','refused','counterexample','failed')},'independent_original_minors':sum(z['independent_minor_count']for z in rows),'independent_presentation_minors':count,'unique_ids':len({z['id']for z in rows}),'unique_inputs':len({json.dumps(z['input'],sort_keys=True)for z in rows})}
 (P/'receipt.json').write_text(json.dumps(receipt,indent=2));print(receipt)
if __name__=='__main__':main()
