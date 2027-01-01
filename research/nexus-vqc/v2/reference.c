#include <stdint.h>
#include <stddef.h>
/* Inputs from validated test setup; range validation and actual materialization. */
int flat_map(uint8_t *v,size_t n,const uint8_t *map) {
    for(size_t i=0;i<n;++i){if(v[i]>=6)return 0;v[i]=map[v[i]];}
    return 1;
}
int flat_copy_map(const uint8_t *v,uint8_t *out,size_t n,const uint8_t *map) {
    for(size_t i=0;i<n;++i){if(v[i]>=6)return 0;out[i]=map[v[i]];}
    return 1;
}
int flat_measure(uint8_t *v,const uint8_t *tape,size_t n,uint64_t *one) {
    uint64_t k=0;
    for(size_t i=0;i<n;++i){uint8_t s=v[i],b=tape[i];if(s>=6||b>1)return 0;s=s<2?s:b;v[i]=s;k+=s;}
    *one=k;return 1;
}
int flat_bell_measure(uint8_t *v,const uint8_t *tape,size_t pairs,uint64_t *hist) {
    uint64_t h[4]={0};
    for(size_t i=0;i<pairs;++i){uint8_t b=tape[i],s=v[i*2];if(s<6||s>9||v[i*2+1]!=10||b>1)return 0;uint8_t c=b^((s-6)&1);v[i*2]=b;v[i*2+1]=c;h[2*b+c]++;}
    for(int i=0;i<4;i++)hist[i]=h[i];
    return 1;
}
