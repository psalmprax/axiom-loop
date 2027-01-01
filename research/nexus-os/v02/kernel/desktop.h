#ifndef NX_DESKTOP_H
#define NX_DESKTOP_H
#include "abi.h"
#define NX_DESKTOP_APPS 7u
#define NX_SCI_SELECT_0 1u
#define NX_SCI_RUN 100u
#define NX_SCI_HELP 101u
#define NX_SCI_BACK 102u
typedef struct {int x,y,w,h;unsigned opened,minimized,maximized,z;int restore_x,restore_y,restore_w,restore_h;} NxWindow;
typedef struct {
    NxJob *jobs[3];
    unsigned active,view,completed,faults,nx_enabled,storage_ok,restored,paused,overlay,selected_job,sparse_verified;
    unsigned mouse_x,mouse_y,mouse_present;
    unsigned shell_enabled,shell_launcher,shell_focus,shell_serial;
    NxWindow windows[NX_DESKTOP_APPS];
    uint64_t ticks,switches,checkpoint_seq;
    unsigned fs_ready,file_count,file_selected,command_mode,app_state,opt_trials,opt_promoted,opt_reused,opt_rejected,qec_verified;
    unsigned file_len,app_width,app_gates,app_original_gates,qec_fast_visits,qec_dense_visits;
    uint64_t app_shots,app_hash,qec_failure,qec_denominator;
    unsigned classical_state,edit_mode,edit_cursor,structured_state;
    unsigned scientific_selection,scientific_view_mode,scientific_status,scientific_result_selection,scientific_run_count;
    char scientific_title[64],scientific_detail[160];
    char structured_preview[160];
    char classical_preview[160];
    char file_names[8][33],file_preview[128],term_input[1024],term_reply[160];
} DesktopState;
static void nx_draw(const DesktopState*);
#endif
