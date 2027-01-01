#ifndef NX_DESKTOP_H
#define NX_DESKTOP_H
#include "abi.h"
typedef struct {
    NxJob *jobs[3];
    unsigned active,view,completed,faults,nx_enabled,storage_ok,restored,paused,overlay,selected_job,sparse_verified;
    unsigned mouse_x,mouse_y,mouse_present;
    uint64_t ticks,switches,checkpoint_seq;
    unsigned fs_ready,file_count,file_selected,command_mode,app_state,opt_trials,opt_promoted,opt_reused,opt_rejected,qec_verified;
    unsigned file_len,app_width,app_gates,app_original_gates,qec_fast_visits,qec_dense_visits;
    uint64_t app_shots,app_hash,qec_failure,qec_denominator;
    char file_names[8][33],file_preview[128],term_input[1024],term_reply[160];
} DesktopState;
static void nx_draw(const DesktopState*);
#endif
