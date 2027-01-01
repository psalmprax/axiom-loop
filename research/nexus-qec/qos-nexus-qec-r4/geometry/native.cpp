#include <iostream>
#include <vector>
#include <cstdint>
using namespace std;
using U=uint32_t;
U mul(U a,U b,U poly,int m){U r=0;while(b){if(b&1)r^=a;b>>=1;a<<=1;if(a>>m)a^=poly;}return r;}
U power(U a,U n,U p,int m){U r=1;while(n){if(n&1)r=mul(r,a,p,m);n>>=1;a=mul(a,a,p,m);}return r;}
int main(){int n,t,m,k;U poly,alpha;if(!(cin>>n>>t>>m>>poly>>alpha>>k))return 2;vector<U> e(n);e[0]=1;for(int j=1;j<n;j++)e[j]=mul(e[j-1],alpha,poly,m);while(k--){int w;cin>>w;vector<int> pos(w);for(int&j:pos)cin>>j;vector<U>s(2*t);for(int i=1;i<=2*t;i++)for(int j:pos)s[i-1]^=e[(1LL*i*j)%n];int N=2*t,L=0,gap=1;U b=1;vector<U>C(N+1),B(N+1);C[0]=B[0]=1;for(int i=0;i<N;i++){U d=s[i];for(int j=1;j<=L;j++)d^=mul(C[j],s[i-j],poly,m);if(!d){gap++;continue;}auto T=C;U q=mul(d,power(b,(1u<<m)-2,poly,m),poly,m);for(int j=0;j+gap<=N;j++)C[j+gap]^=mul(q,B[j],poly,m);if(2*L<=i){L=i+1-L;B=T;b=d;gap=1;}else gap++;}if(L>t){cout<<"REFUSE\n";continue;}vector<int> err;for(int j=0;j<n;j++){U x=e[(n-j)%n],v=C[L];for(int i=L-1;i>=0;i--)v=mul(v,x,poly,m)^C[i];if(!v)err.push_back(j);}if((int)err.size()!=L){cout<<"REFUSE\n";continue;}cout<<L;for(int j:err)cout<<" "<<j;cout<<"\n";}}
