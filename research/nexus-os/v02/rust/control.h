#ifndef NX_CONTROL_H
#define NX_CONTROL_H
#include <stdint.h>
typedef struct { uint32_t version,argc,operations,iterations; int64_t value; } NxControl;
_Static_assert(sizeof(NxControl)==24,"control function ABI");
int nx_eval_control(const uint8_t*src,uint32_t len,const int64_t*args,uint32_t argc,NxControl*out);
#endif
