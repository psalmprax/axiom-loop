#include <bits/stdc++.h>
using namespace std;using U=unsigned __int128;using I=__int128_t;
struct Hash{size_t operator()(U k)const{uint64_t x=k,y=k>>64;x^=y+0x9e3779b97f4a7c15ull+(x<<6)+(x>>2);x^=x>>30;x*=0xbf58476d1ce4e5b9ull;x^=x>>27;x*=0x94d049bb133111ebull;return x^(x>>31);}};
using Poly=unordered_map<U,I,Hash>;
unsigned pop(U k){return __builtin_popcountll((uint64_t)k)+__builtin_popcountll((uint64_t)(k>>64));}
I get(const Poly&p,U k){auto it=p.find(k);return it==p.end()?0:it->second;}
Poly product(const Poly&a,const Poly&b){Poly r;for(auto [x,v]:a)for(auto [y,w]:b)r[x^y]+=v*w;return r;}
void add(Poly&a,const Poly&b,I sign=1){for(auto [x,v]:b)a[x]+=sign*v;}
string str(I x){if(!x)return "0";bool neg=x<0;if(neg)x=-x;string s;while(x){s.push_back('0'+x%10);x/=10;}if(neg)s+='-';reverse(s.begin(),s.end());return s;}
U readkey(){uint64_t a,b;cin>>a>>b;return U(a)|(U(b)<<64);}
int main(){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 int N,L,Q;long long D;cin>>N>>L>>Q>>D;if(N<1||N>126||D<=0||L<1||Q<1)return 2;
 Poly A,B,C;I sum=0,square=0,cubic=0;
 for(int i=0;i<L;i++){int k;cin>>k;Poly f;I mass=0;for(int j=0;j<k;j++){U key=readkey();long long w;cin>>w;if(w<1||key>>(N+1))return 3;f[key]+=w;mass+=w;}
 auto f2=product(f,f);auto f3=product(f2,f);add(A,f);add(B,f2);add(C,f3);sum+=mass;square+=mass*mass;cubic+=mass*mass*mass;}
 Poly E2=product(A,A);add(E2,B,-1);I check=0;for(auto &[k,v]:E2){if(v<0||v%2)return 4;v/=2;check+=v;}
 if(check!=(sum*sum-square)/2)return 5;
 Poly P=E2;add(P,B,-1);I d=D;U logical=U(1)<<N;
 unsigned maxpop=0;for(auto [k,v]:A)maxpop=max(maxpop,pop(k));
 cerr<<"A "<<A.size()<<" E2 "<<E2.size()<<" C "<<C.size()<<" locations "<<L<<" total "<<str(sum)<<" E2sum "<<str(check)<<" E3sum "<<str((sum*sum*sum-3*sum*square+2*cubic)/6)<<"\n";
 for(int i=0;i<Q;i++){U key=readkey();if(key>>N)return 6;I m2[2],m3[2];for(int l=0;l<2;l++){U q=key|(l?logical:0);I e3=0;if(pop(q)<=3*maxpop){e3=get(C,q);for(auto [a,v]:A)e3+=v*get(P,q^a);}if(e3<0||e3%3)return 7;e3/=3;
 m2[l]=(q==0?d*d:0)+d*get(A,q)+get(E2,q);m3[l]=d*m2[l]+e3;}
 cout<<str(m2[0])<<" "<<str(m2[1])<<" "<<str(m3[0])<<" "<<str(m3[1])<<"\n";}
}
