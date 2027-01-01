/* Native file service and bounded terminal/compiler integration. This is a
 * trusted kernel service, not a POSIX shell or arbitrary executable loader. */
static NxProcess app_process;
static uint8_t file_buffer[NX_FILE_CAP+1];
static unsigned shift_down;
static uint32_t input_len;static unsigned input_overflow;
static const char example_program[]="quantum fn sample()->bits[3]{ q=qubits[3](); H(q[0]); Z(q[2]); H(q[0]); X(q[1]); X(q[1]); H(q[0]); CX(q[0],q[2]); return measure(q);}";
static unsigned strn(const char*s){unsigned n=0;if(s)while(s[n])n++;return n;}
static int same(const char*a,const char*b){while(*a&&*b&&*a==*b){a++;b++;}return *a==*b;}
static int bytes_equal(const void*a,const void*b,unsigned n){const uint8_t*x=a,*y=b;while(n--)if(*x++!=*y++)return 0;return 1;}
static void strcopy(char*d,const char*s,unsigned cap){unsigned i=0;if(cap){while(i+1<cap&&s[i]){d[i]=s[i];i++;}d[i]=0;}}
static void reply(const char*s){strcopy(state.term_reply,s,sizeof(state.term_reply));dirty=1;}
static int reserved(const char*s){return same(s,NX_OPT_PATH);}
static const char* fs_error(int e){switch(e){case -1:return "Invalid path, payload, or request.";case -2:return "Filesystem unformatted.";case -3:return "Corrupt filesystem: refused.";case -4:return "Storage IO failed.";case -5:return "File not found.";case -6:return "File already exists.";case -7:return "Filesystem full.";case -8:return "File exceeds buffer.";default:return "File service refused request.";}}
static void fs_result(int r,const char*what){if(r<0){if(r==-4||r==-9)state.fs_ready=0;reply(fs_error(r));serial("NX02:FILE_REFUSED:");serial(what);serial("\r\n");}else{reply("File operation completed.");serial("NX02:FILE_OK:");serial(what);serial("\r\n");}}
static int file_read(const char*path){int n=nxfs_read((const uint8_t*)path,strn(path),file_buffer,NX_FILE_CAP);if(n>=0){state.file_len=(unsigned)n;unsigned k=(unsigned)n<sizeof(state.file_preview)-1?(unsigned)n:sizeof(state.file_preview)-1;for(unsigned i=0;i<k;i++){uint8_t v=file_buffer[i];state.file_preview[i]=(v>=32&&v<=126)?(char)v:' ';}state.file_preview[k]=0;}return n;}
static void fs_refresh(void){state.file_count=0;state.file_len=0;state.file_preview[0]=0;if(!state.fs_ready)return;for(unsigned i=0;i<NX_FILE_COUNT;i++){uint8_t path[33];int n=nxfs_list(i,path,32);if(n==-4||n==-9){state.fs_ready=0;state.file_count=0;break;}if(n<0)break;if(n>32)nx_panic("filesystem list ABI");path[n]=0;if(reserved((char*)path))continue;strcopy(state.file_names[state.file_count++],(char*)path,33);}if(state.file_selected>=state.file_count)state.file_selected=0;if(state.file_count)file_read(state.file_names[state.file_selected]);dirty=1;}
static void file_select(unsigned i){if(i<state.file_count){state.file_selected=i;file_read(state.file_names[i]);dirty=1;serial("NX02:FILE_SELECTED:");serial_num(i);serial("\r\n");}}
static int create_file(const char*path){if(reserved(path))return -1;if(state.file_count>=7)return -7;return nxfs_create((const uint8_t*)path,strn(path));}
static int write_file(const char*path,const char*contents){if(reserved(path))return -1;return nxfs_write((const uint8_t*)path,strn(path),(const uint8_t*)contents,strn(contents));}
static int validate_compiled(const NxCompiled*c,uint64_t*shots){if(c->width<1||c->width>64||c->ngates>NX_MAX_GATES||c->original_ngates>NX_MAX_GATES||c->ngates>c->original_ngates||c->copies>250000)return 0;unsigned exp=0;for(unsigned i=0;i<c->ngates;i++){NxGate g=c->gates[i];if(g.op<NX_H||g.op>NX_CCZ||g.a>=c->width||(g.op>=NX_CX&&(g.b>=c->width||g.b==g.a))||(g.op>=NX_CCX&&(g.c>=c->width||g.c==g.a||g.c==g.b)))return 0;if(g.op==NX_H||g.op==NX_T||g.op==NX_TDG)exp++;}if(exp>20)return 0;*shots=c->copies?c->copies:4096;return 1;}
static int execute_compiled(const NxCompiled*c,uint64_t shots,NxJob*out){NxJob j={.abi=NX_ABI,.kind=c->width<=5?0:NX_KIND_SPARSE,.width=c->width,.ngates=c->ngates,.target=shots,.seed=42,.rng=42,.hash=UINT64_C(14695981039346656037),.cookie=app_process.canary};copy_bytes(j.gates,c->gates,sizeof(j.gates));if(!user_copy(&app_process,NX_USER_DATA,&j,sizeof(j),1))return 0;for(unsigned i=0;i<(shots+NX_BATCH-1)/NX_BATCH;i++){if(!checked_invoke(&app_process))return 0;state.switches++;}if(!user_copy(&app_process,NX_USER_DATA,out,sizeof(*out),0)||out->status!=2||out->done!=shots)return 0;return 1;}
/* The bounded compiler is recursive until its exact rewrite normal form. Persist
 * the last tested complete descriptor pair, source fingerprint and decision. The
 * fingerprint is a cache key (not authentication); descriptor bytes must match.
 * CRC-protected filesystem and reserved command namespace protect normal use.
 * On resume we still compile and execute the chosen program, but skip duplicate
 * original-vs-candidate test executions. No arbitrary global optimization claim. */
typedef struct {uint64_t magic,source_hash,shots,result_hash;uint32_t version,source_len,decision,tests;uint8_t identity[32];NxCompiled baseline,candidate;uint64_t seal;} OptRecord;
_Static_assert(sizeof(OptRecord)<=NX_FILE_CAP,"optimization receipt fits reserved file");
#define NX_OPT_MAGIC UINT64_C(0x4e584f5054303031)
static uint64_t opt_seal(const OptRecord*r){return nx_source_hash((const uint8_t*)r,offsetof(OptRecord,seal));}
static int opt_cached(OptRecord*r,uint64_t hash,unsigned len,uint64_t shots,const NxCompiled*a,const NxCompiled*b){int n=nxfs_read((const uint8_t*)NX_OPT_PATH,strn(NX_OPT_PATH),(uint8_t*)r,sizeof(*r));return n==(int)sizeof(*r)&&r->magic==NX_OPT_MAGIC&&r->version==1&&r->source_hash==hash&&r->source_len==len&&r->shots==shots&&bytes_equal(r->identity,nx_opt_identity,32)&&(r->decision==1||r->decision==2)&&((r->decision==1&&r->tests==2&&a->width<=5&&b->ngates<a->ngates)||(r->decision==2&&(r->tests==1||r->tests==2)))&&bytes_equal(&r->baseline,a,sizeof(*a))&&bytes_equal(&r->candidate,b,sizeof(*b))&&r->seal==opt_seal(r);}
static int opt_save(OptRecord*r){r->seal=opt_seal(r);int n=nxfs_read((const uint8_t*)NX_OPT_PATH,strn(NX_OPT_PATH),file_buffer,NX_FILE_CAP);if(n==-5&&nxfs_create((const uint8_t*)NX_OPT_PATH,strn(NX_OPT_PATH))!=1)return 0;return nxfs_write((const uint8_t*)NX_OPT_PATH,strn(NX_OPT_PATH),(const uint8_t*)r,sizeof(*r))==1;}
static void run_file(const char*path){if(reserved(path)){reply("Reserved optimizer checkpoint is not executable.");return;}int n=nxfs_read((const uint8_t*)path,strn(path),file_buffer,NX_FILE_CAP);NxCompiled a,b;uint64_t shots_a,shots_b;state.app_state=1;dirty=1;if(n<=0||nx_compile_nq(file_buffer,(uint32_t)n,&a,0)||nx_compile_nq(file_buffer,(uint32_t)n,&b,1)||!validate_compiled(&a,&shots_a)||!validate_compiled(&b,&shots_b)||shots_a!=shots_b||a.width!=b.width||a.copies!=b.copies){state.app_state=3;reply("Source rejected: grammar or guest execution budget.");serial("NX02:SOURCE_REFUSED\r\n");return;}
    uint64_t hash=nx_source_hash(file_buffer,(uint32_t)n);OptRecord rec;NxJob selected,base,candidate;int cached=opt_cached(&rec,hash,(unsigned)n,shots_a,&a,&b);unsigned chosen=a.ngates;
    if(cached){const NxCompiled*c=rec.decision==1?&b:&a;state.opt_reused++;state.opt_trials=rec.tests;chosen=c->ngates;if(!execute_compiled(c,shots_a,&selected)||selected.hash!=rec.result_hash){state.app_state=3;reply("Cached outcome failed independent execution; refused.");serial("NX02:APP_REJECTED\r\n");return;}serial("NX02:OPT_REUSED:");serial_num(rec.tests);serial("\r\n");}
    else{if(!execute_compiled(&a,shots_a,&base)){state.app_state=3;reply("Native executor refused source support or arithmetic bound.");serial("NX02:APP_REJECTED\r\n");return;}selected=base;zero_bytes(&rec,sizeof(rec));rec.magic=NX_OPT_MAGIC;rec.version=1;rec.source_hash=hash;rec.source_len=(unsigned)n;rec.shots=shots_a;rec.baseline=a;rec.candidate=b;rec.decision=2;rec.tests=1;copy_bytes(rec.identity,nx_opt_identity,32);
       if(a.width<=5&&b.ngates<a.ngates){rec.tests++;if(execute_compiled(&b,shots_a,&candidate)&&nx_job_equivalent(&base,&candidate)){selected=candidate;chosen=b.ngates;rec.decision=1;state.opt_promoted++;serial("NX02:OPT_PROMOTED:");serial_num(a.ngates);serial(":");serial_num(b.ngates);serial(":");serial_num(rec.tests);serial("\r\n");}else{state.opt_rejected++;serial("NX02:OPT_RETAINED\r\n");}}
       else{state.opt_rejected++;serial("NX02:OPT_RETAINED\r\n");}rec.result_hash=selected.hash;state.opt_trials=rec.tests;if(!opt_save(&rec))serial("NX02:OPT_CHECKPOINT_REFUSED\r\n");else serial("NX02:OPT_CHECKPOINT_SAVED\r\n");
    }
    state.app_state=2;state.app_width=selected.width;state.app_gates=chosen;state.app_original_gates=a.ngates;state.app_shots=selected.done;state.app_hash=selected.hash;reply(cached?"File program executed in ring 3; verified optimization checkpoint reused.":"File program executed in ring 3; bounded exact optimization completed.");serial("NX02:APP_DONE:");serial_num(selected.width);serial(":");serial_num(chosen);serial(":");serial_num(selected.done);serial(":");serial_num(selected.hash);serial("\r\n");serial("NX02:APP_COUNTS:");serial_num(selected.outcomes);for(unsigned i=0;i<selected.outcomes;i++){serial(":");serial_num(selected.counts[i]);}serial("\r\n");fs_refresh();dirty=1;
}
static void qec_probe(void){static QecWide scratch[256];uint8_t decisions[64],other[64];QecLocation loc[7];QecAlternative alt[7];const uint32_t masks[]={65,3,6,12,24,48,32};for(unsigned i=0;i<7;i++){loc[i]=(QecLocation){i,1,16};alt[i]=(QecAlternative){masks[i],0,1};}QecResult fast,slow,span;
    if(nx_qec_exact(6,1,loc,7,alt,7,scratch,256,decisions,64,&fast)||nx_qec_exact_dense(6,1,loc,7,alt,7,scratch,256,other,64,&slow)||fast.failure.lo!=122956||fast.failure.hi||fast.denominator.lo!=268435456||fast.denominator.hi||!bytes_equal(decisions,other,64)||fast.failure.lo!=slow.failure.lo||fast.failure.hi!=slow.failure.hi||fast.denominator.lo!=slow.denominator.lo||fast.denominator.hi!=slow.denominator.hi||fast.state_visits>slow.state_visits)nx_panic("QEC exact oracle");
    if(nx_qec_exact_span(6,1,loc,7,alt,7,scratch,256,decisions,64,&span)||span.failure.lo!=fast.failure.lo||span.failure.hi!=fast.failure.hi||span.denominator.lo!=fast.denominator.lo||span.denominator.hi!=fast.denominator.hi||!bytes_equal(decisions,other,64)||span.state_visits>=slow.state_visits)nx_panic("QEC span oracle");
    state.qec_verified=1;state.qec_failure=fast.failure.lo;state.qec_denominator=fast.denominator.lo;state.qec_fast_visits=span.state_visits;state.qec_dense_visits=slow.state_visits;serial("NX02:RUST_QEC_TERMINAL_PASS:");serial_num(fast.failure.lo);serial(":");serial_num(fast.denominator.lo);serial(":");serial_num(span.state_visits);serial(":");serial_num(slow.state_visits);serial(":");serial_num(fast.state_visits);serial("\r\n");
}
static void service_boot(void){app_process=make_process();if(app_process.root==processes[0].root||app_process.data==processes[0].data)nx_panic("app process isolation");NxJob bad={.abi=2,.kind=5,.width=65,.target=1,.seed=42,.rng=42,.cookie=app_process.canary};if(!user_copy(&app_process,NX_USER_DATA,&bad,sizeof(bad),1)||checked_invoke(&app_process))nx_panic("invalid executable accepted");serial("NX02:INVALID_EXEC_REFUSED\r\n");qec_probe();int r=nxfs_mount();if(r==-2){r=nxfs_format();if(r==1)r=nxfs_mount();}state.fs_ready=r==1;if(!state.fs_ready){reply("Persistent filesystem unavailable; no reformat of corrupt media.");serial("NX02:FS_UNAVAILABLE\r\n");return;}
    if(nxfs_create((const uint8_t*)"/../bad",7)>=0||nxfs_write((const uint8_t*)"/oversize",9,file_buffer,NX_FILE_CAP+1)>=0||nx_fs_write_sector(2,file_buffer)||nx_fs_read_sector(37,file_buffer))nx_panic("FS capability rejection");
    serial("NX02:RUST_FS_MOUNT_PASS\r\n");serial("NX02:FS_NEGATIVE_PASS\r\n");fs_refresh();reply("Enter command mode with Enter: help, ls, create, write, read, rename, delete, example, run.");
}
static char* word(char**p){while(**p==' ')(*p)++;char*r=*p;while(**p&&**p!=' ')(*p)++;if(**p){**p=0;(*p)++;}return r;}
static void execute_command(void){if(input_overflow){reply("Command too long; refused without executing truncated input.");serial("NX02:COMMAND_REFUSED:OVERFLOW\r\n");state.command_mode=0;input_len=0;input_overflow=0;state.term_input[0]=0;return;}char*p=state.term_input;char*cmd=word(&p);char*path=word(&p);while(*p==' ')p++;state.command_mode=0;
    int no_arg=same(cmd,"help")||same(cmd,"qec")||same(cmd,"ls")||same(cmd,"mount");
    int one_arg=same(cmd,"create")||same(cmd,"read")||same(cmd,"delete")||same(cmd,"example")||same(cmd,"run");
    if((no_arg&&(*path||*p))||(one_arg&&(!*path||*p))||(same(cmd,"write")&&!*path)){reply("Invalid command argument count.");serial("NX02:COMMAND_REFUSED:ARITY\r\n");goto finished;}
    if(same(cmd,"help")){reply("ls | create PATH | write PATH TEXT | read PATH | rename PATH NEW | delete PATH | example PATH | run PATH | qec");}
    else if(same(cmd,"qec")){reply(state.qec_verified?"Exact Rust terminal-memory QEC probe verified; not physical circuit fault tolerance.":"QEC probe unavailable.");}
    else if(same(cmd,"mount")){state.fs_ready=nxfs_mount()==1;fs_refresh();reply(state.fs_ready?"Existing filesystem mounted.":"Mount refused; no destructive reformat.");}
    else if(!state.fs_ready)reply("File service unavailable. Try mount.");
    else if(same(cmd,"ls")){fs_refresh();reply("Directory refreshed. Press 6 for the native file manager.");serial("NX02:FILE_LIST:");serial_num(state.file_count);serial("\r\n");}
    else if(same(cmd,"create")){fs_result(create_file(path),"CREATE");fs_refresh();}
    else if(same(cmd,"write")){fs_result(write_file(path,p),"WRITE");fs_refresh();}
    else if(same(cmd,"read")){int r=reserved(path)?-1:file_read(path);fs_result(r,"READ");if(r>=0){serial("NX02:FILE_READ:");serial_num((unsigned)r);serial(":");serial_num(nx_source_hash(file_buffer,(uint32_t)r));serial("\r\n");}}
    else if(same(cmd,"rename")){char*newp=word(&p);while(*p==' ')p++;fs_result(!*path||!*newp||*p||reserved(path)||reserved(newp)?-1:nxfs_rename((const uint8_t*)path,strn(path),(const uint8_t*)newp,strn(newp)),"RENAME");fs_refresh();}
    else if(same(cmd,"delete")){fs_result(reserved(path)?-1:nxfs_delete((const uint8_t*)path,strn(path)),"DELETE");fs_refresh();}
    else if(same(cmd,"example")){int r=create_file(path);if(r==1)r=write_file(path,example_program);fs_result(r,"EXAMPLE");fs_refresh();}
    else if(same(cmd,"run"))run_file(path);
    else reply("Unknown command. Type help.");
finished:
    input_len=0;input_overflow=0;state.term_input[0]=0;dirty=1;
}
/* PS/2 set-1 ASCII input, deliberately bounded. Only terminal edit mode owns
 * ordinary keystrokes; original workspace and recovery keys remain available. */
static int service_keyboard(unsigned sc){if(sc==0x2a||sc==0x36){shift_down=1;return 1;}if(sc==0xaa||sc==0xb6){shift_down=0;return 1;}if(sc>=0x80)return 1;if(state.view!=4||state.overlay)return 0;if(!state.command_mode){if(sc==0x1c){state.command_mode=1;input_len=0;input_overflow=0;state.term_input[0]=0;dirty=1;serial("NX02:COMMAND_READY\r\n");return 1;}return 0;}
    if(sc==1){state.command_mode=0;input_len=0;input_overflow=0;state.term_input[0]=0;dirty=1;return 1;}if(sc==0x1c){execute_command();return 1;}if(sc==0x0e){if(input_len)state.term_input[--input_len]=0;dirty=1;return 1;}
    static const char normal[128]={[2]='1',[3]='2',[4]='3',[5]='4',[6]='5',[7]='6',[8]='7',[9]='8',[10]='9',[11]='0',[12]='-',[13]='=',[16]='q',[17]='w',[18]='e',[19]='r',[20]='t',[21]='y',[22]='u',[23]='i',[24]='o',[25]='p',[26]='[',[27]=']',[30]='a',[31]='s',[32]='d',[33]='f',[34]='g',[35]='h',[36]='j',[37]='k',[38]='l',[39]=';',[40]='\'',[41]='`',[43]='\\',[44]='z',[45]='x',[46]='c',[47]='v',[48]='b',[49]='n',[50]='m',[51]=',',[52]='.',[53]='/',[57]=' '};
    static const char shifted[128]={[2]='!',[3]='@',[4]='#',[5]='$',[6]='%',[7]='^',[8]='&',[9]='*',[10]='(',[11]=')',[12]='_',[13]='+',[26]='{',[27]='}',[39]=':',[40]='"',[41]='~',[43]='|',[51]='<',[52]='>',[53]='?'};
    char c=sc<128?normal[sc]:0;if(shift_down&&c>='a'&&c<='z')c=(char)(c-'a'+'A');else if(shift_down&&sc<128&&shifted[sc])c=shifted[sc];if(c){if(input_len+1<sizeof(state.term_input)&&!input_overflow){state.term_input[input_len++]=c;state.term_input[input_len]=0;dirty=1;}else{input_overflow=1;reply("Input too long; Enter refuses or Esc clears.");}}return 1;
}
