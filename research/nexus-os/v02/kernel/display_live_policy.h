#ifndef NX_DISPLAY_LIVE_POLICY_H
#define NX_DISPLAY_LIVE_POLICY_H
#include <stdint.h>
#include <stddef.h>
/* Guest accepts only a bounded single-display mode; exact pixel dimensions
 * (including non-multiples of eight) are admitted only after device readback. */
#define NX_LIVE_MAX_W 3840u
#define NX_LIVE_MAX_H 2160u
static int nx_live_dims(unsigned w,unsigned h,unsigned mw,unsigned mh,uint64_t room){
    return w>=640&&h>=480&&w<=NX_LIVE_MAX_W&&h<=NX_LIVE_MAX_H&&w<=mw&&h<=mh&&
           (uint64_t)w*h*4<=room;
}
static int nx_live_span(uint64_t a,uint64_t n){
    return a>=UINT64_C(0x80000000)&&a<UINT64_C(0x100000000)&&n&&!(a&4095)&&!(n&4095)&&n<=UINT64_C(0x100000000)-a;
}
static int nx_live_intersect(uint64_t a,uint64_t n,uint64_t b,uint64_t m){
    return n&&m&&a<b+m&&b<a+n;
}
static int nx_live_readback(unsigned w,unsigned h,unsigned rw,unsigned rh,unsigned stride,
                            unsigned bpp,unsigned rm,unsigned gm,unsigned bm,uint64_t offset,uint64_t room,unsigned *fmt){
    if(w!=rw||h!=rh||bpp!=32||stride%4||stride/4<w||stride/4>16384||
       offset%4||offset>room||(uint64_t)stride*h>room-offset||gm!=0xff00)return 0;
    if(rm==0xff0000&&bm==0xff)*fmt=1;
    else if(rm==0xff&&bm==0xff0000)*fmt=0;
    else return 0;
    return 1;
}
static int nx_live_eq(const char*s,const char*t){while(*s&&*s==*t){s++;t++;}return *s==*t;}
/* Control RPC token with optional ASCII spaces only. */
static int nx_live_control(const char*s,const char*t){
    while(*t&&*t==*s){s++;t++;}
    if(*t)return 0;
    while(*s==' ')s++;
    return !*s;
}
static const char*nx_live_prefix(const char*s,const char*t){while(*t&&*t==*s){s++;t++;}return *t?0:s;}
static int nx_live_number(const char**p,unsigned*v){
    const char*s=*p;unsigned n=0,c=0;while(*s==' ')s++;
    while(*s>='0'&&*s<='9'){if(++c>5)return 0;n=n*10+(unsigned)(*s++-'0');}
    if(!c||(*s&&*s!=' '&&*s!=','))return 0;
    *v=n;*p=s;return 1;
}
static int nx_live_end(const char*s){while(*s==' ')s++;return !*s;}
/* No other RPC operation can access the display registers or execute code. */
static int nx_live_request(const char*s,unsigned*w,unsigned*h){
    const char*p=nx_live_prefix(s,"Resolution_Set ");
    if(p){return nx_live_number(&p,w)&&nx_live_number(&p,h)&&nx_live_end(p);}
    p=nx_live_prefix(s,"DisplayTopology_Set ");
    if(!p)return 0;
    unsigned n,x,y;
    if(!nx_live_number(&p,&n)||n!=1)return 0;
    while(*p==' ')p++;
    if(*p++!=',')return 0;
    return nx_live_number(&p,&x)&&x==0&&nx_live_number(&p,&y)&&y==0&&
           nx_live_number(&p,w)&&nx_live_number(&p,h)&&nx_live_end(p);
}
#endif
