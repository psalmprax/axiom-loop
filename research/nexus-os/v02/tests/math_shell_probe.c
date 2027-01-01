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
#include "../kernel/services_r14.c"
static void clear(void){transcript[0]=0;reply_text[0]=0;}
static void cmd(const char*s){char b[1024];assert(strlen(s)<sizeof b);strcpy(b,s);char*p=b,*c=word(&p),*a=word(&p);while(*p==' ')p++;clear();assert(r14_command(c,a,p));}
static void check(const char*s){assert(strstr(transcript,s));}
static void refused(const char*s){cmd(s);check("NX14:MATH_REFUSED:");assert(!math_last_valid);cmd("math-result 1");check("NX14:MATH_PAGE_REFUSED");}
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
 puts("{\"status\":\"pass\",\"actual_freestanding_service\":true,\"shell_parser\":true,\"receipt_replay\":true,\"tamper_refusal\":true,\"cross_family_scan\":true,\"negative_controls\":10,\"actual_QEMU\":false,\"scope\":\"terminal/IO doubles; hosted QEMU cold replay separate\"}");
 return 0;
}
