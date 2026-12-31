/* Exact Pauli stabilizer/gauge quotient of R1's 10M phase chain.
 * Separate phase of the Clifford skeleton: derivative is affine. All
 * variables outside cubic support are summed analytically, or witness a
 * zero expectation. Only residual cubic prefix requires nonlinear transfer.
 */
#include <algorithm>
#define main r1_stream_main
#include "../../qos100k/stream10m/stream.cpp"
#undef main
struct GaugeResult{std::pair<int,U> value;U prefix_blocks;U scanned;U tail_witness;};
static int cubic_f(int s){int a=s&1,b=(s>>1)&1,c=(s>>2)&1,d=(s>>3)&1;return a&b&(c^d);}
static Mat puremat(int x,int z){Mat m;for(int s=0;s<16;s++){int a=s&1,d=(s>>3)&1;int p=cubic_f(s)^cubic_f(s^x)^(__builtin_popcount(s&z)&1);m.m[a][d]+=p?-1:1;}return m;}
GaugeResult gauge(uint32_t n,uint32_t k,int query,bool compact=false){
 // Full output-coordinate Pauli gauge, graph phase derivative.
 auto xb=[&](uint32_t j){return xbit(query,j,n);};auto zb=[&](uint32_t j){return zbit(query,j,n,k);};
 auto zres=[&](uint32_t j){return zb(j)^(j?xb(j-1):0)^(j+1<n?xb(j+1):0);};
 uint32_t m=3*k+1;U ov=0;int constant=0;
 // An odd residual tail Z gives an exact vanishing expectation regardless of head or constant.
 if(!compact){
  for(uint32_t j=m;j<n;j++)if(zres(j))return {{0,0},0,j-m+1,j};
  // Accumulate global phase and Y convention. Tail variables have no residual terms.
  for(uint32_t j=0;j<n;j++){int x=xb(j);ov+=x&zb(j);if(j+1<n)constant^=x&xb(j+1);}
 }else{
  // All supported query descriptors are 3-periodic except finite endpoint
  // neighborhoods and the cubic-prefix cutoff. Split those neighborhoods
  // (including j±1 dependence) into singleton intervals, and sum each
  // remaining residue class without materializing the metadata vectors.
  std::vector<uint32_t> breaks={0,n,m};
  for(I point:{I(0),I(1),I(2),I(n)-1,I(n)-2,I(n)-3,I(3*k),I(3*k)+1})
   for(I d=-4;d<=4;d++)if(point+d>=0&&point+d<=n)breaks.push_back(point+d);
  std::sort(breaks.begin(),breaks.end());breaks.erase(std::unique(breaks.begin(),breaks.end()),breaks.end());U witness=n;
  for(size_t t=1;t<breaks.size();t++){
   U lo=breaks[t-1],hi=breaks[t];
   for(U j=lo;j<std::min(hi,lo+3);j++){
    U count=1+(hi-1-j)/3,last=j+3*(count-1);
    auto a=[&](U i){return xb(i)&zb(i);};auto b=[&](U i){return i+1<n?(xb(i)&xb(i+1)):0;};
    assert(a(j)==a(last)&&b(j)==b(last)&&zres(j)==zres(last));
    ov+=count*a(j);constant^=(count&1)*b(j);
    if(j>=m&&zres(j))witness=std::min(witness,j);
   }
  }
  if(witness<n)return {{0,0},0,breaks.size(),witness};
 }
 if(ov%2)return {{0,0},0,n,0};
 Mat tab[16][8];for(int x=0;x<16;x++)for(int z=0;z<8;z++)tab[x][z]=puremat(x,z);
 I p=1,q=1;U p2=0,steps=0;
 for(uint32_t a=0;a+3<m;a+=3){
  int x=0,z=0;for(int j=0;j<4;j++)x|=xb(a+j)<<j;for(int j=0;j<3;j++)z|=zres(a+j)<<j;auto g=tab[x][z];
  __int128 u=(__int128)p*g.m[0][0]+(__int128)q*g.m[1][0],v=(__int128)p*g.m[0][1]+(__int128)q*g.m[1][1];
  while((u||v)&&!(u&1)&&!(v&1)){u/=2;v/=2;p2++;}
  if(u>=(__int128(1)<<60)||u<=-(__int128(1)<<60)||v>=(__int128(1)<<60)||v<=-(__int128(1)<<60))throw std::runtime_error("coefficient cap");
  p=(I)u;q=(I)v;steps++;
 }
 I s=p+(zres(m-1)?-q:q);if(!s)return {{0,0},steps,n,0};
 if((ov%4==2)^constant)s=-s;U a=s<0?-s:s;unsigned tz=__builtin_ctzll(a);assert(a==(U(1)<<tz));assert(p2+tz<=m);
 return {{s<0?-1:1,m-p2-tz},steps,n,0};
}
int main(int argc,char**argv){
 uint32_t n=argc>1?std::stoul(argv[1]):10000000,k=argc>2?std::stoul(argv[2]):50000;if(n<4||n>10000000||(n-1)%3||k<1||k>(n-1)/3)return 2;
 U base=0,newsteps=0;double bt=0,nt=0,ct=0;std::cout<<"{\"width\":"<<n<<",\"tiles\":"<<k<<",\"rows\":[";
 for(int i=0;i<9;i++){
  auto t=now();auto b=mean(n,k,i,true);bt+=elapsed(t);t=now();auto r=gauge(n,k,i);nt+=elapsed(t);t=now();auto r2=gauge(n,k,i,true);ct+=elapsed(t);if(r.value!=b||r2.value!=b||r2.prefix_blocks!=r.prefix_blocks)return 3;
  base+=(n-1)/3;newsteps+=r.prefix_blocks;if(i)std::cout<<",";
  std::cout<<"{\"query\":"<<i<<",\"numerator\":"<<b.first<<",\"denominator_exponent\":"<<b.second<<",\"base_transfer_blocks\":"<<(n-1)/3<<",\"new_transfer_blocks\":"<<r.prefix_blocks<<",\"exact_zero_tail_witness\":"<<r.tail_witness<<"}";
 }
 std::cout<<"],\"baseline_transfer_blocks\":"<<base<<",\"gauge_transfer_blocks\":"<<newsteps<<",\"baseline_seconds\":"<<bt<<",\"gauge_seconds\":"<<nt<<",\"compact_gauge_seconds\":"<<ct<<",\"passed\":true,\"scope\":\"same exact R1 connected phase-chain Pauli means; metadata checks remain; skip only analytically eliminated tail transfer contractions; no gates removed from quantum circuit\"}\n";
}
