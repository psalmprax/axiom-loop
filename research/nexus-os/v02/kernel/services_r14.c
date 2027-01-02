/* Native bounded mathematical hypothesis discovery. The Rust service learns
 * only from the training prefix; acceptance concerns the supplied observations,
 * not a universally quantified mathematical theorem or a physical law. */
#define NX_MATH_WORDS 12u
#define NX_MATH_MAX_VALUES 64u
#define NX_MATH_BOUND 1000000
#include "math_dataset.h"
extern int32_t nx_math_stack_call(uint32_t,uint32_t,const int64_t*,uint32_t,int64_t*);
static int64_t math_last[NX_MATH_WORDS],math_last_values[NX_MATH_MAX_VALUES];
static unsigned math_last_count,math_last_valid;
static const char* const math_names[]={"","poly","recurrence","conic"};
static const char* const math_forms[]={"","y(n)=sum c[k]*C(n,k), n starts at 0","d*y(n)=c0*y(n-1)+c1*y(n-2)","c0+c1*x+c2*y+c3*x^2+c4*x*y+c5*y^2=0"};
static const char* const math_examples[]={"","math-discover poly 4 3 6 11 18 27 38","math-discover recurrence 5 1 1 2 3 5 8 13","math-discover conic 3 0 1 1 3 2 5 3 7 4 9"};
static unsigned math_kind(const char*name){for(unsigned k=1;k<=3;k++)if(same(name,math_names[k]))return k;return 0;}
static void math_invalidate(void){math_last_valid=0;math_last_count=0;
#ifdef NX_SCIENCE_GUI
 science_math_clear();
#endif
}
static void math_clear_ui(void){state.structured_state=0;state.classical_state=0;state.classical_preview[0]=0;}
static void math_error(unsigned code){math_invalidate();math_clear_ui();reply("Math discovery refused: grammar, bounds, or inconsistent saved receipt.");serial("NX14:MATH_REFUSED:");serial_num(code);serial("\r\n");
#ifdef NX_SCIENCE_GUI
 science_math_refused(code);
#endif
}
static int math_white(uint8_t c){return c==' '||c=='\t'||c=='\n'||c=='\r';}
/* Length-bounded tokenizer: no implicit NUL termination or prefix acceptance. */
static int math_token(const uint8_t*src,unsigned len,unsigned*at,char token[32]){
 unsigned i=0;while(*at<len&&math_white(src[*at]))++*at;
 while(*at<len&&!math_white(src[*at])){uint8_t c=src[(*at)++];if(c<33||c>126||i+1>=32)return -1;token[i++]=(char)c;}
 token[i]=0;return i?1:0;
}
static unsigned math_text(char*b,unsigned at,unsigned cap,const char*s){while(*s&&at+1<cap)b[at++]=*s++;b[at]=0;return at;}
static int math_shape(unsigned k,unsigned train,unsigned count,unsigned*hold){unsigned observations=k==3?count/2:count;if(k==3&&count%2)return 0;unsigned minimum=k==1?2:3;if(train<minimum||train>observations||observations-train<2)return 0;*hold=observations-train;return 1;}
static int math_valid_receipt(const int64_t*r,unsigned k,unsigned train,unsigned hold){
 if(r[0]!=(int64_t)k||r[3]!=(int64_t)train||r[4]!=(int64_t)hold)return 0;
 if(r[1]==2){if(r[2]||r[5])return 0;for(unsigned i=6;i<NX_MATH_WORDS;i++)if(r[i])return 0;return 1;}
 if(r[1]!=1||r[2]<1||r[2]>6||r[5]<=0)return 0;
 if(k==1&&(r[5]!=1||(uint64_t)r[2]+1>train))return 0;
 if(k==2&&(r[2]>2||2u*(uint64_t)r[2]+1>train))return 0;
 if(k==3&&(r[5]!=1||(r[2]!=3&&r[2]!=6)||(uint64_t)r[2]>train))return 0;
 for(unsigned i=6+(unsigned)r[2];i<NX_MATH_WORDS;i++)if(r[i])return 0;
 return 1;
}
static void math_page(unsigned page){
 unsigned pages=math_last_valid?1+((unsigned)math_last[2]+1)/2:0;
 if(!page||page>pages){reply("No admitted hypothesis on this page. Run math-discover first.");serial("NX14:MATH_PAGE_REFUSED\r\n");return;}
 char b[160];unsigned cap=sizeof b,k=(unsigned)math_last[0],at=0;
 b[0]=0;at=math_text(b,at,cap,math_names[k]);at=math_text(b,at,cap," hypothesis ");at=append_uint(b,at,cap,page);at=math_text(b,at,cap,"/");at=append_uint(b,at,cap,pages);at=math_text(b,at,cap,": ");
 if(page==1){at=math_text(b,at,cap,math_forms[k]);at=math_text(b,at,cap,"; d=");at=append_signed(b,at,cap,math_last[5]);at=math_text(b,at,cap,"; train=");at=append_uint(b,at,cap,(uint64_t)math_last[3]);at=math_text(b,at,cap,"; held out=");at=append_uint(b,at,cap,(uint64_t)math_last[4]);math_text(b,at,cap," exact. Not a theorem.");}
 else for(unsigned i=(page-2)*2;i<(unsigned)math_last[2]&&i<(page-1)*2;i++){if(i!=(page-2)*2)at=math_text(b,at,cap,"; ");at=math_text(b,at,cap,"c");at=append_uint(b,at,cap,i);at=math_text(b,at,cap,"=");at=append_signed(b,at,cap,math_last[6+i]);}
 reply(b);serial("NX14:MATH_PAGE:");serial_num(page);serial("\r\n");
}
/* Both discovery and portfolio scan share the exact length-bounded parser. */
static unsigned math_parse(const uint8_t*src,unsigned len,unsigned*kind,unsigned*train,unsigned*count,int64_t*values,int64_t*expected,int*has_expect){
 if(!src||!len||len>NX_FILE_CAP)return 1;
 unsigned at=0;char token[32];int64_t tmp;int t;
 *count=0;*has_expect=0;
 if(math_token(src,len,&at,token)!=1||!same(token,"math-discover")||math_token(src,len,&at,token)!=1||!(*kind=math_kind(token))||math_token(src,len,&at,token)!=1||!parse_i64(token,&tmp)||tmp<1||tmp>64)return 2;
 *train=(unsigned)tmp;
 while((t=math_token(src,len,&at,token))==1){
  if(same(token,"expect")){*has_expect=1;for(unsigned i=0;i<NX_MATH_WORDS;i++)if(math_token(src,len,&at,token)!=1||!parse_i64(token,&expected[i]))return 3;if(math_token(src,len,&at,token)!=0)return 3;break;}
  if(*count>=NX_MATH_MAX_VALUES||!parse_i64(token,&tmp)||tmp < -NX_MATH_BOUND||tmp>NX_MATH_BOUND)return 2;values[(*count)++]=tmp;
 }
 return t<0?2:0;
}
static void math_serial_receipt(const char*label,const int64_t*receipt){serial(label);for(unsigned i=0;i<NX_MATH_WORDS;i++){serial(":");signed_serial(receipt[i]);}serial("\r\n");}
static void math_run(const uint8_t*src,unsigned len){
 math_invalidate();math_clear_ui();
 unsigned k,train,count,hold;int64_t values[NX_MATH_MAX_VALUES],receipt[NX_MATH_WORDS]={0},expected[NX_MATH_WORDS];int has_expect;
 unsigned error=math_parse(src,len,&k,&train,&count,values,expected,&has_expect);
 if(error){math_error(error);return;}
 if(!math_shape(k,train,count,&hold)){math_error(2);return;}
 if(nx_math_stack_call(k,train,values,count,receipt)||!math_valid_receipt(receipt,k,train,hold)){math_error(4);return;}
 if(has_expect){if(receipt[1]!=1||!bytes_equal(expected,receipt,sizeof receipt)){math_error(5);return;}serial("NX14:MATH_CERTIFICATE_REPLAYED\r\n");}
 math_serial_receipt("NX14:MATH_DONE",receipt);
#ifdef NX_SCIENCE_GUI
 science_math_result(receipt,values,count,has_expect);
#endif
 if(receipt[1]==2){reply("No admitted equation: ambiguous, outside supported family, arithmetic bound, or holdout mismatch. No model stored.");serial("NX14:MATH_ABSTAIN\r\n");return;}
 copy_bytes(math_last,receipt,sizeof receipt);copy_bytes(math_last_values,values,count*sizeof(int64_t));math_last_count=count;math_last_valid=1;math_page(1);
}
static void math_scan(const char*args){
 math_invalidate();math_clear_ui();
 static char b[NX_FILE_CAP+1];unsigned at=0,cap=sizeof b;b[0]=0;
 if(!*args||strn(args)+21>NX_FILE_CAP){math_error(2);return;}
 at=math_text(b,at,cap,"math-discover poly ");at=math_text(b,at,cap,args);
 unsigned k,train,count,hold;int has_expect;int64_t values[NX_MATH_MAX_VALUES],r[2][NX_MATH_WORDS]={{0}},expected[NX_MATH_WORDS];
 unsigned error=math_parse((const uint8_t*)b,at,&k,&train,&count,values,expected,&has_expect);
 if(error||has_expect||!math_shape(2,train,count,&hold)){math_error(error?error:2);return;}
 for(unsigned j=0;j<2;j++)if(nx_math_stack_call(j+1,train,values,count,r[j])||!math_valid_receipt(r[j],j+1,train,hold)){math_error(4);return;}
 for(unsigned j=0;j<2;j++)math_serial_receipt("NX14:MATH_SCAN_RECEIPT",r[j]);
 unsigned p=r[0][1]==1,q=r[1][1]==1;
 if(p&&q)reply("Poly and recurrence both match exactly; no unique global model. Choose math-discover family to inspect or save.");
 else if(p||q)reply(p?"Poly matches, recurrence abstains. Inspect with math-discover poly. Bounded hypothesis only.":"Recurrence matches, poly abstains. Inspect with math-discover recurrence. Bounded hypothesis only.");
 else reply("Neither supported sequence family fits uniquely on training and held-out observations.");
 serial("NX14:MATH_SCAN:");serial_num(p);serial(":");serial_num(q);serial("\r\n");
#ifdef NX_SCIENCE_GUI
 science_scan_result(r,values,count,train);
#endif
}
static int math_save(const char*path){
 if(!math_last_valid||!*path||reserved(path)||!volume_ready(0)){reply("No admitted hypothesis to save, or invalid/unavailable path.");serial("NX14:MATH_SAVE_REFUSED\r\n");return 0;}
 /* Worst case is less than 960 bytes: 64*9 input chars, 12*21 receipt chars,
  * and <45 header chars. Persist request+result, not a proof of universality. */
 static char b[NX_FILE_CAP+1];unsigned at=0,cap=sizeof b;b[0]=0;
 at=math_text(b,at,cap,"math-discover ");at=math_text(b,at,cap,math_names[(unsigned)math_last[0]]);at=math_text(b,at,cap," ");at=append_uint(b,at,cap,(uint64_t)math_last[3]);
 for(unsigned i=0;i<math_last_count;i++){at=math_text(b,at,cap," ");at=append_signed(b,at,cap,math_last_values[i]);}
 at=math_text(b,at,cap," expect");for(unsigned i=0;i<NX_MATH_WORDS;i++){at=math_text(b,at,cap," ");at=append_signed(b,at,cap,math_last[i]);}
 if(at>=NX_FILE_CAP){reply("Receipt exceeds bounded file capacity.");serial("NX14:MATH_SAVE_REFUSED\r\n");return 0;}
 int r=nxfs_user_create_data((const uint8_t*)path,strn(path),(const uint8_t*)b,at);fs_result(r,"MATH_CERTIFICATE");fs_refresh();return r>=0;
}
/* Persist observations as an ordinary editable native file; never overwrite
 * an existing dataset or receipt implicitly. Import reads raw filesystem
 * bytes (not a truncated visual preview) and invokes the same exact solver. */
static void math_dataset_refuse(void){math_error(2);serial("NX18:DATASET_REFUSED\r\n");}
static int math_dataset_write(unsigned k,const char*path,const int64_t*vals,unsigned count){
 unsigned cols=k==3?2:1;
 if(k<1||k>3||!*path||reserved(path)||!volume_ready(0)||!vals||!count||count>NX_MATH_MAX_VALUES||count%cols)return 0;
 for(unsigned i=0;i<count;i++)if(vals[i]<-NX_MATH_BOUND||vals[i]>NX_MATH_BOUND)return 0;
 static char csv[NX_FILE_CAP+1];unsigned at=0;csv[0]=0;
 at=math_text(csv,at,sizeof csv,cols==2?"x,y\n":"value\n");
 for(unsigned i=0;i<count;i++){
  at=append_signed(csv,at,sizeof csv,vals[i]);
  at=math_text(csv,at,sizeof csv,(i+1)%cols?",":"\n");
 }
 int r=nxfs_user_create_data((const uint8_t*)path,strn(path),(const uint8_t*)csv,at);
 fs_result(r,"MATH_DATASET");fs_refresh();
 if(r<0)return 0;
 serial("NX18:DATASET_SAVED:");serial_num(k);serial(":");serial_num(count/cols);serial(":");serial_num(at);serial("\r\n");
 reply("Saved new dataset CSV. Run math-import FAMILY TRAIN PATH to discover a relationship.");return 1;
}
static void math_dataset_create(unsigned k,const char*path,const char*args){
 math_invalidate();math_clear_ui();
 if(!k||!*path||reserved(path)||!volume_ready(0)){math_dataset_refuse();return;}
 int64_t vals[NX_MATH_MAX_VALUES],v;unsigned count=0,pos=0,n=strn(args);
 char tok[32];int rc;
 while((rc=math_token((const uint8_t*)args,n,&pos,tok))==1){
  if(count>=NX_MATH_MAX_VALUES||!parse_i64(tok,&v)||v<-NX_MATH_BOUND||v>NX_MATH_BOUND){math_dataset_refuse();return;}
  vals[count++]=v;
 }
 if(rc<0||!count||(k==3&&count%2u)){math_dataset_refuse();return;}
 if(!math_dataset_write(k,path,vals,count))serial("NX18:DATASET_REFUSED\r\n");
}
static void math_dataset_revise(unsigned k,const char*old,const char*next,const char*args){
 math_invalidate();math_clear_ui();
 if(!k||!*old||!*next||same(old,next)||reserved(old)||reserved(next)||!volume_ready(0)){math_dataset_refuse();return;}
 static uint8_t prior[NX_FILE_CAP];int n=volume_read(0,old,prior,sizeof prior);
 int64_t vals[NX_MATH_MAX_VALUES];unsigned count=0;
 if(n<=0||(unsigned)n>sizeof prior||!dataset_parse(prior,(unsigned)n,k==3?2:1,vals,&count)){math_dataset_refuse();return;}
 math_dataset_create(k,next,args);
}
static void math_dataset_import(unsigned k,unsigned train,const char*path,const char*cert){
 math_invalidate();math_clear_ui();
 if(!k||!*path||reserved(path)||(*cert&&reserved(cert))||!volume_ready(0)){math_dataset_refuse();return;}
 static uint8_t csv[NX_FILE_CAP];int n=volume_read(0,path,csv,sizeof csv);
 int64_t vals[NX_MATH_MAX_VALUES];unsigned count=0,hold,cols=k==3?2:1;
 if(n<=0||(unsigned)n>sizeof csv||!dataset_parse(csv,(unsigned)n,cols,vals,&count)||!math_shape(k,train,count,&hold)){math_dataset_refuse();return;}
 static char source[NX_FILE_CAP+1];unsigned at=0;source[0]=0;
 at=math_text(source,at,sizeof source,"math-discover ");at=math_text(source,at,sizeof source,math_names[k]);
 at=math_text(source,at,sizeof source," ");at=append_uint(source,at,sizeof source,train);
 for(unsigned i=0;i<count;i++){at=math_text(source,at,sizeof source," ");at=append_signed(source,at,sizeof source,vals[i]);}
 serial("NX18:DATASET_IMPORTED:");serial_num(k);serial(":");serial_num(train);serial(":");serial_num(count/cols);serial(":");serial_num((unsigned)n);serial("\r\n");
 math_run((const uint8_t*)source,at);
 if(*cert){int saved=math_save(cert);serial(saved?"NX18:DATASET_CERTIFICATE_SAVED\r\n":"NX18:DATASET_CERTIFICATE_REFUSED\r\n");}
}
static int r14_command(const char*cmd,const char*path,char*p){
 if(same(cmd,"math-dataset")){unsigned k=math_kind(path);char*name=word(&p);while(*p==' ')p++;math_dataset_create(k,name,p);return 1;}
 if(same(cmd,"math-dataset-revise")){unsigned k=math_kind(path);char*old=word(&p),*next=word(&p);while(*p==' ')p++;math_dataset_revise(k,old,next,p);return 1;}
 if(same(cmd,"math-import")){unsigned k=math_kind(path);int64_t train;char*t=word(&p),*name=word(&p),*cert=word(&p);while(*p==' ')p++;
  if(*p||!parse_i64(t,&train)||train<1||train>64){math_dataset_refuse();return 1;}
  math_dataset_import(k,(unsigned)train,name,cert);return 1;}
 if(same(cmd,"math-data-help")){if(*path||*p){math_dataset_refuse();return 1;}
  reply("CSV: math-dataset FAMILY PATH VALUES; math-dataset-revise FAMILY OLD NEW VALUES; math-import FAMILY TRAIN PATH [CERT].");serial("NX18:DATASET_HELP\r\n");return 1;}
 if(same(cmd,"math-discoveries")){if(*path||*p){math_error(2);return 1;}reply("CSV workflows: math-data-help. Hypotheses: math-discover FAMILY TRAIN VALUES; math-result PAGE; math-example FAMILY PATH; math-save PATH; math-scan sequence.");serial("NX14:MATH_CATALOG:3\r\n");return 1;}
 if(same(cmd,"math-scan")){if(!same(path,"sequence")){math_error(2);return 1;}math_scan(p);return 1;}
 if(same(cmd,"math-result")){int64_t page;if(*p||!parse_i64(path,&page)||page<1||page>4){math_page(0);}else math_page((unsigned)page);return 1;}
 if(same(cmd,"math-save")){if(*p){reply("Usage: math-save PATH");serial("NX14:MATH_SAVE_REFUSED\r\n");}else math_save(path);return 1;}
 if(same(cmd,"math-example")){unsigned k=math_kind(path);char*name=word(&p);while(*p==' ')p++;if(!k||!*name||*p||reserved(name)||!volume_ready(0)){math_error(2);return 1;}const char*source=math_examples[k];fs_result(nxfs_user_create_data((const uint8_t*)name,strn(name),(const uint8_t*)source,strn(source)),"MATH_EXAMPLE");fs_refresh();return 1;}
 if(!same(cmd,"math-discover"))return 0;
 if(!*path||!*p||strn(path)+strn(p)+15>NX_FILE_CAP){math_error(2);return 1;}
 static char b[NX_FILE_CAP+1];unsigned at=0,cap=sizeof b;b[0]=0;at=math_text(b,at,cap,"math-discover ");at=math_text(b,at,cap,path);at=math_text(b,at,cap," ");at=math_text(b,at,cap,p);math_run((const uint8_t*)b,at);return 1;
}
