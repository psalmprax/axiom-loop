#define main batch_program_main
#include "batch.cpp"
#undef main
void printV(V v){std::cout<<"["<<v.a<<","<<v.b<<"]";}
void printT(const T&t){std::cout<<"[";for(int j=0;j<t.n;j++){if(j)std::cout<<",";printV(t.x[j]);}std::cout<<"]";}
template<class A> void printTables(const A&a){std::cout<<"[";for(size_t j=0;j<a.size();j++){if(j)std::cout<<",";printT(a[j]);}std::cout<<"]";}
template<int D> void witness(uint32_t i){
 uint32_t key=i|(((i*2654435761u)>>28)<<22);G g=graph<D>(key);Cache c=baseline<D>(g,key);Batch e=intended<D>(c,i);
 G ng;uint32_t nk;uint16_t l;if(!propose<D>(c,e,ng,nk,l))throw std::runtime_error("propose");
 Delta d;if(!apply_public<D>(c,e,d)||!verify_public<D>(c,e,d))throw std::runtime_error("transition");
 S s;if(!run_case<D>(i,s))throw std::runtime_error("case");
 std::cout<<"{\"domain\":"<<D<<",\"local_index\":"<<i<<",\"key\":"<<key<<",\"new_key\":"<<nk<<",\"batch_domain\":"<<e.domain<<",\"attack_mode\":"<<(i<1800000u?-1:i<2400000u?(int)(i%4):(int)(i%7))<<",\"old\":";printTables(g);std::cout<<",\"new\":";printTables(ng);
 std::cout<<",\"edits\":[";for(int j=0;j<2;j++){if(j)std::cout<<",";std::cout<<"{\"factor\":"<<e.e[j].f<<",\"expected\":";printT(e.e[j].expected);std::cout<<",\"replacement\":";printT(e.e[j].replacement);std::cout<<"}";}std::cout<<"]";
 std::cout<<",\"old_trace\":";printTables(c.t);std::cout<<",\"new_trace\":";printTables(d.cache.t);std::cout<<",\"mask\":"<<(int)d.mask<<",\"work\":"<<d.work<<",\"status\":\""<<(s.pass?"pass":s.counter?"counterexample":"refused")<<"\"}"<<std::endl;
}
template<int D> void suite(){for(uint32_t i: {0u,1u,12345u,1048575u,1799999u,1800000u,1800001u,1800002u,1800003u,2399999u,2400000u,2400001u,2400002u,2400003u,2400004u,2400005u,2400006u,2999999u})witness<D>(i);}
int main(){suite<0>();suite<1>();suite<2>();suite<3>();suite<4>();suite<5>();}
