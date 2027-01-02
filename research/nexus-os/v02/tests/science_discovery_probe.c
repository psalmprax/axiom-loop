/* Native Studio control-path test with actual freestanding R14 math kernel.
 * Host doubles are only screen/terminal/filesystem IO; no QEMU claim here. */
#include <assert.h>
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../kernel/desktop.h"
#define NX_FILE_CAP 960u
static DesktopState state;
static void nx_draw(const DesktopState*d){(void)d;}
static unsigned dirty,input_len,input_overflow;
static char transcript[32768],saved_data[NX_FILE_CAP+1],saved_path[64];
static uint8_t file_buffer[NX_FILE_CAP+1];
static unsigned created,csv_created;
static char csv_path[64],csv_data[NX_FILE_CAP+1];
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
static void reply(const char*s){strcopy(state.term_reply,s,sizeof state.term_reply);}
static int reserved(const char*s){return same(s,"/.nexus-opt");}
static int volume_ready(unsigned n){return n==0;}
static void fs_result(int r,const char*what){serial(r>=0?"FILE_OK:":"FILE_REFUSED:");serial(what);serial("\r\n");}
static void fs_refresh(void){}
static char* word(char**p){while(**p==' ')(*p)++;char*r=*p;while(**p&&**p!=' ')(*p)++;if(**p){**p=0;(*p)++;}return r;}
static void copy_bytes(void*a,const void*b,unsigned n){memcpy(a,b,n);}
static int bytes_equal(const void*a,const void*b,unsigned n){return !memcmp(a,b,n);}
static void zero_bytes(void*a,unsigned n){memset(a,0,n);}
static void shell_raise(unsigned app){state.view=app;state.shell_focus=app+1;}
static int nxfs_user_create_data(const uint8_t*path,unsigned pn,const uint8_t*b,unsigned len){
 if(!pn||pn>=sizeof saved_path||len>NX_FILE_CAP)return -1;
 if(pn>=4&&!memcmp(path+pn-4,".csv",4)){if(csv_created)return -1;memcpy(csv_data,b,len);csv_data[len]=0;memcpy(csv_path,path,pn);csv_path[pn]=0;csv_created++;return 1;}
 if(created)return -1;memcpy(saved_data,b,len);saved_data[len]=0;memcpy(saved_path,path,pn);saved_path[pn]=0;created++;return 1;
}
static int volume_read(unsigned v,const char*p,uint8_t*b,unsigned cap){
 if(v)return -1;
 if(csv_created&&same(p,csv_path)){unsigned n=strn(csv_data);if(n>cap)return -1;memcpy(b,csv_data,n);return (int)n;}
 unsigned n=strn(saved_data);if(!created||!same(p,saved_path)||n>cap)return -1;memcpy(b,saved_data,n);return (int)n;
}
static void science_math_clear(void);
static void science_math_refused(unsigned);
static void science_math_result(const int64_t*,const int64_t*,unsigned,int);
static void science_scan_result(const int64_t [2][12],const int64_t*,unsigned,unsigned);
#define NX_SCIENCE_GUI 1
#include "../kernel/services_r14.c"
#include "../kernel/science_discovery_runtime.c"
#undef NX_SCIENCE_GUI
static void action(unsigned a){transcript[0]=0;assert(science_discovery_action(a));}
static void edit(const char*s){assert(state.science_math_editor&&state.edit_mode&&state.view==4);strcopy(state.term_input,s,sizeof state.term_input);input_len=strn(s);state.edit_cursor=input_len;transcript[0]=0;science_editor_commit();assert(!state.command_mode&&!state.edit_mode&&!state.science_math_editor&&state.view==6);}
static void check(const char*s){assert(strstr(transcript,s));}
static void exact(unsigned k,unsigned train,unsigned hold){assert(state.science_math_status==1&&state.science_math_receipt[0]==k&&state.science_math_receipt[3]==train&&state.science_math_receipt[4]==hold);}
int main(void){
 nx_draw(&state);
 state.shell_enabled=1;state.scientific_selection=4;state.view=6;
 action(NX_SCI_RUN);exact(1,4,2);assert(!strcmp(state.science_math_equation[0],"y(n) = 3 + 3*n"));assert(!strcmp(state.science_math_equation[1]," + 2*C(n,2)"));
 action(NX_SCI_MATH_FAMILY+1);action(NX_SCI_RUN);exact(2,5,2);assert(!strcmp(state.science_math_equation[0],"y(n) = y(n-1) + y(n-2)"));
 action(NX_SCI_MATH_FAMILY+2);action(NX_SCI_RUN);exact(3,3,2);assert(!strcmp(state.science_math_equation[0],"1 + 2*x"));assert(!strcmp(state.science_math_equation[1]," - y = 0"));
 action(NX_SCI_MATH_FAMILY);action(NX_SCI_MATH_EDIT);check("NX15:STUDIO_EDITOR_OPEN:1");assert(!strcmp(state.term_input,"math-discover poly 4 3 6 11 18 27 38"));
 action(NX_SCI_MATH_FAMILY+1);check("NX15:STUDIO_EDITOR_BUSY");assert(state.science_math_family==1);
 edit("math-discover poly 4 2 5 10 17 26 37");exact(1,4,2);assert(!strcmp(state.science_math_equation[0],"y(n) = 2 + 3*n"));
 /* Save actual edited observations while preserving the admitted receipt;
  * then import the file and test exact replay, no-overwrite and held-out refusal. */
 action(NX_SCI_MATH_DATA_SAVE);check("NX15:STUDIO_EDITOR_OPEN:5");assert(!strcmp(state.term_input,"/studio-poly.csv"));
 edit("/studio-poly.csv");check("NX19:STUDIO_DATASET_SAVED:/studio-poly.csv");exact(1,4,2);
 assert(csv_created==1&&!strcmp(csv_data,"value\n2\n5\n10\n17\n26\n37\n")&&math_last_valid);
 action(NX_SCI_MATH_DATA_SAVE);edit("/studio-poly.csv");check("NX19:STUDIO_DATASET_SAVE_REFUSED");assert(csv_created==1&&math_last_valid);
 action(NX_SCI_MATH_DATA_IMPORT);assert(!strcmp(state.term_input,"4 /studio-poly.csv"));edit("4 /studio-poly.csv");exact(1,4,2);check("NX19:STUDIO_DATASET_IMPORTED:");
 action(NX_SCI_MATH_DATA_IMPORT);edit("9 /studio-poly.csv");check("NX19:STUDIO_DATASET_IMPORT_REFUSED");assert(!math_last_valid);
 action(NX_SCI_MATH_DATA_IMPORT);edit("4 /missing.csv");check("NX19:STUDIO_DATASET_IMPORT_REFUSED");assert(!math_last_valid);
 action(NX_SCI_MATH_DATA_IMPORT);edit("4 /studio-poly.csv");exact(1,4,2);
 char*holdout=strstr(csv_data,"37\n");assert(holdout);holdout[1]='8';
 action(NX_SCI_MATH_DATA_IMPORT);edit("4 /studio-poly.csv");assert(state.science_math_status==2&&!math_last_valid);check("NX19:STUDIO_DATASET_IMPORTED");
 holdout[1]='7';action(NX_SCI_MATH_DATA_IMPORT);edit("4 /studio-poly.csv");exact(1,4,2);
 action(NX_SCI_MATH_DATA_IMPORT);science_editor_cancel();assert(math_last_valid&&!state.science_math_editor);
 action(NX_SCI_MATH_SAVE);edit("/studio-poly.nq");check("NX15:STUDIO_CERTIFICATE_SAVED:/studio-poly.nq");assert(created==1&&state.science_math_saved&&strstr(saved_data,"expect 1 1 3 4 2 1 2 3 2 0 0 0"));
 action(NX_SCI_MATH_DATA_IMPORT);edit("4 /studio-poly.csv");exact(1,4,2);check("NX19:STUDIO_DATASET_IMPORTED");
 action(NX_SCI_MATH_REPLAY);edit("/studio-poly.nq");exact(1,4,2);assert(state.science_math_certified_replay);check("NX15:STUDIO_CERTIFICATE_REPLAYED:");
 action(NX_SCI_MATH_EDIT);edit("math-discover poly 4 2 5 10 17 26 38");assert(state.science_math_status==2&&!math_last_valid);action(NX_SCI_MATH_SAVE);check("NX15:STUDIO_CERTIFICATE_SAVE_REFUSED");assert(!state.science_math_editor);
 action(NX_SCI_MATH_REPLAY);edit("/studio-poly.nq");exact(1,4,2);
 action(NX_SCI_MATH_EDIT);strcopy(state.term_input,"math-discover poly 1 1",sizeof state.term_input);science_editor_cancel();assert(!state.edit_mode&&!state.science_math_editor);action(NX_SCI_RUN);exact(1,4,2);
 action(NX_SCI_MATH_EDIT);edit("math-discover conic 3 0 1 1 3 2 5 3 7 4 9");assert(state.science_math_status==3&&!math_last_valid);action(NX_SCI_MATH_STARTER);action(NX_SCI_RUN);exact(1,4,2);
 state.scientific_selection=5;action(NX_SCI_RUN);check("NX15:STUDIO_SCAN_RESULT:1:1:3:2");assert(state.science_scan_status==2&&!math_last_valid);action(NX_SCI_SCAN_EDIT);edit("5 1 1 2 3 5 8 13");check("NX15:STUDIO_SCAN_RESULT:0:1:5:2");assert(state.science_scan_status==1);
 /* Simulated cold RAM reset; persisted IO double retains actual math-save bytes. */
 memset(&state,0,sizeof state);math_last_valid=0;state.shell_enabled=1;state.scientific_selection=4;state.view=6;
 action(NX_SCI_MATH_DATA_IMPORT);edit("4 /studio-poly.csv");exact(1,4,2);check("NX19:STUDIO_DATASET_IMPORTED");
 action(NX_SCI_MATH_REPLAY);edit("/studio-poly.nq");exact(1,4,2);assert(state.science_math_certified_replay);
 char*ptr=strstr(saved_data,"expect 1 1 3 4 2 1 2");assert(ptr);ptr[19]='3'; /* affirm subsequent tamper refusal regardless field changed */
 action(NX_SCI_MATH_REPLAY);edit("/studio-poly.nq");assert(state.science_math_status==3&&!math_last_valid);check("NX15:STUDIO_CERTIFICATE_REPLAY_REFUSED");
 /* Legacy terminal ABI works even with Studio mirror. */
 char cmd[]="3 1 1 1 1 1";assert(r14_command("math-scan","sequence",cmd));check("NX14:MATH_SCAN:1:1");
 puts("{\"status\":\"pass\",\"actual_freestanding_service\":true,\"discovery_families\":3,\"custom_editor\":true,\"csv_mouse_actions\":true,\"csv_save_no_overwrite\":true,\"csv_holdout_split_and_cold_import\":true,\"save_replay\":true,\"stale_and_tamper_refused\":true,\"scan\":true,\"cancel_retained_input\":true,\"actual_QEMU\":false,\"scope\":\"native control and math service; IO doubles\"}");return 0;
}
