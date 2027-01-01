#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <random>
#include <string>
#include <vector>
using U=uint32_t;using W=uint64_t;using Q=unsigned __int128;
struct Entry{U syndrome,packed;};
struct Code{U n,k,t;std::vector<U>cols;std::vector<Q>X,Z;std::vector<Entry>table;};
U get32(std::ifstream&f){U x;f.read((char*)&x,4);assert(f);return x;}
W choose(U n,U k){W c=1;for(U i=1;i<=k;i++)c=c*(n-i+1)/i;return c;}
W count(U n,U t){W s=0;for(U i=0;i<=t;i++)s+=choose(n,i);return s;}
void gen(const std::vector<U>&cols,std::vector<Entry>&v,U start,U left,U s,U packed,U depth){
 v.push_back({s,packed});
 if(!left)return;
 for(U i=start;i<cols.size();i++)gen(cols,v,i+1,left-1,s^cols[i],packed|((i+1)<<(7*depth)),depth+1);
}
const Entry* lookup(const std::vector<Entry>&v,U s){auto it=std::lower_bound(v.begin(),v.end(),s,[](const Entry&a,U b){return a.syndrome<b;});return it==v.end()||it->syndrome!=s?nullptr:&*it;}
Q unpack(U p,U n,U* weight=nullptr){
 Q x=0;U w=0;
 while(p){U j=p&127;p>>=7;assert(j>=1&&j<=n&&!(x&(Q(1)<<(j-1))));x|=Q(1)<<(j-1);w++;}
 if(weight)*weight=w;return x;
}
U syndrome(Q x,const std::vector<U>&cols){U s=0;for(U i=0;i<cols.size();i++)if((x>>i)&1)s^=cols[i];return s;}
W pop(Q x){return __builtin_popcountll(W(x))+__builtin_popcountll(W(x>>64));}
int build(const std::string&input,const std::string&output){
 std::ifstream f(input);U n,t;f>>n>>t;assert(n<=127&&t<=4&&t>=1);std::vector<U>cols(n);for(auto&x:cols)f>>x;assert(f);std::vector<Entry>v;v.reserve(count(n,t));
 auto t0=std::chrono::steady_clock::now();gen(cols,v,0,t,0,0,0);assert(v.size()==count(n,t));
 std::sort(v.begin(),v.end(),[](auto a,auto b){return a.syndrome<b.syndrome;});
 W h=1469598103934665603ull,dups=0;std::vector<W>hist(t+1);
 for(W i=0;i<v.size();i++){if(i&&v[i].syndrome==v[i-1].syndrome)dups++;U w=0;Q x=unpack(v[i].packed,n,&w);assert(w<=t&&syndrome(x,cols)==v[i].syndrome);hist[w]++;h=(h^v[i].syndrome)*1099511628211ull;h=(h^v[i].packed)*1099511628211ull;}
 if(dups){std::cout<<"{\"passed\":false,\"duplicates\":"<<dups<<",\"entries\":"<<v.size()<<"}\n";return 2;}
 for(U i=0;i<=t;i++)assert(hist[i]==choose(n,i));
 // Exact table uniqueness proves no nonzero kernel support <=2t.
 // Find a concrete distance-(2t+1) kernel candidate by complementary lookup.
 std::mt19937_64 rng(20270101+n*100+t);Q witness=0;W attempts=0;
 for(;attempts<1000000;attempts++){Q x=0;while(pop(x)<t+1)x|=Q(1)<<(rng()%n);auto p=lookup(v,syndrome(x,cols));if(!p)continue;U w=0;Q y=unpack(p->packed,n,&w);if(w==t&&!(x&y)){witness=x|y;break;}}
 assert(witness&&pop(witness)==2*t+1&&syndrome(witness,cols)==0);
 std::ofstream out(output,std::ios::binary);U sz=v.size();out.write((char*)&n,4);out.write((char*)&t,4);out.write((char*)&sz,4);out.write((char*)v.data(),v.size()*sizeof(Entry));assert(out);out.close();
 W elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-t0).count();
 std::cout<<"{\"passed\":true,\"n\":"<<n<<",\"t\":"<<t<<",\"entries\":"<<v.size()<<",\"duplicate_syndromes\":0,\"all_packed_syndromes_replayed\":"<<v.size()<<",\"distance_lower_bound\":"<<2*t+1<<",\"witness_search_attempts\":"<<attempts+1<<",\"witness_indices_zero_based\":[";
 bool first=true;for(U i=0;i<n;i++)if((witness>>i)&1){std::cout<<(first?"":",")<<i;first=false;}std::cout<<"],\"weight_histogram\":[";for(U i=0;i<=t;i++)std::cout<<(i?",":"")<<hist[i];std::cout<<"],\"fnv64\":"<<h<<",\"table_bytes\":"<<12+sizeof(Entry)*v.size()<<",\"elapsed_ns\":"<<elapsed<<"}\n";return 0;
}
Code load(const std::string&dir,U n,U t){
 std::string tag="n"+std::to_string(n)+"-t"+std::to_string(t);Code c;c.n=n;c.t=t;
 std::ifstream f(dir+"/"+tag+"-decoder.txt");U nn,tt;f>>nn>>c.k>>tt;assert(nn==n&&tt==t);c.cols.resize(n);for(auto&x:c.cols)f>>x;
 c.X.resize(c.k);c.Z.resize(c.k);for(auto&x:c.X){W lo,hi;f>>lo>>hi;x=Q(lo)|(Q(hi)<<64);}for(auto&x:c.Z){W lo,hi;f>>lo>>hi;x=Q(lo)|(Q(hi)<<64);}assert(f);
 std::ifstream b(dir+"/"+tag+"-table.bin",std::ios::binary);assert(get32(b)==n&&get32(b)==t);U cnt=get32(b);assert(cnt==count(n,t));c.table.resize(cnt);b.read((char*)c.table.data(),cnt*sizeof(Entry));assert(b&&b.peek()==EOF);return c;
}
struct LevelStats{W decoded=0,nonzero=0,miss=0,logical_errors=0,output_bits=0;};
std::vector<uint8_t> decode(const Code&c,const std::vector<uint8_t>&in,W kp,bool xbasis,LevelStats&st){
 assert(in.size()%(c.n*kp)==0);W groups=in.size()/(c.n*kp),ko=kp*c.k;std::vector<uint8_t>out(groups*ko);auto&obs=xbasis?c.X:c.Z;
 for(W g=0;g<groups;g++){auto a=in.data()+g*c.n*kp;auto z=out.data()+g*ko;
  for(W j=0;j<kp;j++){
   st.decoded++;Q x=0;U s=0;
   for(U i=0;i<c.n;i++)if(a[W(i)*kp+j]){x|=Q(1)<<i;s^=c.cols[i];}
   if(!x)continue;st.nonzero++;auto p=lookup(c.table,s);
   if(p)x^=unpack(p->packed,c.n);else st.miss++;
   if(!x)continue;
   for(U l=0;l<c.k;l++){U v=pop(x&obs[l])&1;z[j*c.k+l]=v;st.logical_errors+=v;}
  }
 }
 st.output_bits+=out.size();return out;
}
int run(const std::string&dir,const std::string&profile,const std::string&basis,U tiles,W threshold,W seed,W desired){
 bool mixed=profile=="mixed";assert(mixed||profile=="steane");assert(basis=="x"||basis=="z");std::vector<Code>c;
 if(mixed){c.push_back(load(dir,31,2));c.push_back(load(dir,63,3));c.push_back(load(dir,127,4));c.push_back(load(dir,127,3));}
 else{c.push_back(load(dir,7,1));c.push_back(load(dir,127,4));}
 std::vector<const Code*>levels;if(mixed)for(auto&x:c)levels.push_back(&x);else levels={&c[0],&c[1],&c[1]};
 W n=1,k=1;for(auto p:levels){n*=p->n;k*=p->k;}assert(desired<=k*tiles);std::mt19937_64 rng(seed);std::vector<LevelStats>stats(levels.size());W rawerrs=0,errs=0,unused=0,target=0;auto t0=std::chrono::steady_clock::now();
 for(U tile=0;tile<tiles;tile++){
  std::vector<uint8_t>state(n);for(auto&x:state){x=rng()<threshold;rawerrs+=x;}
  W kp=1;for(U i=0;i<levels.size();i++){state=decode(*levels[i],state,kp,basis=="x",stats[i]);kp*=levels[i]->k;}
  assert(state.size()==k);W want=std::min(k,desired-target);for(W i=0;i<k;i++){if(i<want)errs+=state[i];else unused+=state[i];}target+=want;
 }
 assert(target==desired);W elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-t0).count();
 std::cout<<"{\"passed\":true,\"profile\":\""<<profile<<"\",\"basis\":\""<<basis<<"\",\"tiles\":"<<tiles<<",\"physical_data_bits_sampled\":"<<n*tiles<<",\"logical_capacity\":"<<k*tiles<<",\"target_logical_bits_read\":"<<target<<",\"sample_threshold_u64\":"<<threshold<<",\"seed\":"<<seed<<",\"raw_effective_errors\":"<<rawerrs<<",\"target_logical_errors\":"<<errs<<",\"unused_logical_errors\":"<<unused<<",\"elapsed_ns\":"<<elapsed<<",\"levels\":[";
 for(U i=0;i<stats.size();i++){auto s=stats[i];std::cout<<(i?",":"")<<"{\"n\":"<<levels[i]->n<<",\"t\":"<<levels[i]->t<<",\"decoded_coordinate_blocks\":"<<s.decoded<<",\"nonzero_input_blocks\":"<<s.nonzero<<",\"syndrome_lookup_misses\":"<<s.miss<<",\"logical_error_bits\":"<<s.logical_errors<<",\"output_bits\":"<<s.output_bits<<"}";}std::cout<<"],\"scope\":\"actual per-data-bit effective parity noise samples and recursive classical final CSS decoder, all target logical bits read; intermediate noisy checks marginalized because ignored; not coherent statevector or hardware simulation\"}\n";return 0;
}
int main(int argc,char**argv){
 assert(argc>=2);std::string mode=argv[1];
 if(mode=="build"){assert(argc==4);return build(argv[2],argv[3]);}
 if(mode=="run"){assert(argc==9);return run(argv[2],argv[3],argv[4],std::stoul(argv[5]),std::stoull(argv[6]),std::stoull(argv[7]),std::stoull(argv[8]));}
 return 2;
}
