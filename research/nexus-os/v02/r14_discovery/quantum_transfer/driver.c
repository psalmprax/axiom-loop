/* Host driver linked to the identical freestanding R14 service archive.
 * No replacement math or algorithm implementation. */
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
typedef struct {uint32_t version,kind,count,reserved;int64_t values[16];} NxAlgorithmResult;
_Static_assert(sizeof(NxAlgorithmResult)==144,"ABI");
extern uint32_t nx_eval_algorithm(const uint8_t*,size_t,NxAlgorithmResult*);
extern int32_t nx_math_discover(uint32_t,uint32_t,const int64_t*,uint32_t,int64_t*);
extern int32_t nx_math_replay(uint32_t,uint32_t,const int64_t*,uint32_t,const int64_t*);
int main(void) {
    char line[4096];
    while (fgets(line,sizeof(line),stdin)) {
        if (line[0]=='A'&&line[1]==' ') {
            size_t len=strcspn(line+2,"\r\n");
            NxAlgorithmResult r={0};
            int rc=nx_eval_algorithm((const uint8_t *)(line+2),len,&r);
            printf("%d %u %u %u %u",rc,r.version,r.kind,r.count,r.reserved);
            for(unsigned j=0;j<16;j++) printf(" %"PRId64,r.values[j]);
            putchar('\n');
        } else if (line[0]=='M'&&line[1]==' ') {
            uint32_t k,t,n;
            int at=0;
            if(sscanf(line+2,"%u %u %u%n",&k,&t,&n,&at)!=3 || n>64) return 2;
            char *s=line+2+at;
            int64_t values[64]={0},r[12];for(unsigned j=0;j<12;j++)r[j]=123456789;
            for(uint32_t j=0;j<n;j++){
                errno=0;char *e=NULL;values[j]=strtoll(s,&e,10);
                if(errno || s==e)return 3;
                s=e;
            }
            int rc=nx_math_discover(k,t,values,n,r);
            int replay=nx_math_replay(k,t,values,n,r);
            int64_t orig=r[6];r[6]=(orig==INT64_MAX?orig-1:orig+1);
            int bad=nx_math_replay(k,t,values,n,r);r[6]=orig;
            printf("%d %d %d",rc,replay,bad);
            for(unsigned j=0;j<12;j++)printf(" %"PRId64,r[j]);
            putchar('\n');
        } else return 4;
    }
    return feof(stdin)?0:5;
}
