#ifndef NX_DESKTOP_H
#define NX_DESKTOP_H
#include "abi.h"
typedef struct {
    NxJob *jobs[3];
    unsigned active,view,completed,faults,nx_enabled,storage_ok,restored,paused,overlay,selected_job,sparse_verified;
    unsigned mouse_x,mouse_y,mouse_present;
    uint64_t ticks,switches,checkpoint_seq;
} DesktopState;
static void nx_draw(const DesktopState*);
#endif
