/* Host replay of the actual freestanding service archive; not guest/QEMU. */
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
extern int32_t nx_math_discover(uint32_t,uint32_t,const int64_t*,uint32_t,int64_t*);
extern int32_t nx_math_replay(uint32_t,uint32_t,const int64_t*,uint32_t,const int64_t*);
int main(void){
    uint32_t k,t,n;
    while(scanf("%"SCNu32" %"SCNu32" %"SCNu32,&k,&t,&n)==3){
        if(n>128)return 2;
        int64_t v[128]={0},r[12];for(unsigned j=0;j<12;j++)r[j]=123456789;
        for(uint32_t j=0;j<n;j++)if(scanf("%"SCNd64,&v[j])!=1)return 3;
        int rc=nx_math_discover(k,t,v,n,r);
        /* Replay valid certificates and a poisoned coefficient. */
        int replay=nx_math_replay(k,t,v,n,r);
        int64_t temp=r[6];r[6]=(temp==INT64_MAX?temp-1:temp+1);
        int bad=nx_math_replay(k,t,v,n,r);r[6]=temp;
        printf("%d %d %d",rc,replay,bad);
        for(unsigned j=0;j<12;j++)printf(" %"PRId64,r[j]);
        putchar('\n');
    }return feof(stdin)?0:4;
}
