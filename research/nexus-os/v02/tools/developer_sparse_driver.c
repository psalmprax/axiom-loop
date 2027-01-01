/* Isolated hosted process around the exact freestanding sparse distribution
 * ABI, not a simulator or physical device/guest execution receipt. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef struct {uint8_t op,a,b,c;} Gate;
typedef struct {int64_t a,b;} Prob;
typedef struct {uint32_t width,ngates;Gate gates[64];} Request;
typedef struct {uint32_t exp,outcomes;Prob probs[32];uint64_t labels[32];} Result;
_Static_assert(sizeof(Request)==264,"canonical request ABI");
_Static_assert(sizeof(Result)==776,"canonical result ABI");
extern int nx_sparse_distribution(uint32_t,uint32_t,const Gate*,Prob*,uint64_t*,uint32_t*,uint32_t*);
int main(void){
 Request req;Result r;memset(&r,0xa5,sizeof r);
 if(fread(&req,1,sizeof req,stdin)!=sizeof req||fgetc(stdin)!=EOF||ferror(stdin))return 3;
 if(req.ngates>64||req.width==0||req.width>64)return 4;
 for(uint32_t i=0;i<64;i++){
  const Gate g=req.gates[i];if(i>=req.ngates){if(g.op||g.a||g.b||g.c)return 4;continue;}
  if(g.op<1||g.op>13||g.a>=req.width)return 4;
  if(g.op<9&&(g.b||g.c))return 4;
  if(g.op>=9&&(g.b>=req.width||g.a==g.b))return 4;
  if(g.op>=9&&g.op<12&&g.c)return 4;
  if(g.op>=12&&(g.c>=req.width||g.a==g.c||g.b==g.c))return 4;
 }
 int32_t status=nx_sparse_distribution(req.width,req.ngates,req.gates,r.probs,r.labels,&r.exp,&r.outcomes);
 if(status!=0&&status!=1)return 5;
 if(fwrite(&status,sizeof status,1,stdout)!=1||fwrite(&r,sizeof r,1,stdout)!=1)return 6;
 return 0;
}
