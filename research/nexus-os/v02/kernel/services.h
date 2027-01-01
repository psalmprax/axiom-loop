#ifndef NX_SERVICES_H
#define NX_SERVICES_H
#include "abi.h"
#define NX_FILE_CAP 960u
#define NX_NAME_CAP 32u
#define NX_FILE_COUNT 8u
#define NX_OPT_PATH "/.nexus-opt"
typedef struct {uint32_t width,ngates,original_ngates,rewrites;uint64_t copies;NxGate gates[NX_MAX_GATES];} NxCompiled;
_Static_assert(sizeof(NxCompiled)==280,"compiler ABI");
_Static_assert(sizeof(NxJob)==1104,"Rust policy ABI");
int nx_user_offset(uint64_t address,uint32_t len);
int nx_job_transition(const NxJob *before,const NxJob *after,int returned,uint64_t cookie);
int nx_job_equivalent(const NxJob *before,const NxJob *after);
uint64_t nx_source_hash(const uint8_t*src,uint32_t len);
typedef struct{uint32_t tag,rows,cols,len;int64_t num[16];uint64_t den[16];} NxClassical;
_Static_assert(sizeof(NxClassical)==272,"classical ABI");
int nx_eval_classical(const uint8_t*src,uint32_t len,NxClassical*out);
typedef struct{uint32_t version,budget,objective_count,objectives[3],constraints,verifier;} NxDiscoveryPlan;
typedef struct{NxDiscoveryPlan plan;NxCompiled baseline,native_candidate;} NxDiscoveryCompiled;
typedef struct{uint32_t version,field_size,modulus,input_count,objective_mask,certify,pure_zero_target;} NxFieldPlan;
_Static_assert(sizeof(NxDiscoveryPlan)==32&&sizeof(NxDiscoveryCompiled)==592&&sizeof(NxFieldPlan)==28,"discovery ABI");
int nx_discover_compile(const uint8_t*policy,uint32_t policy_len,const uint8_t*circuit,uint32_t circuit_len,NxDiscoveryCompiled*out);
int nx_discover_field_plan(const uint8_t*src,uint32_t len,NxFieldPlan*out);
int nx_compile_nq(const uint8_t*src,uint32_t len,NxCompiled*out,uint32_t optimize);
int nxfs_mount(void);
int nxfs_format(void);
int nxfs_create(const uint8_t*path,uint32_t path_len);
int nxfs_write(const uint8_t*path,uint32_t path_len,const uint8_t*data,uint32_t data_len);
int nxfs_read(const uint8_t*path,uint32_t path_len,uint8_t*out,uint32_t cap);
int nxfs_list(uint32_t index,uint8_t*out,uint32_t cap);
int nxfs_rename(const uint8_t*path,uint32_t path_len,const uint8_t*new_path,uint32_t new_len);
int nxfs_delete(const uint8_t*path,uint32_t path_len);
typedef struct{uint32_t offset,len;uint64_t denominator;} QecLocation;
typedef struct{uint32_t mask,reserved;uint64_t weight;} QecAlternative;
typedef struct{uint64_t lo,hi;} QecWide;
typedef struct{QecWide denominator,failure;uint32_t support,transitions,state_visits,grouped_terms;} QecResult;
_Static_assert(sizeof(QecResult)==48,"QEC ABI");
int nx_qec_exact(uint32_t db,uint32_t lb,const QecLocation*loc,uint32_t loc_len,const QecAlternative*alt,uint32_t alt_len,QecWide*scratch,uint32_t scratch_len,uint8_t*dec,uint32_t dec_len,QecResult*out);
int nx_qec_exact_dense(uint32_t db,uint32_t lb,const QecLocation*loc,uint32_t loc_len,const QecAlternative*alt,uint32_t alt_len,QecWide*scratch,uint32_t scratch_len,uint8_t*dec,uint32_t dec_len,QecResult*out);
int nx_qec_exact_span(uint32_t db,uint32_t lb,const QecLocation*loc,uint32_t loc_len,const QecAlternative*alt,uint32_t alt_len,QecWide*scratch,uint32_t scratch_len,uint8_t*dec,uint32_t dec_len,QecResult*out);
#endif
