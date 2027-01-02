#ifndef NX_DESKTOP_H
#define NX_DESKTOP_H
#include "abi.h"
#include "native_net.h"
#define NX_DESKTOP_APPS 7u
#define NX_EXPLORER_MAX 128u
#define NX_FILE_PATH 81u
#define NX_TASK_SLOTS 2u
#define NX_FILE_CHUNK 127u
#define NX_FILE_ROWS 6u
#define NX_FILE_ROW 1000u
#define NX_FILE_UP 300u
#define NX_FILE_REFRESH 301u
#define NX_FILE_SEARCH 302u
#define NX_FILE_CLEAR 303u
#define NX_FILE_PREV 304u
#define NX_FILE_NEXT 305u
#define NX_FILE_EDIT 306u
#define NX_FILE_RUN 307u
#define NX_FILE_OPEN 308u
#define NX_FILE_VOLUME 310u
#define NX_FILE_CHUNK_PREV 311u
#define NX_FILE_CHUNK_NEXT 312u
#define NX_FILE_CHUNK_HOME 313u
#define NX_FILE_SUBMIT 314u
#define NX_FILE_NEW 315u
#define NX_FILE_COPY 316u
#define NX_FILE_RENAME 317u
#define NX_TASK_SLOT 400u
#define NX_TASK_PAUSE 410u
#define NX_TASK_CANCEL 411u
#define NX_TASK_RESULT 412u
#define NX_TASK_MOUNT 413u
#define NX_TASK_FILES 414u
#define NX_TASK_PRESET 415u
#define NX_SCI_SELECT_0 1u
#define NX_SCI_RUN 100u
#define NX_SCI_HELP 101u
#define NX_SCI_BACK 102u
#define NX_SCI_MATH_FAMILY 110u
#define NX_SCI_MATH_EDIT 113u
#define NX_SCI_MATH_STARTER 114u
#define NX_SCI_MATH_SAVE 115u
#define NX_SCI_MATH_REPLAY 116u
#define NX_SCI_SCAN_EDIT 117u
#define NX_SCI_SCAN_STARTER 118u
#define NX_SCI_MATH_DATA_SAVE 119u
#define NX_SCI_MATH_DATA_IMPORT 120u
#define NX_SCI_MATH_INPUT_CAP 961u
typedef struct {int x,y,w,h;unsigned opened,minimized,maximized,z;int restore_x,restore_y,restore_w,restore_h;} NxWindow;
typedef struct {uint64_t id,source_hash,target,done,result_hash;unsigned state,volume,width,outcomes;char path[NX_FILE_PATH];} NxTaskView;
typedef struct {
    NxJob *jobs[3];
    unsigned active,view,completed,faults,nx_enabled,storage_ok,restored,paused,overlay,selected_job,sparse_verified;
    unsigned mouse_x,mouse_y,mouse_present,display_live;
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
    unsigned file_kind[NX_EXPLORER_MAX],file_sizes[NX_EXPLORER_MAX];
    unsigned file_search_mode,file_page,file_volume,fs2_ready,fs3_ready;
    unsigned file_used_entries,file_max_entries,file_used_bytes,file_max_file_bytes,file_staging_active,file_usage_valid;
    unsigned file_preview_offset,file_preview_len,file_preview_index,file_preview_ready;
    uint64_t file_preview_generation;
    NxTaskView task_jobs[NX_TASK_SLOTS];
    uint64_t task_selected_id;
    unsigned task_ready,task_recovered;
    char task_status[96];
    char file_path[NX_FILE_PATH],file_query[NX_FILE_PATH],file_status[96];
    char file_names[NX_EXPLORER_MAX][NX_FILE_PATH],file_preview[128],term_input[1024],term_reply[160];
    /* R15 Science Studio: ephemeral inputs and authoritative native receipt mirrors.
     * Persistent hypotheses are files, not these transient view fields. */
    unsigned science_math_family,science_math_status,science_math_result_family,science_math_editor;
    unsigned science_scan_status,science_math_certified_replay,science_math_saved;
    int64_t science_math_receipt[12],science_scan_receipts[2][12];
    char science_math_source[3][NX_SCI_MATH_INPUT_CAP],science_scan_source[NX_SCI_MATH_INPUT_CAP];
    char science_math_equation[3][96],science_math_notice[160],science_math_saved_path[NX_FILE_PATH],science_dataset_path[3][NX_FILE_PATH];
    NxNetInventory network_inventory;
} DesktopState;
static void nx_draw(const DesktopState*);
#endif
