/* Native Science Studio input editor and receipt bridge. No new solver, no
 * synthetic result: all candidates use existing exact R14 service calls. */
#define SCI_EDIT_DATA 1u
#define SCI_EDIT_SCAN 2u
#define SCI_EDIT_SAVE 3u
#define SCI_EDIT_REPLAY 4u
#define SCI_EDIT_DATASET_SAVE 5u
#define SCI_EDIT_DATASET_IMPORT 6u
static const char* const studio_default_path[]={"","/studio-poly.nq","/studio-recur.nq","/studio-conic.nq"};
static const char* const studio_dataset_default[]={"","/studio-poly.csv","/studio-recur.csv","/studio-conic.csv"};
static const unsigned studio_dataset_train[]={0,4,5,3};
static const char studio_scan_example[]="3 1 1 1 1 1";
static unsigned studio_family(void){return state.science_math_family>=1&&state.science_math_family<=3?state.science_math_family:1;}
static const char* studio_source(unsigned k){return state.science_math_source[k-1][0]?state.science_math_source[k-1]:math_examples[k];}
static const char* studio_scan_source(void){return state.science_scan_source[0]?state.science_scan_source:studio_scan_example;}
static void studio_notice(const char*s){strcopy(state.science_math_notice,s,sizeof state.science_math_notice);dirty=1;}
static void science_math_clear(void){
 state.science_math_status=0;state.science_math_result_family=0;state.science_math_certified_replay=0;state.science_math_saved=0;state.science_scan_status=0;
 zero_bytes(state.science_math_receipt,sizeof state.science_math_receipt);zero_bytes(state.science_scan_receipts,sizeof state.science_scan_receipts);zero_bytes(state.science_math_equation,sizeof state.science_math_equation);
 state.science_math_notice[0]=0;dirty=1;
}
static void science_math_refused(unsigned code){state.science_math_status=3;state.science_math_result_family=studio_family();if(state.scientific_selection==5)state.science_scan_status=4;studio_notice(code==5?"Saved receipt disagrees with newly computed result.":"Input refused: check family, integer bounds, split and grammar.");}
static unsigned studio_canonical(char*b,unsigned cap,unsigned kind,unsigned train,const int64_t*values,unsigned count,int scan){
 unsigned at=0;b[0]=0;if(!scan){at=math_text(b,at,cap,"math-discover ");at=math_text(b,at,cap,math_names[kind]);at=math_text(b,at,cap," ");}at=append_uint(b,at,cap,train);
 for(unsigned i=0;i<count;i++){at=math_text(b,at,cap," ");at=append_signed(b,at,cap,values[i]);}return at;
}
/* Format all signed coefficients, not only the first result page. Split at
 * two nonzero terms per line so even signed i64 coefficients remain legible. */
static void studio_equation(const int64_t*r){
 static const char* const poly[]={"","*n","*C(n,2)","*C(n,3)","*C(n,4)","*C(n,5)"};
 static const char* const rec[]={"*y(n-1)","*y(n-2)"};
 static const char* const conic[]={"","*x","*y","*x^2","*x*y","*y^2"};
 unsigned k=(unsigned)r[0],n=(unsigned)r[2],line=0,at=0,used=0,cap=sizeof state.science_math_equation[0];char*b=state.science_math_equation[0];
 const char* const *basis=k==1?poly:k==2?rec:conic;
 if(k==1)at=math_text(b,at,cap,"y(n) = ");else if(k==2){if(r[5]>1){at=append_signed(b,at,cap,r[5]);at=math_text(b,at,cap,"*");}at=math_text(b,at,cap,"y(n) = ");}
 for(unsigned i=0;i<n;i++)if(r[6+i]||(!i&&k==1&&n==1)){
  int64_t v=r[6+i];uint64_t abs=v<0?(uint64_t)(-(v+1))+1:(uint64_t)v;
  if(used&&used%2==0&&line<2){b=state.science_math_equation[++line];at=0;}
  if(used){at=math_text(b,at,cap,v<0?" - ":" + ");}else if(v<0)at=math_text(b,at,cap,"-");
  if(abs!=1||!basis[i][0])at=append_uint(b,at,cap,abs);else if(basis[i][0]=='*'){at=math_text(b,at,cap,basis[i]+1);used++;continue;}
  at=math_text(b,at,cap,basis[i]);used++;
 }
 if(!used)at=math_text(b,at,cap,"0");if(k==3)math_text(b,at,cap," = 0");
}
static void science_math_result(const int64_t*r,const int64_t*values,unsigned count,int replayed){
 unsigned k=(unsigned)r[0];state.science_math_family=k;state.science_math_result_family=k;state.science_math_status=(unsigned)r[1];state.science_math_certified_replay=(unsigned)replayed;
 copy_bytes(state.science_math_receipt,r,sizeof state.science_math_receipt);studio_canonical(state.science_math_source[k-1],sizeof state.science_math_source[k-1],k,(unsigned)r[3],values,count,0);
 if(r[1]==1){studio_equation(r);studio_notice(replayed?"Saved hypothesis independently recomputed; exact receipt matched.":"Exact relationship on training and held-out observations; not a theorem.");}
 else studio_notice("No unique supported relationship passed the held-out checks. Try another family or edit data.");
 serial("NX15:STUDIO_MATH_RESULT:");serial_num(k);serial(":");serial_num((unsigned)r[1]);serial(":");serial_num((unsigned)r[3]);serial(":");serial_num((unsigned)r[4]);serial("\r\n");
 if(r[1]==1)for(unsigned i=0;i<3;i++)if(state.science_math_equation[i][0]){serial("NX15:STUDIO_EQUATION:");serial(state.science_math_equation[i]);serial("\r\n");}dirty=1;
}
static void science_scan_result(const int64_t r[2][12],const int64_t*values,unsigned count,unsigned train){
 copy_bytes(state.science_scan_receipts,r,sizeof state.science_scan_receipts);studio_canonical(state.science_scan_source,sizeof state.science_scan_source,1,train,values,count,1);
 unsigned p=r[0][1]==1,q=r[1][1]==1;state.science_scan_status=p&&q?2:p||q?1:3;studio_notice(p&&q?"Both families fit. No unique global relationship was selected.":p?"Polynomial fits; recurrence abstains. Inspect Discovery for the equation.":q?"Recurrence fits; polynomial abstains. Inspect Discovery for the equation.":"Neither supported sequence family passed the training/holdout checks.");
 serial("NX15:STUDIO_SCAN_RESULT:");serial_num(p);serial(":");serial_num(q);serial(":");serial_num(train);serial(":");serial_num(count-train);serial("\r\n");dirty=1;
}
static void studio_count(unsigned route,unsigned success){state.scientific_result_selection=route;state.scientific_status=success?1:2;state.scientific_view_mode=1;if(success)state.scientific_run_count++;serial("NX02:STUDIO_RESULT:");serial_num(route);serial(":");serial_num(state.scientific_status);serial(":");serial_num(state.scientific_run_count);serial("\r\n");dirty=1;}
static void studio_discover(void){unsigned k=studio_family();const char*src=studio_source(k);/* math_invalidate does not clear editable data. */math_run((const uint8_t*)src,strn(src));studio_count(4,state.science_math_status==1);}
static void studio_scan(void){const char*src=studio_scan_source();math_scan(src);studio_count(5,state.science_scan_status==1||state.science_scan_status==2);}
static void studio_return(void){state.scientific_selection=state.science_math_editor==SCI_EDIT_SCAN?5:4;state.science_math_editor=0;state.edit_mode=0;state.edit_cursor=0;state.command_mode=0;input_len=0;input_overflow=0;state.term_input[0]=0;if(state.shell_enabled)shell_raise(6);else state.view=6;dirty=1;serial("NX15:STUDIO_EDITOR_RETURN\r\n");}
static int studio_start_editor(unsigned mode,const char*value,const char*instructions){
 if(state.command_mode||state.edit_mode){studio_notice("Finish or cancel the open Terminal editor first.");serial("NX15:STUDIO_EDITOR_BUSY\r\n");return 0;}
 unsigned n=strn(value);if(n>NX_FILE_CAP){studio_notice("Input exceeds native editor capacity.");return 0;}
 if(state.shell_enabled)shell_raise(4);else state.view=4;state.science_math_editor=mode;state.command_mode=1;state.edit_mode=1;input_len=n;state.edit_cursor=n;input_overflow=0;strcopy(state.term_input,value,sizeof state.term_input);reply(instructions);serial("NX15:STUDIO_EDITOR_OPEN:");serial_num(mode);serial("\r\n");dirty=1;return 1;
}
static int studio_path_ok(const char*p){unsigned n=strn(p);if(n<2||n>32||p[0]!='/'||reserved(p))return 0;for(unsigned i=1;i<n;i++){char c=p[i];if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='-'||c=='_'||c=='.'))return 0;}return 1;}
static const char*studio_dataset_path(unsigned k){return state.science_dataset_path[k-1][0]?state.science_dataset_path[k-1]:studio_dataset_default[k];}
static void studio_dataset_import_editor(unsigned k){
 char prompt[96];unsigned at=0,kind,train,count;int expected_present;
 int64_t vals[NX_MATH_MAX_VALUES],expected[NX_MATH_WORDS];const char*src=studio_source(k);
 if(math_parse((const uint8_t*)src,strn(src),&kind,&train,&count,vals,expected,&expected_present)||kind!=k||expected_present)train=studio_dataset_train[k];
 prompt[0]=0;at=append_uint(prompt,at,sizeof prompt,train);at=math_text(prompt,at,sizeof prompt," ");math_text(prompt,at,sizeof prompt,studio_dataset_path(k));
 studio_start_editor(SCI_EDIT_DATASET_IMPORT,prompt,"Enter TRAIN then CSV path. Enter reads observations and runs discovery; Esc returns.");
}
static void science_editor_cancel(void){serial("NX15:STUDIO_EDITOR_CANCELLED\r\n");studio_return();}
static void science_editor_commit(void){unsigned mode=state.science_math_editor,k=studio_family();
 if(input_overflow){math_error(2);studio_notice("Input exceeded the native editor limit; operation refused.");serial("NX19:STUDIO_DATASET_REFUSED\r\n");studio_return();return;}
 if(mode==SCI_EDIT_DATASET_SAVE){
  const char*src=studio_source(k);unsigned kind,train,count;int has_expect;
  int64_t vals[NX_MATH_MAX_VALUES],expected[NX_MATH_WORDS];
  if(!studio_path_ok(state.term_input)||math_parse((const uint8_t*)src,strn(src),&kind,&train,&count,vals,expected,&has_expect)||kind!=k||has_expect||
     !math_dataset_write(k,state.term_input,vals,count)){
   studio_notice("CSV save refused: valid observations and a NEW root filename are required.");serial("NX19:STUDIO_DATASET_SAVE_REFUSED\r\n");
  }else{
   strcopy(state.science_dataset_path[k-1],state.term_input,sizeof state.science_dataset_path[k-1]);
   studio_notice("CSV observations saved; existing files unchanged. Import CSV can run the saved data.");serial("NX19:STUDIO_DATASET_SAVED:");serial(state.term_input);serial("\r\n");
  }
 }else if(mode==SCI_EDIT_DATASET_IMPORT){
  char*p=state.term_input,*t=word(&p),*name=word(&p);while(*p==' ')p++;
  int64_t train;
  if(*p||!parse_i64(t,&train)||train<1||train>64||!studio_path_ok(name)){
   math_error(2);studio_notice("Import refused: enter TRAIN and a valid CSV path.");serial("NX19:STUDIO_DATASET_IMPORT_REFUSED\r\n");studio_count(4,0);
  }else{
   math_dataset_import(k,(unsigned)train,name,"");
   if(state.science_math_status==1||state.science_math_status==2){
    strcopy(state.science_dataset_path[k-1],name,sizeof state.science_dataset_path[k-1]);
    studio_notice(state.science_math_status==1?"CSV imported; exact held-out fit. Save result to persist the certificate.":"CSV imported but no unique supported equation passed. Edit input or choose another dataset.");
    serial("NX19:STUDIO_DATASET_IMPORTED:");serial(name);serial("\r\n");studio_count(4,math_last_valid);
   }else{
    studio_notice("CSV import refused: file missing, grammar invalid, or training/holdout split invalid.");
    serial("NX19:STUDIO_DATASET_IMPORT_REFUSED\r\n");studio_count(4,0);
   }
  }
 }else if(mode==SCI_EDIT_DATA){
  /* Validate family before execution. Retain the user's draft even on refusal. */
  unsigned kind,train,count;int has_expect;int64_t values[NX_MATH_MAX_VALUES],expected[NX_MATH_WORDS];
  strcopy(state.science_math_source[k-1],state.term_input,sizeof state.science_math_source[k-1]);
  if(math_parse((const uint8_t*)state.term_input,input_len,&kind,&train,&count,values,expected,&has_expect)||kind!=k||has_expect){math_error(2);studio_notice("Invalid data or family changed. Edit this draft or use the starter.");studio_count(4,0);}else studio_discover();
 }else if(mode==SCI_EDIT_SCAN){strcopy(state.science_scan_source,state.term_input,sizeof state.science_scan_source);studio_scan();}
 else if(mode==SCI_EDIT_SAVE){
  if(studio_path_ok(state.term_input)&&math_save(state.term_input)){state.science_math_saved=1;strcopy(state.science_math_saved_path,state.term_input,sizeof state.science_math_saved_path);studio_notice("Saved new certificate file. Replay recomputes the relationship and compares its receipt.");serial("NX15:STUDIO_CERTIFICATE_SAVED:");serial(state.science_math_saved_path);serial("\r\n");}
  else{studio_notice("Save refused: choose a new valid root filename; existing files are not overwritten.");serial("NX15:STUDIO_CERTIFICATE_SAVE_REFUSED\r\n");}
 }else if(mode==SCI_EDIT_REPLAY){
  unsigned kind,train,count;int has_expect;int64_t values[NX_MATH_MAX_VALUES],expected[NX_MATH_WORDS];int n=studio_path_ok(state.term_input)&&volume_ready(0)?volume_read(0,state.term_input,file_buffer,NX_FILE_CAP):-1;
  if(n<=0||math_parse(file_buffer,(unsigned)n,&kind,&train,&count,values,expected,&has_expect)||!has_expect){math_error(2);studio_notice("Replay refused: select an existing math-save certificate, not a plain example or program.");serial("NX15:STUDIO_CERTIFICATE_REPLAY_REFUSED\r\n");studio_count(4,0);}
  else{math_run(file_buffer,(unsigned)n);if(math_last_valid&&state.science_math_certified_replay){state.science_math_saved=1;strcopy(state.science_math_saved_path,state.term_input,sizeof state.science_math_saved_path);serial("NX15:STUDIO_CERTIFICATE_REPLAYED:");serial(state.science_math_saved_path);serial("\r\n");studio_count(4,1);}else{serial("NX15:STUDIO_CERTIFICATE_REPLAY_REFUSED\r\n");studio_count(4,0);}}
 }
 studio_return();
}
static int science_discovery_action(unsigned action){unsigned s=state.scientific_selection,k=studio_family();
 if((s==4||s==5)&&(state.command_mode||state.edit_mode)){studio_notice("Finish or cancel the open Terminal editor first.");serial("NX15:STUDIO_EDITOR_BUSY\r\n");return 1;}
 if(s==4){
  if(action>=NX_SCI_MATH_FAMILY&&action<NX_SCI_MATH_FAMILY+3){state.science_math_family=action-NX_SCI_MATH_FAMILY+1;state.science_math_notice[0]=0;state.scientific_view_mode=0;serial("NX15:STUDIO_MATH_FAMILY:");serial_num(state.science_math_family);serial("\r\n");dirty=1;return 1;}
  if(action==NX_SCI_RUN){studio_discover();return 1;}
  if(action==NX_SCI_MATH_EDIT){studio_start_editor(SCI_EDIT_DATA,studio_source(k),"Edit family, TRAIN and values. Arrow/Home/End/Delete; Enter discovers; Esc returns.");return 1;}
  if(action==NX_SCI_MATH_STARTER){state.science_math_source[k-1][0]=0;math_invalidate();studio_notice("Starter restored. Click Discover to run its exact checks.");serial("NX15:STUDIO_MATH_STARTER\r\n");return 1;}
  if(action==NX_SCI_MATH_DATA_SAVE){studio_start_editor(SCI_EDIT_DATASET_SAVE,studio_dataset_default[k],"Choose a NEW root CSV filename. Enter saves current observations; Esc returns.");return 1;}
  if(action==NX_SCI_MATH_DATA_IMPORT){studio_dataset_import_editor(k);return 1;}
  if(action==NX_SCI_MATH_SAVE){if(math_last_valid&&state.science_math_result_family==k&&state.science_math_status==1)studio_start_editor(SCI_EDIT_SAVE,studio_default_path[k],"Choose a NEW root filename. Enter saves certificate; Esc returns. Existing files are not overwritten.");else{studio_notice("Discover a valid relationship in this family before saving.");serial("NX15:STUDIO_CERTIFICATE_SAVE_REFUSED\r\n");}return 1;}
  if(action==NX_SCI_MATH_REPLAY){studio_start_editor(SCI_EDIT_REPLAY,state.science_math_saved_path[0]?state.science_math_saved_path:studio_default_path[k],"Enter an existing math-save certificate path. Enter recomputes and compares its receipt; Esc returns.");return 1;}
 }else if(s==5){if(action==NX_SCI_RUN){studio_scan();return 1;}if(action==NX_SCI_SCAN_EDIT){studio_start_editor(SCI_EDIT_SCAN,studio_scan_source(),"Edit TRAIN and sequence values. Enter tests both families; Esc returns. No unique model assumed.");return 1;}if(action==NX_SCI_SCAN_STARTER){state.science_scan_source[0]=0;math_invalidate();studio_notice("Scan starter restored; click Run scan.");serial("NX15:STUDIO_SCAN_STARTER\r\n");return 1;}}
 return 0;
}
