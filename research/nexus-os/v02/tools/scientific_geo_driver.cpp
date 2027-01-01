// Trusted host wrapper of existing GEO matrix.hpp (bounded unguarded CX block).
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>
#include <utility>
using namespace std;
using I=uint32_t;
using W=uint64_t;
static void require(bool b,const char* s){if(!b)throw invalid_argument(s);}
#include "matrix.hpp"
int main(){try{
 int n,k;if(!(cin>>n>>k)||n<1||n>4||k<1||k>192)throw invalid_argument("bounds");
 Gates g;for(int i=0;i<k;i++){int a,b;if(!(cin>>a>>b)||a<0||b<0||a>=n||b>=n||a==b)throw invalid_argument("wire");g.emplace_back(a,b);}
 string extra;if(cin>>extra)throw invalid_argument("trailing frame");
 auto best=choose(g,n);require(eval(n,best)==eval(n,g),"full basis mismatch");
 cout<<best.size()<<"\n";for(auto [a,b]:best)cout<<a<<" "<<b<<"\n";
}catch(const exception&e){cerr<<e.what()<<"\n";return 2;}return 0;}
