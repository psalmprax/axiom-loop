#include <array>
#include <vector>
#include <iostream>
#include <fstream>
#include <algorithm>
#include <cstdint>
using namespace std;using T=array<int,3>;using S=vector<T>;
uint64_t rng=4543217;uint64_t rnd(){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
int mul8(int a,int b){int z=0;while(b){if(b&1)z^=a;b>>=1;a<<=1;if(a&8)a^=11;}return z;}
int mul6(int a,int b){return mul8(a&7,b&7)|(mul8(a>>3,b>>3)<<3);}
void reduce(S&v){bool repeat=true;while(repeat){repeat=false;for(int i=0;i<int(v.size());i++)if(!v[i][0]||!v[i][1]||!v[i][2]){v[i]=v.back();v.pop_back();i--;repeat=true;}for(int i=0;i<int(v.size())&&!repeat;i++)for(int j=i+1;j<int(v.size())&&!repeat;j++){int n=0,k0=-1;for(int k=0;k<3;k++)if(v[i][k]==v[j][k])n++;else k0=k;if(n>=2){if(n==2)v[i][k0]^=v[j][k0];else v[i][0]=0;v[j]=v.back();v.pop_back();repeat=true;}}}}
bool valid(S&s){for(int i=0;i<6;i++)for(int j=0;j<6;j++){int z=0;for(auto u:s)if(u[0]>>i&1&&u[1]>>j&1)z^=u[2];if(z!=mul6(1<<i,1<<j))return false;}return true;}
int main(int argc,char**argv){if(argc!=5)return 2;ifstream f(argv[1]);ofstream o(argv[2]);S seed;T u;while(f>>u[0]>>u[1]>>u[2])seed.push_back(u);if(seed.size()!=12||!valid(seed))abort();int cap=atoi(argv[3]),trials=atoi(argv[4]);int best=12;uint64_t attempts=0,accepted=0,flips=0,plus=0,up=0,down=0;for(int trial=0;trial<trials;trial++){S s=seed;for(int step=0;step<2000;step++){int n=s.size();int i=rnd()%n,j=rnd()%(n-1);if(j>=i)j++;int k=rnd()%3,l=(k+(rnd()%2+1))%3,m=3-k-l;S t=s;attempts++;if(s[i][k]==s[j][k]){t[i][l]^=t[j][l];t[j][m]^=t[i][m];flips++;}else if(n<cap){T a=s[i],b=s[j];t[i][k]^=b[k];T c=a;c[k]=b[k];c[l]^=b[l];t[j][m]^=a[m];t.push_back(c);plus++;}else continue;reduce(t);if(int(t.size())>cap||t==s)continue;accepted++;up+=t.size()>s.size();down+=t.size()<s.size();s=move(t);if(s.size()<best){best=s.size();if(!valid(s))abort();o<<best<<"\n";for(auto t:s)o<<t[0]<<" "<<t[1]<<" "<<t[2]<<"\n";o.flush();cout<<"best "<<best<<" trial "<<trial<<" step "<<step<<" attempts "<<attempts<<"\n";return 0;}}if(trial%1000==0)cerr<<trial<<" "<<attempts<<" "<<accepted<<endl;}cout<<"best "<<best<<" trials "<<trials<<" attempts "<<attempts<<" accepted "<<accepted<<" flip_proposals "<<flips<<" plus_proposals "<<plus<<" up "<<up<<" down "<<down<<"\n";}
