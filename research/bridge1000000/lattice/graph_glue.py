"""Supplemental primitive orthogonal graph gluing controls (not counted cases)."""
import json,math,time
from pathlib import Path
from discriminant import *
P=Path(__file__).parent
def run():
 t=__import__('time').monotonic();n=ok=bad=even_ok=even_bad=unimod=unimod_even=0;rows=[]
 for m in range(2,31):
  for k in range(1,m):
   if gcd(k,m)!=1:continue
   for x,y in ((1,1),(1,2),(2,3),(3,5),(2,2),(5,7)):
    a=m*x;b=m*y;G=[[a,0],[0,b]];A=[[a//m],[k*b//m]]
    # Primitive graph of isomorphic order-m subgroups; no nonzero pure summand.
    d=a*b;V=mv(adj(G),[A[0][0],A[1][0]])
    H=closure([V],d,2)
    assert len(H)==m and all((z[0]==0)==(z[1]==0)for z in H)
    for even in (False,True):
     n+=1;valid=(a+k*k*b)%(m*m)==0 and (not even or (a%2==0 and b%2==0 and (a+k*k*b)%(2*m*m)==0))
     try:r=reconstruct({'G':G,'labels':A,'even':even})
     except Refused:
      assert not valid;bad+=1;even_bad+=even;continue
     assert valid and r['h']==m and r['disc_order']==a*b//(m*m)
     ok+=1;even_ok+=even
     if r['disc_order']==1:
      unimod+=1;unimod_even+=even
      if len(rows)<12:rows.append({'a':a,'b':b,'m':m,'k':k,'even':even,'new_gram':r['gram']})
 assert unimod_even==0
 out={'supplemental_checks_not_in_case_count':n,'accepted':ok,'refused':bad,'even_accepted':even_ok,'even_refused':even_bad,'positive_integral_unimodular':unimod,'positive_even_unimodular_rank2':unimod_even,'primitive_intersections_checked_each':n//2,'examples':rows,'seconds':__import__('time').monotonic()-t}
 (P/'graph-glue-receipt.json').write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items()if k!='examples'})
if __name__=='__main__':run()
