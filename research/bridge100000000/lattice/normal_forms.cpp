#include <bits/stdc++.h>
using namespace std;using I=long long;
struct E{I g,x,y;};E eg(I a,I b){I x=1,y=0,u=0,v=1;while(b){I q=a/b,r=a%b;a=b;b=r;I z=x-q*u;x=u;u=z;z=y-q*v;y=v;v=z;}return a<0?E{-a,-x,-y}:E{a,x,y};}
I dot(I A,I B,I C,I x,I y,I v,I w){return 2*A*x*v+B*(x*w+y*v)+2*C*y*w;}
int main(int argc,char**argv){
 string root=argc>1?argv[1]:".";
 I cnt=0,squares=0,non=0,sat=0,met=0,partial=0;
 ofstream wit(root+"/normal-form-witnesses.jsonl");
 bool sgot=false,ngot=false;
 for(I A=-30;A<=30;A++)for(I C=-30;C<=30;C++)for(I B=-80;B<=80;B++){
  I D=B*B-4*A*C;if(D<=0)continue;cnt++;
  // Independent factor-valuation and integer square-root criteria.
  I q=D;bool evenval=true;
  for(I p=2;p*p<=q;p++)if(q%p==0){int e=0;while(q%p==0){q/=p;e++;}if(e%2)evenval=false;}
  if(q>1)evenval=false;
  I m=0;while((m+1)*(m+1)<=D)m++;
  assert((m*m==D)==evenval);
  if(!evenval){
   non++;
   if(!ngot){ngot=true;wit<<"{\"A\":"<<A<<",\"B\":"<<B<<",\"C\":"<<C<<",\"abs_det\":"<<D<<",\"metabolic\":false,\"reason\":\"nonsquare determinant obstructs unimodular integral overlattice\"}\n";}
   continue;
  }
  squares++;
  I x,y;if(A==0){x=1;y=0;}else{x=-B+m;y=2*A;I g=gcd(abs(x),abs(y));assert(g);x/=g;y/=g;}
  assert(gcd(abs(x),abs(y))==1&&dot(A,B,C,x,y,x,y)==0);
  E e=eg(x,y);assert(e.g==1);I v=-e.y,w=e.x;assert(x*w-y*v==1);
  I b=dot(A,B,C,x,y,v,w);assert(abs(b)==m);
  if(b<0){v=-v;w=-w;b=-b;}
  I tv=dot(A,B,C,v,w,v,w);assert(tv%2==0);
  I t=tv/2,k=-((t%m+m)%m-t)/m; // t + k*m -> canonical residue (correct sign below)
  k=((t%m+m)%m-t)/m;v+=k*x;w+=k*y;
  t+=k*m;assert(0<=t&&t<m);
  assert(abs(x*w-y*v)==1);assert(dot(A,B,C,x,y,x,y)==0&&dot(A,B,C,x,y,v,w)==m&&dot(A,B,C,v,w,v,w)==2*t);
  sat++;
  // Explicit hyperbolic basis e=u/m and f=v-t*u/m:
  // integer numerator columns [u,mv-tu], denominator m.
  I fx=m*v-t*x,fy=m*w-t*y;
  assert(dot(A,B,C,x,y,x,y)==0&&dot(A,B,C,x,y,fx,fy)==m*m&&dot(A,B,C,fx,fy,fx,fy)==0);
  assert(abs(x*fy-y*fx)==m);
  // Gram in this rational basis is exactly U, index of extension m.
  met++;
  if(!sgot){sgot=true;wit<<"{\"A\":"<<A<<",\"B\":"<<B<<",\"C\":"<<C<<",\"abs_det\":"<<D<<",\"m\":"<<m<<",\"t\":"<<t<<",\"primitive_u\":["<<x<<","<<y<<"],\"v\":["<<v<<","<<w<<"],\"hyperbolic_numerators\":["<<x<<","<<fx<<","<<y<<","<<fy<<"],\"denominator\":"<<m<<"}\n";}
 }
 ofstream r(root+"/normal-form-receipt.json");r<<"{\"supplemental_not_in_case_count\":"<<cnt<<",\"square_determinant\":"<<squares<<",\"nonsquare_obstruction\":"<<non<<",\"primitive_null_normal_forms\":"<<sat<<",\"explicit_hyperbolic_unimodular_overlattices\":"<<met<<",\"failures\":0}\n";
 cout<<cnt<<" extra forms square "<<squares<<" nonsquare "<<non<<'\n';
}
