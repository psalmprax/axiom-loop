// Global SWAP-frame emission. Source and register data are never edited.
#define main previous_main
#include "axiom_r37_commuting_pairs.cpp"
#undef main
#include <filesystem>
#include <numeric>
namespace fs=std::filesystem;
struct Sink{
 FILE*f; vector<char>b;
 explicit Sink(const fs::path&p){f=fopen(p.c_str(),"wb");require(f!=nullptr,"open temporary column");b.reserve(1<<20);}
 void put(const void*p,size_t n){auto c=(const char*)p;b.insert(b.end(),c,c+n);if(b.size()>=(1<<20))flush();}
 void flush(){require(fwrite(b.data(),1,b.size(),f)==b.size(),"column write");b.clear();}
 void finish(){flush();require(!fclose(f),"column close");f=nullptr;}
 ~Sink(){if(f)fclose(f);}
};
void write_u64(ofstream&o,W v){o.write((char*)&v,8);}
void append_file(ofstream&o,const fs::path&p){ifstream f(p,ios::binary);require(bool(f),"column read");vector<char>b(1<<20);while(f){f.read(b.data(),b.size());o.write(b.data(),f.gcount());}require(f.eof()&&!f.bad()&&bool(o),"column append");}
int main(int argc,char**argv){try{
 require(argc==4||argc==5,"SOURCE DESTINATION TEMP_DIRECTORY [scoped]");bool scoped=argc==5;require(!scoped||string(argv[4])=="scoped","mode");Source s(argv[1]);require(!u64(s.p+80)&&!u64(s.p+88)&&!u64(s.p+96)&&s.len[10]==0&&(s.len[11]==0||(s.len[11]==8&&!u64(s.sec[11]))),"unsupported annotations");fs::path dst=argv[2],tmp=argv[3];require(!fs::exists(dst)&&!fs::exists(tmp),"fresh output and temporary directory required");require(fs::create_directory(tmp),"temporary directory");
 vector<int> at(s.nq),owner(s.nq);iota(at.begin(),at.end(),0);iota(owner.begin(),owner.end(),0);
 array<unique_ptr<Sink>,8> col;for(int j=1;j<=7;j++)col[j]=make_unique<Sink>(tmp/to_string(j));
 W kept=0,dropped=0,terminal=0,scoped_restorations=0,scoped_drops=0,n2=0,n1=0,n3=0;
 vector<vector<pair<int,int>>> journals;
 auto emit=[&](Event e){unsigned char op=e.op;col[1]->put(&op,1);++kept;
  if(e.k==1)n1++;else if(e.k==2)n2++;else if(e.k==3)n3++;
  for(int j=0;j<e.k;j++){I w=e.q[j];int k=e.k==1?7:e.k==2?5+j:2+j;col[k]->put(&w,4);}
 };
 auto restore=[&](int q,int dest){int a=at[q],b=dest,r=owner[b];if(a==b)return false;Event e{};e.op=e.base=34;e.k=2;e.q={a,b,0};emit(e);swap(at[q],at[r]);swap(owner[a],owner[b]);return true;};
 for(I i=0;i<s.ops;i++){auto e=s.next(i);
   if(scoped&&e.op==129)journals.emplace_back();
   if(scoped&&e.op==1){
      require(!journals.empty()&&(int)journals.size()==e.depth,"scope restoration depth");
      auto&j=journals.back();for(auto [q,dest]:j)if(restore(q,dest))scoped_restorations++;
      for(auto [q,dest]:j)require(at[q]==dest,"scope exit permutation");journals.pop_back();
   }
   if(e.op==34&&(!e.depth||scoped)){
      int a=e.q[0],b=e.q[1];
      if(e.depth){auto&j=journals.back();for(int q:{a,b})if(none_of(j.begin(),j.end(),[&](auto x){return x.first==q;}))j.emplace_back(q,at[q]);++scoped_drops;}
      swap(at[a],at[b]);owner[at[a]]=a;owner[at[b]]=b;dropped++;continue;
   }
   for(int j=0;j<e.k;j++)e.q[j]=at[e.q[j]];
   emit(e);
 }
 s.finish();require(journals.empty(),"unterminated scope journal");
 // Restore every logical wire, including terminal unregistered states.
 for(int q=0;q<s.nq;q++)if(at[q]!=q){
    require(restore(q,q),"terminal restore");terminal++;
 }
 for(int q=0;q<s.nq;q++)require(at[q]==q&&owner[q]==q,"terminal permutation");
 for(int j=1;j<=7;j++)col[j]->finish();
 W reg_end=104;for(int z=0;z<(int)u32(s.p+28);z++)reg_end+=16+u64(s.p+reg_end+8);
 array<char,104> header;memcpy(header.data(),s.p,104);memcpy(header.data()+32,&kept,8);memcpy(header.data()+40,&n3,8);memcpy(header.data()+48,&n2,8);memcpy(header.data()+56,&n1,8);
 require(n3==u64(s.p+40)&&n1==u64(s.p+56)&&kept==s.ops-dropped+terminal+scoped_restorations&&n2==u64(s.p+48)-dropped+terminal+scoped_restorations,"arity accounting");
 ofstream out(dst,ios::binary);require(bool(out),"output open");out.write(header.data(),104);out.write(s.p+104,reg_end-104);
 for(int j=1;j<=11;j++){
   write_u64(out,j);
   if(j<=7){W len=fs::file_size(tmp/to_string(j));write_u64(out,len);append_file(out,tmp/to_string(j));}
   else{write_u64(out,s.len[j]);out.write(s.sec[j],s.len[j]);}
 }
 require(bool(out),"output failure");out.close();require(bool(out),"output close");
 for(int j=1;j<=7;j++)fs::remove(tmp/to_string(j));fs::remove(tmp);
 cerr<<"{\"source_operations\":"<<s.ops<<",\"candidate_operations\":"<<kept<<",\"absorbed_swaps\":"<<dropped<<",\"terminal_restoration_swaps\":"<<terminal<<",\"scoped_absorbed_swaps\":"<<scoped_drops<<",\"scoped_restoration_swaps\":"<<scoped_restorations<<",\"source_width\":"<<s.nq<<"}\n";
 }catch(const exception&e){cerr<<e.what()<<'\n';return 1;}return 0;}
