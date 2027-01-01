/* Native user-space pilot: integer cyclotomic amplitudes, exact terminal
 * distributions, independent finite-grid samples, bounded batches. */
#include "abi.h"

typedef struct { int64_t a,b,c,d; } Amp; /* (a+b sqrt2)+i(c+d sqrt2) */
static Amp add(Amp x,Amp y){return (Amp){x.a+y.a,x.b+y.b,x.c+y.c,x.d+y.d};}
static Amp neg(Amp x){return (Amp){-x.a,-x.b,-x.c,-x.d};}
static Amp mul_i(Amp x){return (Amp){-x.c,-x.d,x.a,x.b};}
static Amp mul_root(Amp x){return (Amp){2*x.b,x.a,2*x.d,x.c};}
static Amp phase_t(Amp x,int dagger){Amp y=mul_i(x);return add(x,dagger?neg(y):y);}
static uint64_t rng_next(uint64_t *s){uint64_t x=*s;x^=x>>12;x^=x<<25;x^=x>>27;*s=x;return x*UINT64_C(2685821657736338717);}
static int sign_root(__int128 a,__int128 b){
    if(!a)return (b>0)-(b<0);
    if(!b)return (a>0)-(a<0);
    if(a>0&&b>0)return 1;
    if(a<0&&b<0)return -1;
    __int128 aa=a*a,bb=2*b*b;
    if(aa==bb)return 0;
    return aa>bb?(a>0?1:-1):(b>0?1:-1);
}
static uint64_t cutoff(int64_t a,int64_t b,unsigned exp){
    /* Floor of exact CDF * 2^32, no floating point. Bound: exp<=20. */
    uint64_t lo=0,hi=UINT64_C(1)<<32;
    __int128 A=(__int128)a*UINT64_C(4294967296),B=(__int128)b*UINT64_C(4294967296);
    while(lo<hi){uint64_t m=lo+((hi-lo+1)>>1);if(sign_root(A-(__int128)m*((uint64_t)1<<exp),B)>=0)lo=m;else hi=m-1;}
    return lo;
}
static int gate_valid(NxGate g,unsigned w){
    if(g.op<NX_H||g.op>NX_CCZ||g.a>=w)return 0;
    if(g.op>=NX_CX&&(g.b>=w||g.b==g.a))return 0;
    if(g.op>=NX_CCX&&(g.c>=w||g.c==g.a||g.c==g.b))return 0;
    return 1;
}
static int wide_distribution(NxJob *j){
    if(j->width<2||j->width>64)return 0;
    unsigned offset=j->kind==1?3:1;
    if(j->ngates!=j->width-1+offset||j->gates[0].op!=NX_H||j->gates[0].a!=0)return 0;
    if(j->kind==1&&(j->gates[1].op!=NX_T||j->gates[1].a!=0||j->gates[2].op!=NX_H||j->gates[2].a!=0))return 0;
    for(unsigned i=1;i<j->width;i++){NxGate g=j->gates[offset+i-1];if(g.op!=NX_CX||g.a||g.b!=i)return 0;}
    j->outcomes=2;j->exp=j->kind==1?2:1;
    j->probs[0]=(NxProb){j->kind==1?2:1,j->kind==1?1:0};j->probs[1]=(NxProb){j->kind==1?2:1,j->kind==1?-1:0};return 1;
}
static int dense_distribution(NxJob *j){
    if(j->width<1||j->width>5)return 0;
    unsigned n=1u<<j->width,h=0;Amp v[NX_OUTCOMES];for(unsigned i=0;i<n;i++)v[i]=(Amp){i==0,0,0,0};
    for(unsigned k=0;k<j->ngates;k++){
        NxGate g=j->gates[k];if(!gate_valid(g,j->width))return 0;
        unsigned a=1u<<g.a,b=g.op>=NX_CX?1u<<g.b:0,c=g.op>=NX_CCX?1u<<g.c:0;
        if(g.op==NX_H){if(++h>20)return 0;for(unsigned i=0;i<n;i++)if(!(i&a)){Amp x=v[i],y=v[i|a];v[i]=add(x,y);v[i|a]=add(x,neg(y));}}
        else if(g.op==NX_T||g.op==NX_TDG){if(++h>20)return 0;for(unsigned i=0;i<n;i++)v[i]=i&a?phase_t(v[i],g.op==NX_TDG):mul_root(v[i]);}
        else if(g.op==NX_X||g.op==NX_Y||g.op==NX_CX||g.op==NX_CCX||g.op==NX_SWAP){
            for(unsigned i=0;i<n;i++){
                unsigned q=i;int apply=0;
                if(g.op==NX_X||g.op==NX_Y){if(!(i&a)){q=i|a;apply=1;}}
                else if(g.op==NX_CX||g.op==NX_CCX){unsigned target=g.op==NX_CX?b:c;if((i&a)&&(g.op==NX_CX||(i&b))&&!(i&target)){q=i|target;apply=1;}}
                else if((i&a)&&!(i&b)){q=(i^a)|b;apply=1;}
                if(apply){Amp x=v[i],y=v[q];v[i]=g.op==NX_Y?neg(mul_i(y)):y;v[q]=g.op==NX_Y?mul_i(x):x;}
            }
        }else for(unsigned i=0;i<n;i++){
            if((g.op==NX_Z&&(i&a))||(g.op==NX_CZ&&(i&a)&&(i&b))||(g.op==NX_CCZ&&(i&a)&&(i&b)&&(i&c)))v[i]=neg(v[i]);
            else if((g.op==NX_S||g.op==NX_SDG)&&(i&a)){v[i]=mul_i(v[i]);if(g.op==NX_SDG)v[i]=neg(v[i]);}
        }
    }
    int64_t A=0,B=0;
    for(unsigned i=0;i<n;i++){Amp x=v[i];NxProb p={x.a*x.a+2*x.b*x.b+x.c*x.c+2*x.d*x.d,2*x.a*x.b+2*x.c*x.d};if(sign_root(p.a,p.b)<0)return 0;j->probs[i]=p;A+=p.a;B+=p.b;}
    if(A!=((int64_t)1<<h)||B)return 0;
    j->outcomes=n;j->exp=h;return 1;
}
int nx_step(NxJob *j){
    if(!j||j->abi!=NX_ABI||(j->kind>2&&j->kind!=NX_KIND_SPARSE)||j->ngates>NX_MAX_GATES||!j->target||j->target>NX_LIMIT||j->done>j->target||!j->seed||!j->rng)return 0;
    uint64_t labels[NX_OUTCOMES];
    if(j->kind==NX_KIND_SPARSE){
#if !defined(NX_HOST) || defined(NX_WITH_RUST)
        if(!nx_sparse_distribution(j->width,j->ngates,j->gates,j->probs,labels,&j->exp,&j->outcomes))return 0;
#else
        /* Legacy host C-only oracle still exercises the original ABI paths. */
        return 0;
#endif
    }else{
        if(!(j->kind?wide_distribution(j):dense_distribution(j)))return 0;
        for(unsigned i=0;i<j->outcomes;i++)labels[i]=j->kind?(i?(j->width==64?UINT64_MAX:((UINT64_C(1)<<j->width)-1)):0):i;
    }
    uint64_t total=0;for(unsigned i=0;i<j->outcomes;i++){if(j->counts[i]>j->done-total)return 0;total+=j->counts[i];}if(total!=j->done)return 0;
    uint64_t cuts[NX_OUTCOMES];int64_t a=0,b=0;for(unsigned i=0;i<j->outcomes;i++){a+=j->probs[i].a;b+=j->probs[i].b;int64_t bound=(int64_t)1<<j->exp;if(a>bound||a< -bound||b>bound||b< -bound)return 0;cuts[i]=cutoff(a,b,j->exp);if(i&&cuts[i]<cuts[i-1])return 0;}
    if(cuts[j->outcomes-1]!=(UINT64_C(1)<<32))return 0;
    uint64_t end=j->target-j->done>NX_BATCH?j->done+NX_BATCH:j->target;
    while(j->done<end){uint64_t u=rng_next(&j->rng)>>32;unsigned out=0;while(u>=cuts[out])out++;j->counts[out]++;uint64_t word=labels[out];j->hash=(j->hash^word)*UINT64_C(1099511628211);j->done++;}
    j->status=j->done==j->target?2:1;return 1;
}
#ifndef NX_HOST
__attribute__((section(".entry"),noreturn)) void user_entry(void){
    NxJob *j=(NxJob*)(uintptr_t)NX_USER_DATA;
    if(j->kind==3){volatile uint64_t *p=(volatile uint64_t*)(uintptr_t)0x400000;volatile uint64_t witness=*p;(void)witness;}
    if(j->kind==4){volatile uint8_t *p=(volatile uint8_t*)((uintptr_t)NX_USER_DATA+4095);*p=0xc3;((void(*)(void))(uintptr_t)p)();}
    int ok=nx_step(j);__asm__ volatile("int $0x80"::"a"(ok?1:0):"memory");for(;;)__asm__ volatile("ud2");
}
#endif
