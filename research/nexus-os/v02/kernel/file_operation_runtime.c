/* Explicit flat-volume file manager mutations. Native Rust FS owns atomic
 * creation, copy and rename. New names never overwrite; no delete shortcut.
 * Included after ordinary file editor and filesystem helpers. */
static unsigned file_op_mode;
static char file_op_source[NX_FILE_PATH];
static uint8_t file_op_stat[56];
static int file_op_path_ok(const char*p){
 unsigned n=strn(p);if(n<2||n>32||p[0]!='/'||same(p,"/.")||same(p,"/..")||reserved(p))return 0;
 for(unsigned i=1;i<n;i++){unsigned c=(uint8_t)p[i];if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='.'||c=='_'||c=='-'))return 0;}
 return 1;
}
static void file_op_event(const char*label,unsigned mode){serial(label);serial_num(mode);serial("\r\n");}
static void file_op_finish(const char*status,const char*select_path){
 file_op_mode=0;state.command_mode=0;state.edit_mode=0;input_len=0;input_overflow=0;state.term_input[0]=0;state.edit_cursor=0;
 if(select_path&&*select_path){
  state.file_volume=0;state.file_path[0]='/';state.file_path[1]=0;state.file_search_mode=0;state.file_query[0]=0;state.file_page=0;
  state.file_selected=NX_EXPLORER_MAX;fs_refresh();
  for(unsigned i=0;i<state.file_count;i++)if(same(state.file_names[i],select_path)){state.file_page=i/NX_FILE_ROWS;file_select(i);break;}
 }
 fs2_status(status);if(state.shell_enabled)shell_raise(5);else state.view=5;dirty=1;
}
static int file_op_start(unsigned mode){
 if(mode<NX_FILE_NEW||mode>NX_FILE_RENAME)return 0;
 if(state.command_mode||state.edit_mode||file_op_mode){fs2_status("Finish or cancel the open editor first.");file_op_event("NX20:FILE_DIALOG_BUSY:",mode);return 1;}
 if(state.file_volume||!volume_ready(0)){fs2_status("New/Copy/Rename currently support the native flat volume.");file_op_event("NX20:FILE_DIALOG_REFUSED:",mode);return 1;}
 file_op_source[0]=0;
 if(mode!=NX_FILE_NEW){
  if(state.file_selected>=state.file_count||state.file_kind[state.file_selected]){file_op_event("NX20:FILE_DIALOG_REFUSED:",mode);return 1;}
  strcopy(file_op_source,state.file_names[state.file_selected],sizeof file_op_source);
  if(!file_op_path_ok(file_op_source)||volume_stat(0,file_op_source,file_op_stat)!=56||fs_le32(file_op_stat)!=1||!fs_le64(file_op_stat+8)){
   fs2_status("Selected source metadata unavailable; no file changed.");file_op_event("NX20:FILE_DIALOG_REFUSED:",mode);return 1;
  }
 }
 const char*name=mode==NX_FILE_NEW?"/new.txt":mode==NX_FILE_COPY?"/copy.txt":"/renamed.txt";
 if(state.shell_enabled)shell_raise(4);else state.view=4;
 file_op_mode=mode;state.command_mode=1;state.edit_mode=1;input_overflow=0;input_len=strn(name);state.edit_cursor=input_len;strcopy(state.term_input,name,sizeof state.term_input);
 reply(mode==NX_FILE_NEW?"New file: enter unused root path. Enter creates an empty file; Esc cancels.":
       mode==NX_FILE_COPY?"Copy version: enter unused root path. Source is preserved; Esc cancels.":
       "Rename selected file: enter unused root path. Source name changes; Esc cancels.");
 file_op_event("NX20:FILE_DIALOG_OPEN:",mode);dirty=1;return 1;
}
static void file_op_cancel(void){unsigned mode=file_op_mode;file_op_event("NX20:FILE_DIALOG_CANCEL:",mode);file_op_finish("Canceled; no file changed.",0);}
static void file_op_commit(void){
 unsigned mode=file_op_mode;char target[NX_FILE_PATH];
 strcopy(target,state.term_input,sizeof target);
 if(input_overflow||input_len!=strn(state.term_input)||input_len>32||!file_op_path_ok(target)||state.file_volume||!volume_ready(0)){
  file_op_event("NX20:FILE_DIALOG_REFUSED:",mode);file_op_finish("Invalid path or unavailable volume; no file changed.",0);return;
 }
 if(mode!=NX_FILE_NEW){
  uint8_t current[56];
  if(same(file_op_source,target)||volume_stat(0,file_op_source,current)!=56||!bytes_equal(file_op_stat,current,sizeof current)){
   file_op_event("NX20:FILE_DIALOG_STALE:",mode);file_op_finish("Original file changed or target equals source; reselect and retry.",0);return;
  }
 }
 /* Single native controller event loop: no editor/terminal/queue FS service
  * interleaves the stat comparison and rename. Copy additionally uses the
  * existing Rust service's atomic generation+SHA compare-and-copy. */
 int r=mode==NX_FILE_NEW?nxfs_user_create_data((const uint8_t*)target,strn(target),0,0):
       mode==NX_FILE_COPY?nxfs_user_copy_if((const uint8_t*)file_op_source,strn(file_op_source),(const uint8_t*)target,strn(target),fs_le64(file_op_stat+8),file_op_stat+24,32):
       mode==NX_FILE_RENAME?nxfs_rename((const uint8_t*)file_op_source,strn(file_op_source),(const uint8_t*)target,strn(target)):-1;
 if(r<0){
  fs_result(r,"GUI_MUTATION");file_op_event("NX20:FILE_DIALOG_REFUSED:",mode);file_op_finish(fs_error(r),0);return;
 }
 serial("NX20:FILE_DIALOG_DONE:");serial_num(mode);serial(":");serial(target);serial("\r\n");
 file_op_finish(mode==NX_FILE_NEW?"File created; select Edit to enter content.":mode==NX_FILE_COPY?"Version copied; source preserved.":"File renamed; contents unchanged.",target);
}
