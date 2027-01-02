/* Native terminal parser and receipt persistence probe using the actual Rust
 * freestanding service, with tiny IO doubles for terminal and file creation.
 * Actual UEFI and filesystem cold-replay coverage is separate QEMU acceptance. */
#include <assert.h>
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define NX_FILE_CAP 960u
static struct {unsigned structured_state,classical_state;char classical_preview[160];}state;
static char transcript[8192],reply_text[160],saved_data[NX_FILE_CAP+1],saved_path[64];
static unsigned created;
extern int32_t nx_math_discover(uint32_t,uint32_t,const int64_t*,uint32_t,int64_t*);
int32_t nx_math_stack_call(uint32_t kind,uint32_t train,const int64_t*v,uint32_t len,int64_t*out){return nx_math_discover(kind,train,v,len,out);}
static unsigned strn(const char*s){return (unsigned)strlen(s);}
static int same(const char*a,const char*b){return !strcmp(a,b);}
static void strcopy(char*d,const char*s,unsigned cap){if(cap)snprintf(d,cap,"%s",s);}
static void serial(const char*s){size_t n=strlen(transcript),k=strlen(s);assert(n+k<sizeof transcript);memcpy(transcript+n,s,k+1);}
static void serial_num(uint64_t u){char b[32];snprintf(b,sizeof b,"%" PRIu64,u);serial(b);}
static void signed_serial(int64_t v){char b[32];snprintf(b,sizeof b,"%" PRId64,v);serial(b);}
static unsigned append_uint(char*b,unsigned at,unsigned cap,uint64_t u){int n=snprintf(b+at,cap-at,"%" PRIu64,u);assert(n>=0&&(unsigned)n<cap-at);return at+(unsigned)n;}
static unsigned append_signed(char*b,unsigned at,unsigned cap,int64_t u){int n=snprintf(b+at,cap-at,"%" PRId64,u);assert(n>=0&&(unsigned)n<cap-at);return at+(unsigned)n;}
static int parse_i64(const char*s,int64_t*out){if(!*s)return 0;unsigned neg=*s=='-';const char*d=s+neg;if(!*d)return 0;for(;*d;d++)if(*d<'0'||*d>'9')return 0;errno=0;char*end;long long n=strtoll(s,&end,10);if(errno||*end)return 0;*out=(int64_t)n;return 1;}
static void reply(const char*s){strcopy(reply_text,s,sizeof reply_text);}
static int reserved(const char*s){return same(s,"/.nexus-opt");}
static int volume_ready(unsigned n){return n==0;}
static void fs_result(int r,const char*what){serial(r>0?"FILE_OK:":"FILE_REFUSED:");serial(what);serial("\r\n");}
static void fs_refresh(void){}
static char* word(char**p){while(**p==' ')(*p)++;char*r=*p;while(**p&&**p!=' ')(*p)++;if(**p){**p=0;(*p)++;}return r;}
static void copy_bytes(void*a,const void*b,unsigned n){memcpy(a,b,n);}
static int bytes_equal(const void*a,const void*b,unsigned n){return !memcmp(a,b,n);}
static int nxfs_user_create_data(const uint8_t*path,unsigned pn,const uint8_t*b,unsigned len){if(!pn||pn>=sizeof saved_path||len>NX_FILE_CAP||created)return -1;memcpy(saved_data,b,len);saved_data[len]=0;memcpy(saved_path,path,pn);saved_path[pn]=0;created++;return 1;}
static int volume_read(unsigned v,const char*p,uint8_t*b,unsigned cap){unsigned n=strn(saved_data);if(v||!created||!same(p,saved_path)||n>cap)return -1;memcpy(b,saved_data,n);return (int)n;}
#include "../kernel/services_r14.c"
static void clear(void){transcript[0]=0;reply_text[0]=0;}
static void cmd(const char*s){char b[1024];assert(strlen(s)<sizeof b);strcpy(b,s);char*p=b,*c=word(&p),*a=word(&p);while(*p==' ')p++;clear();assert(r14_command(c,a,p));}
static void check(const char*s){assert(strstr(transcript,s));}
static void refused(const char*s){cmd(s);check("NX14:MATH_REFUSED:");assert(!math_last_valid);cmd("math-result 1");check("NX14:MATH_PAGE_REFUSED");}
/* Independent expected data and malformed CSV corpus. Check the parser
 * against generated integer sequences without using its string formatter. */
static void dataset_tests(void){
 int64_t vals[64];unsigned n;
 const char*good[]={"value\n0\n-123\n1000000\n-1000000\n","x,y\r\n3,4\r\n-3,-4","  -2 \t\n 3","1, 2\n3,4"};
 const unsigned columns[]={1,2,1,2},counts[]={4,4,2,4};
 const int64_t expect[][4]={{0,-123,1000000,-1000000},{3,4,-3,-4},{-2,3},{1,2,3,4}};
 for(unsigned i=0;i<4;i++){assert(dataset_parse((const uint8_t*)good[i],strn(good[i]),columns[i],vals,&n));assert(n==counts[i]&&!memcmp(vals,expect[i],n*sizeof(int64_t)));}
 const char*bad[]={"","value","value\n","value\n\n1","1\r","1\r2","1.5","+1","-","1,,2","1,","1,2,3","1\n2,3","1000001","-1000001","999999999999999999999999999","1\n#comment","1\nvalue","1\n\n","\xEF\xBB\xBF" "value\n1","1 2","\t","\"1\"","1\r\n\r\n2"};
 for(unsigned i=0;i<sizeof bad/sizeof bad[0];i++){unsigned c=(i>=9&&i<=12)?2:1;n=99;assert(!dataset_parse((const uint8_t*)bad[i],strn(bad[i]),c,vals,&n));assert(n==0);}
 const uint8_t hidden[]={'1',0,'2'};assert(!dataset_parse(hidden,sizeof hidden,1,vals,&n));
 unsigned cases=0;
 uint32_t seed=0x5EED1234;
 for(unsigned trial=0;trial<1024;trial++){
  unsigned cols=1+trial%2,rows=1+trial%(64/cols),at=0;char b[NX_FILE_CAP];
  int64_t known[64];
  if(trial%3){at=(unsigned)snprintf(b,sizeof b,"%s%s",cols==1?"value":"x,y",trial&1?"\r\n":"\n");}
  for(unsigned j=0;j<rows*cols;j++){seed=seed*1664525u+1013904223u;known[j]=(int64_t)(seed%2000001u)-1000000;
   at+=(unsigned)snprintf(b+at,sizeof b-at,"%" PRId64 "%s",known[j],(j+1)%cols?",":trial&1?"\r\n":"\n");assert(at<sizeof b);}
  assert(dataset_parse((const uint8_t*)b,at,cols,vals,&n));assert(n==rows*cols&&!memcmp(known,vals,n*sizeof(int64_t)));cases++;
  if(at<NX_FILE_CAP-2){b[at]='!';assert(!dataset_parse((const uint8_t*)b,at+1,cols,vals,&n));cases++;}
 }
 char many[150];memset(many,'1',sizeof many);for(unsigned j=1;j<sizeof many;j+=2)many[j]='\n';
 assert(!dataset_parse((const uint8_t*)many,sizeof many,1,vals,&n));
 assert(cases==2048);
 created=0;cmd("math-data-help");check("NX18:DATASET_HELP");
 cmd("math-dataset poly /obs.csv 3 6 11 18 27 38");check("NX18:DATASET_SAVED:1:6:");assert(!strcmp(saved_data,"value\n3\n6\n11\n18\n27\n38\n"));
 cmd("math-import poly 4 /obs.csv");check("NX18:DATASET_IMPORTED:1:4:6:");check("NX14:MATH_DONE:1:1:3:4:2:1:3:3:2:0:0:0");assert(math_last_valid);
 cmd("math-dataset poly /obs.csv 42");check("NX18:DATASET_REFUSED");assert(!strcmp(saved_data,"value\n3\n6\n11\n18\n27\n38\n"));
 cmd("math-import poly 4 /obs.csv /saved.nq");check("NX18:DATASET_CERTIFICATE_REFUSED");assert(math_last_valid); /* mock has one file */
 cmd("math-import conic 3 /obs.csv");check("NX18:DATASET_REFUSED");assert(!math_last_valid);
 cmd("math-import poly 4 /missing.csv");check("NX18:DATASET_REFUSED");assert(!math_last_valid);
 created=0;cmd("math-dataset conic /xy.csv 0 1 1 3 2 5 3 7 4 9");check("NX18:DATASET_SAVED:3:5:");assert(!strcmp(saved_data,"x,y\n0,1\n1,3\n2,5\n3,7\n4,9\n"));
 cmd("math-import conic 3 /xy.csv");check("NX14:MATH_DONE:3:1:3:3:2:1:1:2:-1:0:0:0");assert(math_last_valid);
 cmd("math-dataset conic /odd.csv 0 1 2");check("NX18:DATASET_REFUSED");assert(!math_last_valid);
 cmd("math-dataset-revise conic /xy.csv /xy.csv 0 1 1 3");check("NX18:DATASET_REFUSED");assert(!math_last_valid);
 cmd("math-dataset-revise conic /missing.csv /other.csv 0 1");check("NX18:DATASET_REFUSED");
}
int main(void){
 cmd("math-discoveries");check("NX14:MATH_CATALOG:3");
 cmd("math-discover poly 4 3 6 11 18 27 38");check("NX14:MATH_DONE:1:1:3:4:2:1:3:3:2:0:0:0\r\n");assert(strstr(reply_text,"Not a theorem"));
 cmd("math-result 2");assert(strstr(reply_text,"c0=3; c1=3"));
 cmd("math-discover recurrence 4 64 32 16 8 4 2");check("NX14:MATH_DONE:2:1:1:4:2:2:1:0:0:0:0:0\r\n");
 cmd("math-discover poly 3 -2 -5 -8 -11 -14");cmd("math-result 2");assert(strstr(reply_text,"c0=-2; c1=-3"));
 cmd("math-discover conic 6 3 4 -3 4 3 -4 -3 -4 4 3 4 -3 -4 3 -4 -3");check("NX14:MATH_DONE:3:1:6:6:2:1:25:0:0:-1:0:-1\r\n");
 cmd("math-result 4");assert(strstr(reply_text,"c4=0; c5=-1"));
 cmd("math-save /conic.nq");check("FILE_OK:MATH_CERTIFICATE");assert(!strcmp(saved_path,"/conic.nq")&&created==1);
 assert(strstr(saved_data,"expect 3 1 6 6 2 1 25 0 0 -1 0 -1"));
 math_invalidate();clear();math_run((const uint8_t*)saved_data,strn(saved_data));check("NX14:MATH_CERTIFICATE_REPLAYED");assert(math_last_valid);
 char altered[NX_FILE_CAP+1];strcpy(altered,saved_data);char*p=strstr(altered,"expect 3 1 6 6 2 1 25");assert(p);p[20]='6'; /* expect coefficient 25 -> 26 */
 clear();math_run((const uint8_t*)altered,strn(altered));check("NX14:MATH_REFUSED:");assert(!math_last_valid);
 cmd("math-scan sequence 3 1 1 1 1 1");check("NX14:MATH_SCAN_RECEIPT:1:1:1:3:2:1:1:0:0:0:0:0");check("NX14:MATH_SCAN_RECEIPT:2:1:1:3:2:1:1:0:0:0:0:0");check("NX14:MATH_SCAN:1:1");assert(!math_last_valid);cmd("math-save /stale.nq");check("NX14:MATH_SAVE_REFUSED");
 cmd("math-discover poly 4 3 6 11 18 28 38");check("NX14:MATH_ABSTAIN");assert(!math_last_valid);
 refused("math-discover x 3 1 2 3 4 5");refused("math-discover poly 99 0 1 2 3 4");refused("math-discover poly 2 0 1 2 1000001");refused("math-discover poly 2 0 1 2 9223372036854775808");refused("math-discover recurrence 2 1 2 4 8");refused("math-discover conic 3 0 1 1 3 2 5 3 7 4");refused("math-discover poly 2 1 2 3 4 unexpected");refused("math-discover poly 2 1 2 3 4 expect 1 1");
 char many[256]="math-discover poly 3";for(unsigned i=0;i<65;i++)strcat(many," 1");refused(many);
 const uint8_t hidden[]="math-discover poly 2 1 1 1 1\0hidden";clear();math_run(hidden,sizeof hidden-1);check("NX14:MATH_REFUSED:");assert(!math_last_valid);
 clear();math_run((const uint8_t*)saved_data,strn(saved_data));check("NX14:MATH_CERTIFICATE_REPLAYED");assert(math_last_valid);
 dataset_tests();
 puts("{\"status\":\"pass\",\"actual_freestanding_service\":true,\"shell_parser\":true,\"receipt_replay\":true,\"tamper_refusal\":true,\"cross_family_scan\":true,\"negative_controls\":10,\"dataset_positive_and_negative_generated\":2048,\"csv_handcrafted\":29,\"dataset_shell\":true,\"actual_QEMU\":false,\"scope\":\"terminal/IO doubles; hosted QEMU cold replay separate\"}");
 return 0;
}
