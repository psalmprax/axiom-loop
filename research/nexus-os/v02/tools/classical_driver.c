/* Host bridge for the exact x86_64-unknown-none Rust evaluator archive. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef struct { uint32_t tag,rows,cols,len; int64_t num[16]; uint64_t den[16]; } Classical;
_Static_assert(sizeof(Classical)==272,"classical ABI");
extern int nx_eval_classical(const uint8_t*,uint32_t,Classical*);
int main(void){
    uint8_t source[4097];Classical result;memset(&result,0xA5,sizeof result);
    size_t n=fread(source,1,sizeof source,stdin);if(ferror(stdin))return 4;
    int status=nx_eval_classical(source,(uint32_t)n,&result);
    if(fwrite(&status,sizeof status,1,stdout)!=1||fwrite(&result,sizeof result,1,stdout)!=1)return 5;
    return 0;
}
