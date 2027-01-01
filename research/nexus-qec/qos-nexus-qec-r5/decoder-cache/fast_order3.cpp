#include <bits/stdc++.h>
using namespace std;using U=unsigned __int128;using I=__int128_t;
struct Hash{size_t operator()(U k)const{uint64_t x=k,y=k>>64;x^=y+0x9e3779b97f4a7c15ull+(x<<6)+(x>>2);x^=x>>30;x*=0xbf58476d1ce4e5b9ull;x^=x>>27;x*=0x94d049bb133111ebull;return x^(x>>31);}};
using Poly=unordered_map<U,I,Hash>;using List=vector<pair<U,I>>;
I get(const Poly&p,U k){auto it=p.find(k);return it==p.end()?0:it->second;}
Poly product(const Poly&a,const Poly&b){Poly r;for(auto [x,v]:a)for(auto [y,w]:b)r[x^y]+=v*w;return r;}
Poly list_square(const List&a){Poly r;for(auto[x,v]:a)for(auto[y,w]:a)r[x^y]+=v*w;return r;}
void add(Poly&a,const Poly&b,I sign=1){for(auto [x,v]:b)a[x]+=sign*v;}
string str(I x){if(!x)return "0";bool neg=x<0;if(neg)x=-x;string s;while(x){s.push_back('0'+x%10);x/=10;}if(neg)s+='-';reverse(s.begin(),s.end());return s;}
U readkey(){uint64_t a,b;cin>>a>>b;return U(a)|(U(b)<<64);}
unsigned pop(U k){return __builtin_popcountll((uint64_t)k)+__builtin_popcountll((uint64_t)(k>>64));}
int main(){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 int N,L,Q;long long D;cin>>N>>L>>Q>>D;if(N<1||N>126||D<=0||L<1||Q<1)return 2;
 Poly A,B,C;I sum=0,square=0,cubic=0;
 for(int i=0;i<L;i++){int k;cin>>k;Poly f;I mass=0;for(int j=0;j<k;j++){U key=readkey();long long w;cin>>w;if(w<1||key>>(N+1))return 3;f[key]+=w;mass+=w;}
 auto f2=product(f,f);auto f3=product(f2,f);add(A,f);add(B,f2);add(C,f3);sum+=mass;square+=mass*mass;cubic+=mass*mass*mass;}
 Poly A2=product(A,A);I check=0;for(auto[k,v]:A2){I delta=v-get(B,k);if(delta<0||delta%2)return 4;check+=delta/2;}
 if(check!=(sum*sum-square)/2)return 5;
 vector<List>AL(N+1),BL(N+1);vector<Poly>AS(N+1);unsigned maxpop=0;
 for(auto [k,v]:A){maxpop=max(maxpop,pop(k));for(int i=0;i<=N;i++)if(k>>i&1)AL[i].push_back({k,v});}
 for(auto [k,v]:B)for(int i=0;i<=N;i++)if(k>>i&1)BL[i].push_back({k,v});
 for(int i=0;i<=N;i++)AS[i]=list_square(AL[i]);
 U logical=U(1)<<N;I d=D;unsigned long long lookups=0,queries=0,ordinary_lookups=0,zero_skips=0;
 for(int i=0;i<Q;i++){U key=readkey();if(key>>N)return 6;I m2[2],m3[2];for(int l=0;l<2;l++){
 U q=key|(l?logical:0);I e3=0;
 if(pop(q)<=3*maxpop){
  ordinary_lookups+=A.size();queries++;
  if(!q){I aaa=0,ab=0;for(auto [a,v]:A){aaa+=v*get(A2,q^a);ab+=v*get(B,q^a);lookups+=2;}e3=aaa-3*ab+2*get(C,q);}
  else{
   int bit=-1;size_t best=SIZE_MAX;
   for(int j=0;j<=N;j++)if(q>>j&1){size_t cost=3*AL[j].size()+BL[j].size();if(cost<best){best=cost;bit=j;}}
   I aaa=0,ab=0;
   for(auto[a,v]:AL[bit]){aaa+=v*(3*get(A2,q^a)-2*get(AS[bit],q^a));ab+=v*get(B,q^a);lookups+=3;}
   for(auto[b,v]:BL[bit]){ab+=v*get(A,q^b);lookups++;}
   e3=aaa-3*ab+2*get(C,q);
  }
  if(e3<0||e3%6)return 7;e3/=6;
 }else zero_skips++;
 I e2=get(A2,q)-get(B,q);if(e2<0||e2%2)return 8;
 m2[l]=(q==0?d*d:0)+d*get(A,q)+e2/2;m3[l]=d*m2[l]+e3;}
 cout<<str(m2[0])<<" "<<str(m2[1])<<" "<<str(m3[0])<<" "<<str(m3[1])<<"\n";}
 cerr<<"A "<<A.size()<<" A2 "<<A2.size()<<" order3_queries "<<queries<<" zero_skips "<<zero_skips<<" sparse_probe_lookups "<<lookups<<" old_signature_iterations "<<ordinary_lookups<<"\n";
}
