/* Native, bounded algorithm source service. No QPU, no foreign process, no allocator. */
#include "../rust/algorithms.h"
extern uint32_t nx_algorithm_stack_call(const uint8_t*,size_t,NxAlgorithmResult*);
static NxAlgorithmResult last_algorithm;static unsigned last_algorithm_valid;
static const char* const algorithm_names[]={"","qft","qpe","grover","shor","vqe","qaoa","hhl"};
static const char* const algorithm_fields[8][16]={
 {0},
 {"real x1e9","imag x1e9","prob x1e9","norm x1e9","H gates","CP gates","SWAP gates","qubits"},
 {"peak bin","prob x1e9","norm x1e9","expected bin","H gates","CP gates","SWAP gates","X gates","qubits"},
 {"domain","marked","rounds","oracle queries","marked prob x1e9","unmarked prob x1e9","best index","best prob x1e9","first marked","first mark prob x1e9","first unmarked","first unmark prob x1e9","uniform prob x1e9","classical q x1e9","classical q+1 x1e9","norm checks"},
 {"N","base","phase bits","phase bins","modal bin","modal prob x1e9","recoverable bin","recoverable prob x1e9","order","factor 1","factor 2","order mass x1e9","factor mass x1e9","norm x1e9","work qubits","nonzero bins"},
 {"energy x1e9","upper estimate x1e9","baseline x1e9","evaluations","sweeps","norm err x1e9","qubits","angle 0","angle 1","angle 2","angle 3","angle 4","angle 5","coeff L1 x1e9","version","angle grid"},
 {"vertices","edges","gamma index","beta index","cut expectation x1e9","max cut","optimal prob x1e9","approx ratio x1e9","uniform cut x1e9","likely bitstring","likely prob x1e9","norm x1e9"},
 {"basis","lambda 0","lambda 1","input","success prob x1e9","solution 0 re x1e9","solution 0 im x1e9","solution 1 re x1e9","solution 1 im x1e9","classical 0 re x1e9","classical 0 im x1e9","classical 1 re x1e9","classical 1 im x1e9","clock leak x1e9","amp err x1e9","norm err x1e9"}
};
static const unsigned algorithm_counts[]={0,8,9,16,16,16,12,16};
static const char* const algorithm_examples[]={"","algorithm qft 2 1 0 1","algorithm qpe 3 3 8","algorithm grover 2 1 1 3","algorithm shor 15 2 4","algorithm vqe 1 4 2 1 -1000 3 500","algorithm qaoa 3 7","algorithm hhl 1 1 2 0"};
static unsigned algorithm_kind(const char*name){for(unsigned i=1;i<=7;i++)if(same(name,algorithm_names[i]))return i;return 0;}
static void algorithm_error(unsigned e){last_algorithm_valid=0;state.classical_state=0;state.classical_preview[0]=0;reply("Algorithm refused: invalid grammar, arguments, or numerical bounds.");serial("NX12:ALGORITHM_REFUSED:");serial_num(e);serial("\r\n");}
/* Terminal reply holds at most two labelled results; remaining fields are paged. */
static void algorithm_page(unsigned page){if(!last_algorithm_valid||!page||page>(last_algorithm.count+1)/2){reply("No valid result page. Run an algorithm first or use algo-result 1..8.");serial("NX12:ALGORITHM_PAGE_REFUSED\r\n");return;}char b[160];strcopy(b,algorithm_names[last_algorithm.kind],sizeof b);unsigned at=strn(b);strcopy(b+at," result ",sizeof b-at);at=append_uint(b,strn(b),sizeof b,page);strcopy(b+at,"/",sizeof b-at);at=append_uint(b,strn(b),sizeof b,(last_algorithm.count+1)/2);strcopy(b+at,": ",sizeof b-at);at=strn(b);for(unsigned i=(page-1)*2;i<last_algorithm.count&&i<page*2;i++){if(i!=(page-1)*2){strcopy(b+at,"; ",sizeof b-at);at=strn(b);}strcopy(b+at,algorithm_fields[last_algorithm.kind][i],sizeof b-at);at=strn(b);strcopy(b+at,"=",sizeof b-at);at=append_signed(b,strn(b),sizeof b,last_algorithm.values[i]);}reply(b);serial("NX12:ALGORITHM_PAGE:");serial_num(page);serial("\r\n");}
static void algorithm_run(const uint8_t*src,unsigned n){last_algorithm_valid=0;NxAlgorithmResult r;uint32_t e=nx_algorithm_stack_call(src,n,&r);if(e){algorithm_error(e);return;}if(r.version!=1||r.kind<1||r.kind>7||r.count!=algorithm_counts[r.kind]||r.reserved){algorithm_error(6);return;}for(unsigned i=r.count;i<16;i++)if(r.values[i]){algorithm_error(6);return;}last_algorithm=r;last_algorithm_valid=1;state.classical_state=0;state.classical_preview[0]=0;serial("NX12:ALGORITHM_DONE:");serial_num(r.kind);serial(":");serial_num(r.count);for(unsigned i=0;i<r.count;i++){serial(":");signed_serial(r.values[i]);}serial("\r\n");algorithm_page(1);}
static int r12_command(const char*cmd,const char*path,char*p){
 if(same(cmd,"algorithms")){if(*path||*p){algorithm_error(4);return 1;}reply("Algorithms: qft, qpe, grover, shor, vqe, qaoa, hhl. Use algo NAME ARGS; algo-example NAME PATH; run FILE; algo-result PAGE.");serial("NX12:ALGORITHM_CATALOG:7\r\n");return 1;}
 if(same(cmd,"algo-result")){int64_t page;if(*p||!parse_i64(path,&page)||page<1||page>8){reply("Usage: algo-result PAGE (1..8)");serial("NX12:ALGORITHM_PAGE_REFUSED\r\n");}else algorithm_page((unsigned)page);return 1;}
 if(same(cmd,"algo-example")){unsigned k=algorithm_kind(path);char*name=word(&p);while(*p==' ')p++;if(!k||!*name||*p||reserved(name)||!volume_ready(0)){algorithm_error(4);return 1;}const char*source=algorithm_examples[k];fs_result(nxfs_user_create_data((const uint8_t*)name,strn(name),(const uint8_t*)source,strn(source)),"ALGORITHM_EXAMPLE");fs_refresh();return 1;}
 if(!same(cmd,"algo"))return 0;
 unsigned k=algorithm_kind(path);if(!k||!*p||strn(p)+strn(path)+11>NX_FILE_CAP){algorithm_error(4);return 1;}static uint8_t algsrc[NX_FILE_CAP+1];strcopy((char*)algsrc,"algorithm ",sizeof algsrc);unsigned at=strn((char*)algsrc);strcopy((char*)algsrc+at,path,sizeof algsrc-at);at=strn((char*)algsrc);algsrc[at++]=' ';strcopy((char*)algsrc+at,p,sizeof algsrc-at);algorithm_run(algsrc,strn((char*)algsrc));return 1;
}
