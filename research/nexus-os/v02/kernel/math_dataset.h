#ifndef NX_MATH_DATASET_H
#define NX_MATH_DATASET_H
/* Strict bounded CSV subset. Integer rows, optional exact header, LF/CRLF,
 * no quoted data, empty cells, blank rows, NUL or comments.
 * Signed coordinates limited to the native exact math service envelope. */
static int dataset_space(uint8_t c){return c==' '||c=='\t';}
static int dataset_header(const uint8_t*p,unsigned n,unsigned cols){
 const char*h=cols==2?"x,y":"value";unsigned i=0;
 while(i<n&&h[i]&&p[i]==(uint8_t)h[i])i++;
 return i==n&&!h[i];
}
static int dataset_number(const uint8_t*p,unsigned n,unsigned*at,int64_t*out){
 unsigned i=*at,magnitude=0,negative=0,digits=0;
 while(i<n&&dataset_space(p[i]))i++;
 if(i<n&&p[i]=='-'){negative=1;i++;}
 while(i<n&&p[i]>='0'&&p[i]<='9'){
  unsigned digit=p[i++]-'0';
  if(magnitude>(1000000u-digit)/10u)return 0;
  magnitude=magnitude*10u+digit;digits++;
 }
 if(!digits)return 0;
 while(i<n&&dataset_space(p[i]))i++;
 *out=negative?-(int64_t)magnitude:(int64_t)magnitude;*at=i;return 1;
}
static int dataset_parse(const uint8_t*p,unsigned n,unsigned cols,int64_t*out,unsigned*count){
 if(!count)return 0;*count=0;
 if(!p||!out||!n||n>NX_FILE_CAP||(cols!=1&&cols!=2))return 0;
 unsigned at=0,rows=0,first=1;
 while(at<n){
  unsigned end=at;while(end<n&&p[end]!='\n'&&p[end]!='\r')end++;
  unsigned next=end;
  if(next<n&&p[next]=='\r'){next++;if(next==n||p[next]!='\n')return 0;}
  if(next<n)next++;
  unsigned width=end-at,idx=0;
  if(!width)return 0;
  if(first&&dataset_header(p+at,width,cols)){first=0;at=next;continue;}
  first=0;
  if((rows+1u)*cols>NX_MATH_MAX_VALUES)return 0;
  for(unsigned j=0;j<cols;j++){
   if(!dataset_number(p+at,width,&idx,&out[rows*cols+j]))return 0;
   if(j+1u<cols){if(idx>=width||p[at+idx]!=',')return 0;idx++;}
  }
  if(idx!=width)return 0;
  rows++;at=next;
 }
 if(!rows)return 0;*count=rows*cols;return 1;
}
#endif
