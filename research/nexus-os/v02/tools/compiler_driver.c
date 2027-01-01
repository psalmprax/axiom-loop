/* Host bridge for the exact x86_64-unknown-none Rust compiler archive.
 * The tested compiler itself has no hosted OS dependencies. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct {uint8_t op,a,b,c;} Gate;
typedef struct {uint32_t width,ngates,original_ngates,rewrites;uint64_t copies;Gate gates[64];} Compiled;
_Static_assert(sizeof(Compiled)==280,"compiled ABI");
extern int nx_compile_nq(const uint8_t*,uint32_t,Compiled*,uint32_t);
int main(int argc,char **argv){
    uint8_t source[4097];
    Compiled result;
    memset(&result,0xA5,sizeof result);
    if(argc!=2)return 3;
    size_t n=fread(source,1,sizeof source,stdin);
    if(ferror(stdin))return 4;
    uint32_t opt=(uint32_t)strtoul(argv[1],NULL,10);
    int status=nx_compile_nq(source,(uint32_t)n,&result,opt);
    if(fwrite(&status,sizeof status,1,stdout)!=1||fwrite(&result,sizeof result,1,stdout)!=1)return 5;
    return 0;
}
