#define main bch_main_unused
#include "inner_bch_decode.cpp"
#undef main
int main(int argc,char**argv){
 assert(argc==2);std::string b=argv[1];assert(b=="x"||b=="z");std::ifstream f("pilot-"+b+"-errors.bin",std::ios::binary);
 std::vector<uint8_t>a((std::istreambuf_iterator<char>(f)),{});assert(a.size()==129921);
 Code c1("n127-t6-decoder.txt"),c2("n1023-t11-decoder.txt");Stats s1,s2;
 auto raw=std::count(a.begin(),a.end(),1);auto out=level(c1,a,1,b=="x",s1);out=level(c2,out,c1.k,b=="x",s2);assert(out.size()==34529);
 auto errors=std::count(out.begin(),out.end(),1);
 // Independent worst-case correctable errors assigned to distinct child groups: 11 entire bad child words; force first layer after decoding.
 std::vector<uint8_t>inject(c2.n*c1.k);for(U q=0;q<11;++q) for(U j=0;j<c1.k;++j) inject[q*c1.k+j]=1;
 Stats ctrl;auto recovered=level(c2,inject,c1.k,b=="x",ctrl);assert(std::none_of(recovered.begin(),recovered.end(),[](auto v){return v;}));
 std::cout<<"{\"passed\":true,\"basis\":\""<<b<<"\",\"inner_errors\":"<<raw<<",\"outer_logical_read\":"<<out.size()<<",\"outer_errors\":"<<errors<<",\"correlated_bad_child_blocks_control\":11,\"control_child_lanes\":"<<c1.k<<",\"control_corrected_errors\":"<<11*c1.k<<"}\n";
}
