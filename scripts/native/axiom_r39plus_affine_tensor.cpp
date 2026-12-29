// Bounded exact CCX tensor extraction in purely affine/CCX intervals.
#define main archived_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <bitset>
using B=bitset<129>;using N=bitset<512>;
struct Term{B a,b,w;};
struct Rec{I pos;Event e;};
int main(int argc,char**argv){try{
 require(argc==3||argc==4,"source output [max-block]");size_t cap=argc==4?stoul(argv[3]):20000;require(cap>0&&cap<=20000,"cap");Source s(argv[1]);ofstream out(argv[2]);vector<Rec> block;W blocks=0,eligible=0,nonlinear=0,large=0,rank_terms=0,match=0,saved=0,shared_factor=0,dependent_factor=0,shared_output=0,quadratic_saving=0;int ncc=0;
 auto finish=[&](){if(ncc>=2){blocks++;if(block.size()>20000||ncc>512){large++;goto done;}
  vector<int>ids;for(auto&r:block)for(int j=0;j<r.e.k;j++)ids.push_back(r.e.q[j]);sort(ids.begin(),ids.end());ids.erase(unique(ids.begin(),ids.end()),ids.end());if(ids.size()>128){large++;goto done;}
  {int d=ids.size();auto idx=[&](int w){return int(lower_bound(ids.begin(),ids.end(),w)-ids.begin());};vector<B>rows(d);vector<N>nl(d);for(int i=0;i<d;i++)rows[i].set(i);vector<Term>terms;bool ok=true;
   for(auto&r:block){auto e=r.e;int a=idx(e.q[0]),b=e.k>1?idx(e.q[1]):-1,c=e.k>2?idx(e.q[2]):-1;
    if(e.base==17)rows[a].flip(d);else if(e.base==33){rows[b]^=rows[a];nl[b]^=nl[a];}else if(e.base==34){swap(rows[a],rows[b]);swap(nl[a],nl[b]);}else if(e.base==49){if(nl[a].any()||nl[b].any()){ok=false;break;}terms.push_back({rows[a],rows[b],{}});nl[c].flip(terms.size()-1);}else throw runtime_error("invalid block");
   }
   if(!ok){nonlinear++;goto done;}eligible++;rank_terms+=terms.size();for(int i=0;i<d;i++)for(size_t k=0;k<terms.size();k++)if(nl[i][k])terms[k].w.set(i);
   // Exact rank-preserving two-factor merges. Allow a/b permutation since Boolean multiplication commutes.
   auto orig=terms.size();bool changed=true;while(changed){changed=false;for(size_t i=0;i<terms.size()&&!changed;i++)for(size_t j=i+1;j<terms.size();j++){
    auto t=terms[i],u=terms[j];if(t.a==u.b||t.b==u.a)swap(u.a,u.b);
    if(t.a==u.a&&t.b==u.b)t.w^=u.w;else if(t.a==u.a&&t.w==u.w)t.b^=u.b;else if(t.b==u.b&&t.w==u.w)t.a^=u.a;else continue;
    terms[i]=t;terms.erase(terms.begin()+j);if(t.a.none()||t.b.none()||t.w.none())terms.erase(terms.begin()+i);changed=true;break;
   }}
   // Matrix rank for all common-factor groups, and polar-rank diagnostic
   // for common-output quadratic forms.
   vector<bool> seenfactor(terms.size());
   for(size_t k=0;k<terms.size();k++)for(B a:{terms[k].a,terms[k].b}){
     bool first=true;for(size_t j=0;j<k;j++)if(terms[j].a==a||terms[j].b==a)first=false;if(!first)continue;
     vector<B>other;for(auto&t:terms)if(t.a==a||t.b==a)other.push_back(t.a==a?t.b:t.a);
     if(other.size()<2)continue;shared_factor++;
     vector<B>basis(d+1);size_t rank=0;for(auto x:other)for(int j=d;j>=0;j--)if(x[j]){if(basis[j].any())x^=basis[j];else{basis[j]=x;rank++;break;}}
     if(rank<other.size())dependent_factor+=other.size()-rank;
   }
   for(size_t k=0;k<terms.size();k++){
     bool first=true;for(size_t j=0;j<k;j++)if(terms[j].w==terms[k].w)first=false;if(!first)continue;
     vector<B>polar(d);size_t n=0;for(auto&t:terms)if(t.w==terms[k].w){n++;for(int j=0;j<d;j++){if(t.a[j])polar[j]^=t.b;if(t.b[j])polar[j]^=t.a;}}
     if(n<2)continue;shared_output++;size_t rank=0;vector<B>basis(d);for(auto x:polar){x.reset(d);for(int j=d-1;j>=0;j--)if(x[j]){if(basis[j].any())x^=basis[j];else{basis[j]=x;rank++;break;}}}require(rank%2==0,"polar parity");if(rank/2<n)quadratic_saving+=n-rank/2;
   }
   if(terms.size()==orig)goto done;
   // Compute inverse affine map: reverse linear gates on formal output variables.
   vector<B>inv(d);for(int i=0;i<d;i++)inv[i].set(i);for(auto it=block.rbegin();it!=block.rend();it++){auto e=it->e;int a=idx(e.q[0]),b=e.k>1?idx(e.q[1]):-1;if(e.base==17)inv[a].flip(d);else if(e.base==33)inv[b]^=inv[a];else if(e.base==34)swap(inv[a],inv[b]);}
   auto convert=[&](B x){B y;if(x[d])y.set(d);for(int j=0;j<d;j++)if(x[j])y^=inv[j];return y;};
   for(auto&t:terms){t.a=convert(t.a);t.b=convert(t.b);if(t.a[d]||t.b[d]||(t.a&t.w).count()%2||(t.b&t.w).count()%2){ok=false;break;}}
   // Each transformed control must annihilate *every* nonlinear output direction.
   if(ok)for(auto&t:terms)for(auto&u:terms)if((t.a&u.w).count()%2||(t.b&u.w).count()%2)ok=false;
   if(!ok)goto done;
   // Require disjoint pivots: output fanout conjugation must leave controls unchanged.
   // Full local lowering and independent verification can be performed on the certificate.
   match++;saved+=orig-terms.size();out<<block.front().pos<<" "<<block.back().pos<<" "<<orig<<" "<<terms.size()<<" "<<d;for(auto i:ids)out<<" "<<i;out<<"\n";for(auto&t:terms)out<<t.a<<" "<<t.b<<" "<<t.w<<"\n";
  }
 }
 done:block.clear();ncc=0;};
 for(I i=0;i<s.ops;i++){auto e=s.next(i);if(e.op==17||e.op==33||e.op==34||e.op==49){if(block.size()==cap)finish();block.push_back({i,e});ncc+=e.op==49;}else finish();}
 finish();s.finish();cerr<<"cap="<<cap<<" blocks="<<blocks<<" eligible="<<eligible<<" nonlinear="<<nonlinear<<" large="<<large<<" rank_terms="<<rank_terms<<" matches="<<match<<" saved="<<saved<<" shared_factor_groups="<<shared_factor<<" dependent_factor_bound="<<dependent_factor<<" shared_output_groups="<<shared_output<<" quadratic_saving_bound="<<quadratic_saving<<"\n";
}catch(exception&e){cerr<<e.what()<<"\n";return 1;}}
