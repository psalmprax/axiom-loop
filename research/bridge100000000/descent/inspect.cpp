// Random-access exact reproduction of any assigned semantic input and checked receipt.
#define main campaign_main
#include "dual_descent.cpp"
#undef main
int main(int argc,char**argv){if(argc!=2){std::cerr<<"usage: inspect ID\n";return 2;}long long raw=std::stoll(argv[1]);if(raw<32000000||raw>=48000000)return 2;int z=int(raw-32000000),f=z/1000000,i=(z/10000)%100,j=(z/100)%100,k=z%100;prepare();prepare_hom();Input x=input(f,i,j,k);Receipt q=evaluate(x,i,j);std::vector<unsigned char>b,o;semantic(b,x);encode_res(o,q);std::cout<<"{\"id\":"<<raw<<",\"status\":"<<int(q.status)<<",\"input\":";print_input(std::cout,x);std::cout<<",\"input_hex\":\""<<hex(b.data(),b.size())<<"\",\"receipt_hex\":\""<<hex(o.data(),o.size())<<"\",\"primary_raw_type\":["<<q.r[0].fr<<","<<q.r[0].tor<<"],\"primary_completion_count\":"<<q.r[0].count<<",\"primary_raw_dim\":"<<q.r[0].dim<<",\"morphism_Hom_F2_dimension\":"<<q.m.dim<<"}\n";return q.status==3?1:0;}
