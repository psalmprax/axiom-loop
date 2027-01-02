/* Compile actual kernel command parser with harmless host mocks (no block writes). */
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "../kernel/platform.h"
#include "../kernel/desktop.h"
#include "../kernel/services.h"
#include "../kernel/hardware.h"
#include "../kernel/host_bridge.h"
volatile uint64_t nx_ticks;
#include "../rust/filesystem.h"
static const uint8_t nx_opt_identity[32]={0};
static DesktopState state;static NxProcess processes[3];static unsigned dirty,mutation_calls,read_calls;
static char last[1024];static int mutation_rc=1;static uint8_t payload[960];static unsigned payload_len;static unsigned executions;static char written[961];static unsigned mount_calls;static int mount_rc=1;
static void serial(const char*s){(void)s;}
static void serial_num(uint64_t n){(void)n;}
static void nx_panic(const char*s){fprintf(stderr,"panic %s\n",s);abort();}
static void copy_bytes(void*d,const void*s,size_t n){memcpy(d,s,n);}
static void zero_bytes(void*d,size_t n){memset(d,0,n);}
static NxProcess make_process(void){return (NxProcess){1,2,3};}
static int user_copy(NxProcess*p,uint64_t a,void*b,uint32_t n,int i){(void)p;(void)a;(void)b;(void)n;(void)i;return 0;}
static int checked_invoke(NxProcess*p){(void)p;++executions;return 0;} static void shell_raise(unsigned n){state.view=n;}
int nxfs_mount(void){++mount_calls;return mount_rc;}int nxfs_format(void){return 1;}
int nxfs_create(const uint8_t*p,uint32_t n){++mutation_calls;snprintf(last,sizeof last,"%.*s",(int)n,p);return mutation_rc;}
int nxfs_read(const uint8_t*p,uint32_t n,uint8_t*b,uint32_t c){++read_calls;const char*s=0;
if(n==7&&!memcmp(p,"/policy",7)) s="discover fn optimize_circuit(circuit: Circuit) { objective { minimize toffoli_count; minimize peak_workspace; minimize execution_cost; } constraints { preserve mathematical_equivalence; preserve quantum_phase; preserve output_contract; } search budget = 32; verify using APEDP; return best_verified_candidate; }";
if(n==8&&!memcmp(p,"/circuit",8)) s="quantum fn sample()->bits[3]{ q=qubits[3](); X(q[1]); X(q[1]); return measure(q);}";
if(n==6&&!memcmp(p,"/field",6)) s="discover fn field_multiply(a: GF<4096>, b: GF<4096>) -> GF<4096> { ensure result == a * b; minimize { quantum_gates, ancilla_qubits, computational_cost } certify exact; }";
if(s){unsigned k=strlen(s);if(k>c)return -8;memcpy(b,s,k);return k;}
if(n==5&&!memcmp(p,"/edit",5)&&payload_len<=c){memcpy(b,payload,payload_len);return payload_len;}return -5;}
int nxfs_write(const uint8_t*p,uint32_t n,const uint8_t*d,uint32_t z){++mutation_calls;if(z<=960){memcpy(written,d,z);written[z]=0;}snprintf(last,sizeof last,"%.*s:%u",(int)n,p,z);return mutation_rc;}
int nxfs_list(uint32_t i,uint8_t*b,uint32_t n){(void)i;(void)b;(void)n;return -5;}
int nxfs_rename(const uint8_t*p,uint32_t n,const uint8_t*q,uint32_t m){++mutation_calls;snprintf(last,sizeof last,"%.*s->%.*s",(int)n,p,(int)m,q);return mutation_rc;}
int nxfs_delete(const uint8_t*p,uint32_t n){++mutation_calls;snprintf(last,sizeof last,"%.*s",(int)n,p);return mutation_rc;}
int nx_fs_read_sector(uint32_t x,uint8_t*b){(void)x;(void)b;return 0;}
int nx_fs_write_sector(uint32_t x,const uint8_t*b){(void)x;(void)b;return 0;}
int nx_fs_flush(void){return 0;}
uint64_t nx_source_hash(const uint8_t*p,uint32_t n){(void)p;(void)n;return 0;}
int nx_eval_classical(const uint8_t*p,uint32_t n,NxClassical*b){(void)p;(void)n;(void)b;return 1;}
int nx_job_equivalent(const NxJob*a,const NxJob*b){(void)a;(void)b;return 0;}
int nx_qec_exact(uint32_t a,uint32_t b,const QecLocation*c,uint32_t d,const QecAlternative*e,uint32_t f,QecWide*g,uint32_t h,uint8_t*i,uint32_t j,QecResult*k){(void)a;(void)b;(void)c;(void)d;(void)e;(void)f;(void)g;(void)h;(void)i;(void)j;(void)k;return -1;}
int nx_qec_exact_dense(uint32_t a,uint32_t b,const QecLocation*c,uint32_t d,const QecAlternative*e,uint32_t f,QecWide*g,uint32_t h,uint8_t*i,uint32_t j,QecResult*k){return nx_qec_exact(a,b,c,d,e,f,g,h,i,j,k);}
int nx_qec_exact_span(uint32_t a,uint32_t b,const QecLocation*c,uint32_t d,const QecAlternative*e,uint32_t f,QecWide*g,uint32_t h,uint8_t*i,uint32_t j,QecResult*k){return nx_qec_exact(a,b,c,d,e,f,g,h,i,j,k);}
/* New services are exercised separately in actual ABI/guest tests; here
 * fail-closed mocks retain the original editor-plan mutation oracle. */
int nxfs_user_create_data(const uint8_t*p,uint32_t n,const uint8_t*d,uint32_t z){(void)d;(void)z;if(n==11&&!memcmp(p,"/.nexus-opt",11))return -13;return nxfs_create(p,n);}
int nxfs_user_copy(const uint8_t*p,uint32_t n,const uint8_t*q,uint32_t m){(void)p;(void)n;(void)q;(void)m;return -1;}
static unsigned stat_enabled,stat_generation=1,stat_hash=42;
int nxfs_user_stat(const uint8_t*p,uint32_t n,uint8_t*b,uint32_t c){
 if(!stat_enabled||n!=5||memcmp(p,"/edit",5)||c<56)return -1;
 memset(b,0,56);b[0]=1;b[4]=4;b[8]=(uint8_t)stat_generation;memset(b+24,stat_hash,32);return 56;
}
int nxfs_user_copy_if(const uint8_t*p,uint32_t n,const uint8_t*q,uint32_t m,uint64_t gen,const uint8_t*sha,uint32_t len){
 if(!stat_enabled||n!=5||memcmp(p,"/edit",5)||gen!=stat_generation||len!=32||sha[0]!=stat_hash)return -12;
 ++mutation_calls;snprintf(last,sizeof last,"%.*s=>%.*s",(int)n,p,(int)m,q);return mutation_rc;
}
int nxfs_user_export(uint8_t*b,uint32_t c){(void)b;(void)c;return -1;}
int nx_eval_parameterized(const uint8_t*p,uint32_t n,const int64_t*a,uint32_t c,NxParameterized*r){(void)p;(void)n;(void)a;(void)c;(void)r;return 1;}
int nx_geo_guest(const uint8_t*p,uint32_t n,NxGeoGuest*r){(void)p;(void)n;(void)r;return 1;}
int nx_target_admit(uint32_t w,const NxGate*g,uint32_t n,const NxGate*a,uint32_t c,uint32_t m,uint32_t d,NxTargetReport*r){(void)w;(void)g;(void)n;(void)a;(void)c;(void)m;(void)d;(void)r;return -1;}
int nx_hardware_probe(NxHardwareInventory*h){(void)h;return 0;}
/* Old editor test runs without privileged device or real FS2 transport. */
static unsigned files_visible_indices(const DesktopState*d,unsigned ids[NX_EXPLORER_MAX]){unsigned n=d->file_count>NX_EXPLORER_MAX?NX_EXPLORER_MAX:d->file_count;for(unsigned i=0;i<n;i++)ids[i]=i;return n;}
static unsigned files_page(const DesktopState*d,unsigned n){(void)d;(void)n;return 0;}
static int files_selected_visible(const DesktopState*d,const unsigned*ids,unsigned n){for(unsigned i=0;i<n;i++)if(ids[i]==d->file_selected)return 1;return 0;}
int nxfs2_mount(void){return -2;}int nxfs2_format(void){return -4;}
int nxfs2_mkdir(const uint8_t*p,uint32_t n){(void)p;(void)n;return -1;}
int nxfs2_create_data(const uint8_t*p,uint32_t n,const uint8_t*d,uint32_t z){(void)p;(void)n;(void)d;(void)z;return -1;}
int nxfs2_write(const uint8_t*p,uint32_t n,const uint8_t*d,uint32_t z){return nxfs2_create_data(p,n,d,z);}
int nxfs2_write_if(const uint8_t*p,uint32_t n,const uint8_t*d,uint32_t z,uint64_t g,const uint8_t*h,uint32_t hlen){(void)g;(void)h;(void)hlen;return nxfs2_create_data(p,n,d,z);}
int nxfs2_read(const uint8_t*p,uint32_t n,uint8_t*b,uint32_t c){(void)p;(void)n;(void)b;(void)c;return -1;}
int nxfs2_rename(const uint8_t*p,uint32_t n,const uint8_t*q,uint32_t m){(void)p;(void)n;(void)q;(void)m;return -1;}
int nxfs2_delete(const uint8_t*p,uint32_t n){(void)p;(void)n;return -1;}
int nxfs2_list(const uint8_t*p,uint32_t n,uint32_t i,uint8_t*b,uint32_t c){(void)i;return nxfs2_read(p,n,b,c);}
int nxfs2_stat(const uint8_t*p,uint32_t n,uint8_t*b,uint32_t c){return nxfs2_read(p,n,b,c);}
int nx_eval_control(const uint8_t*p,uint32_t n,const int64_t*a,uint32_t c,NxControl*r){(void)p;(void)n;(void)a;(void)c;(void)r;return 1;}
int nxfs3_mount(void){return -2;}int nxfs3_format(void){return -4;}
int nxfs3_stat(const uint8_t*p,uint32_t n,uint8_t*b,uint32_t c){return nxfs2_stat(p,n,b,c);}
int nxfs3_read_chunk(const uint8_t*p,uint32_t n,uint32_t o,uint8_t*b,uint32_t c,uint64_t g){(void)o;(void)g;return nxfs2_read(p,n,b,c);}
int nxfs3_mkdir(const uint8_t*p,uint32_t n){return nxfs2_mkdir(p,n);}int nxfs3_delete(const uint8_t*p,uint32_t n){return nxfs2_delete(p,n);}
int nxfs3_rename(const uint8_t*p,uint32_t n,const uint8_t*q,uint32_t m){return nxfs2_rename(p,n,q,m);}
int nxfs3_list(const uint8_t*p,uint32_t n,uint32_t i,uint8_t*b,uint32_t c){return nxfs2_list(p,n,i,b,c);}
int nxfs3_usage(uint8_t*b,uint32_t c){(void)b;(void)c;return -1;}
int nxfs3_create_data(const uint8_t*p,uint32_t n,const uint8_t*d,uint32_t z){return nxfs2_create_data(p,n,d,z);}
int nxfs3_write_data(const uint8_t*p,uint32_t n,const uint8_t*d,uint32_t z,uint64_t g){(void)g;return nxfs2_create_data(p,n,d,z);}
int nxfs3_stage_begin(const uint8_t*p,uint32_t n,uint32_t z,uint32_t rep,uint64_t gen,uint64_t*t){(void)p;(void)n;(void)z;(void)rep;(void)gen;(void)t;return -1;}
int nxfs3_stage_write(uint64_t t,uint32_t o,const uint8_t*d,uint32_t n){(void)t;(void)o;(void)d;(void)n;return -1;}int nxfs3_stage_commit(uint64_t t){(void)t;return -1;}int nxfs3_stage_abort(uint64_t t){(void)t;return -1;}
int32_t nx_qeccircuit_eval(const uint8_t*s,uint32_t n,NxQecCircuitWorkspace*w,uint32_t z,NxQecCircuitReceipt*r,uint8_t*d,uint32_t c){(void)s;(void)n;(void)w;(void)z;(void)r;(void)d;(void)c;return -1;}
uint32_t nx_eval_dynamic_quantum(const uint8_t*s,size_t n,NxDynamicQuantumResult*r){(void)s;(void)n;(void)r;return 1;}
#define NX_TEST_EDITOR_PROBE 1
static int nx_dynamic_command(const char*a,const char*b,const char*c){(void)a;(void)b;(void)c;return 0;}
int nx_qecmodel_eval(const uint8_t*a,uint32_t b,void*c,uint32_t d,NxQecModelReceipt*e,uint8_t*f,uint32_t g){(void)a;(void)b;(void)c;(void)d;(void)e;(void)f;(void)g;return 1;}
#include "../kernel/services_runtime.c"

#include <assert.h>
static void line(const char*s){strcopy(state.term_input,s,sizeof state.term_input);input_len=strn(s);execute_command();}
static void files_seed(void){state.fs_ready=1;state.file_volume=0;state.view=5;state.file_count=1;state.file_selected=0;state.file_kind[0]=0;strcpy(state.file_names[0],"/edit");}
static void file_dialog_input(const char*p){assert(file_op_mode&&state.view==4&&state.edit_mode);strcopy(state.term_input,p,sizeof state.term_input);input_len=strn(p);state.edit_cursor=input_len;service_keyboard(0x1c);assert(!file_op_mode&&!state.edit_mode&&state.view==5);}
static void file_dialog_tests(void){
 unsigned before=mutation_calls;const char*invalid[]={"/","/..","/.","/.nexus-opt","/bad/path","notabsolute","/with space","/bad?","/012345678901234567890123456789012"};
 for(unsigned i=0;i<sizeof invalid/sizeof invalid[0];i++){files_seed();explorer_action(NX_FILE_NEW);file_dialog_input(invalid[i]);assert(mutation_calls==before);}
 files_seed();explorer_action(NX_FILE_NEW);service_keyboard(1);assert(!file_op_mode&&state.view==5&&mutation_calls==before);
 files_seed();explorer_action(NX_FILE_NEW);file_dialog_input("/fresh.txt");assert(mutation_calls==++before&&!strcmp(last,"/fresh.txt"));
 files_seed();state.file_volume=1;assert(file_op_start(NX_FILE_NEW));assert(!file_op_mode&&mutation_calls==before);
 files_seed();stat_enabled=1;explorer_action(NX_FILE_COPY);file_dialog_input("/v2.txt");assert(mutation_calls==++before&&!strcmp(last,"/edit=>/v2.txt"));
 files_seed();explorer_action(NX_FILE_COPY);stat_generation++;file_dialog_input("/stale.txt");assert(mutation_calls==before);
 files_seed();explorer_action(NX_FILE_RENAME);stat_hash++;file_dialog_input("/stale.txt");assert(mutation_calls==before);
 files_seed();explorer_action(NX_FILE_RENAME);file_dialog_input("/edit");assert(mutation_calls==before);
 files_seed();explorer_action(NX_FILE_RENAME);file_dialog_input("/new-name.txt");assert(mutation_calls==++before&&!strcmp(last,"/edit->/new-name.txt"));
 files_seed();explorer_action(NX_FILE_COPY);mutation_rc=-6;file_dialog_input("/existing.txt");assert(mutation_calls==++before&&strstr(state.file_status,"already exists"));mutation_rc=1;
 files_seed();state.command_mode=1;explorer_action(NX_FILE_COPY);assert(!file_op_mode&&mutation_calls==before);state.command_mode=0;
 files_seed();explorer_action(NX_FILE_NEW);input_overflow=1;file_dialog_input("/truncated.txt");assert(mutation_calls==before);
 puts("Native File Explorer dialog controls: valid create, version copy, rename, collision, stale generation and SHA, busy editor, cancel, reserved/invalid path, unsupported volume and overflow PASS");
}
int main(void){
state.fs_ready=1;state.view=4;state.file_count=1;state.file_selected=0;strcpy(state.file_names[0],"/edit");payload_len=960;memset(payload,'x',sizeof payload);editor_open_selected();assert(input_len==960&&state.edit_cursor==960&&state.edit_mode);service_keyboard(0x1e);assert(input_len==960&&state.term_input[960]==0);
service_keyboard(0xe0);service_keyboard(0x47);service_keyboard(0xe0);service_keyboard(0x53);assert(input_len==959&&state.edit_cursor==0);service_keyboard(0x1e);assert(input_len==960&&state.term_input[0]=='a'&&state.term_input[960]==0);service_keyboard(0x1c);assert(!state.edit_mode&&mutation_calls==1&&written[0]=='a'&&strlen(written)==960);
state.file_count=1;state.file_selected=0;strcpy(state.file_names[0],"/edit");payload_len=4;memcpy(payload,"abc!",4);editor_open_selected();service_keyboard(1);assert(!state.edit_mode&&mutation_calls==1);
payload[0]=1;state.file_count=1;state.file_selected=0;editor_open_selected();assert(!state.edit_mode&&mutation_calls==1);
line("plan /policy /circuit");assert(strstr(state.term_reply,"HOST")||strstr(state.term_reply,"host verification"));line("planfield /field");assert(strstr(state.term_reply,"host only"));line("plan /.nexus-opt /circuit");assert(strstr(state.term_reply,"Reserved"));line("plan /policy /circuit extra");assert(strstr(state.term_reply,"Usage"));line("plan /policy /missing");assert(strstr(state.term_reply,"refused"));assert(executions==0&&mutation_calls==1);
puts("actual parser: full-cap insert/delete/safe save, cancel/nonprintable refusal, actual Rust plan/field/reserved/arity/missing; zero execution or plan mutations PASS");
state.file_count=1;state.file_selected=0;strcpy(state.file_names[0],"/edit");payload[0]='x';state.fs_ready=1;editor_open_selected();assert(state.edit_mode);mutation_rc=-4;service_keyboard(0x1c);assert(state.edit_mode&&input_len==4&&state.term_input[0]=='x'&&!state.fs_ready);
unsigned before=mutation_calls;mount_rc=-3;service_keyboard(0x1c);assert(state.edit_mode&&input_len==4&&state.term_input[0]=='x'&&!state.fs_ready&&mutation_calls==before);
mount_rc=1;mutation_rc=1;service_keyboard(0x1c);assert(!state.edit_mode&&input_len==0&&state.fs_ready&&mutation_calls==before+1&&written[0]=='x'&&mount_calls==2);
puts("storage write error preserved draft; corrupt remount refused without mutation; remount then retry saved exact draft PASS");file_dialog_tests();return 0;
}
