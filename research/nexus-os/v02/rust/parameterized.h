#ifndef NX_PARAMETERIZED_H
#define NX_PARAMETERIZED_H
#include <stdint.h>
typedef struct { uint32_t version,argc,operations,reserved; int64_t value; } NxParameterized;
_Static_assert(sizeof(NxParameterized)==24,"parameterized function ABI");
int nx_eval_parameterized(const uint8_t*src,uint32_t len,const int64_t*args,uint32_t argc,NxParameterized*out);
#endif
