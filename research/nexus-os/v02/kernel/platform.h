#ifndef NX_PLATFORM_H
#define NX_PLATFORM_H
#include "abi.h"
#define NX_POOL_PAGES 256u
#define NX_JOBS 3u
#define NX_SLOTS 2u
extern volatile uint64_t nx_ticks;
extern uint64_t nx_return_rsp;
extern __attribute__((visibility("hidden"))) void nx_load_gdt(const void*),nx_syscall(void),nx_pagefault(void),nx_gp(void),nx_ud(void),nx_timer(void),nx_dead(void);
extern __attribute__((visibility("hidden"))) int nx_enter(uint64_t ip,uint64_t sp);
extern __attribute__((visibility("hidden"))) const unsigned char nx_user_blob_start[],nx_user_blob_end[];
typedef struct { uint64_t root, data, canary; } NxProcess;
#endif
