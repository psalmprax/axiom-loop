#ifndef NX_DISPLAY_MODE_H
#define NX_DISPLAY_MODE_H
#include <stdint.h>

/* Boot policy targets the actual native 1920x1080 canvas. Prefer usable
 * viewport pixels before aspect ratio: a small 16:9 mode must not beat a much
 * sharper non-16:9 mode. Above FHD there is no new canvas information; choose
 * the smallest framebuffer with equal useful detail to limit console size
 * and redraw cost. Larger firmware modes remain eligible when needed. */
#define NX_GOP_CANVAS_W 1920u
#define NX_GOP_CANVAS_H 1080u
#define NX_GOP_MAX_W 3840u
#define NX_GOP_MAX_H 2160u
#define NX_GOP_MAX_STRIDE 8192u
#define NX_GOP_MAX_FRAME_BYTES (UINT64_C(64)*1024u*1024u)
#define NX_GOP_MAX_MODES 256u

typedef struct {
    uint32_t mode,width,height,stride,format;
} NxGopChoice;

static inline uint64_t nx_gop_detail(NxGopChoice v){
    if(v.format>1||v.width<320||v.height<200||v.width>NX_GOP_MAX_W||
       v.height>NX_GOP_MAX_H||v.stride<v.width||v.stride>NX_GOP_MAX_STRIDE||
       (uint64_t)v.stride*v.height*4u>NX_GOP_MAX_FRAME_BYTES)return 0;
    uint32_t vw=v.width, vh=v.height;
    if(vw>vh*16u/9u)vw=vh*16u/9u;
    if(vh>v.width*9u/16u)vh=v.width*9u/16u;
    if(vw>NX_GOP_CANVAS_W)vw=NX_GOP_CANVAS_W;
    if(vh>NX_GOP_CANVAS_H)vh=NX_GOP_CANVAS_H;
    return (uint64_t)vw*vh;
}
static inline int nx_gop_better(NxGopChoice a,NxGopChoice b){
    uint64_t ar=nx_gop_detail(a),br=nx_gop_detail(b);
    if(ar!=br)return ar>br;
    if(!ar)return 0;
    uint64_t aa=(uint64_t)a.width*a.height,ba=(uint64_t)b.width*b.height;
    if(aa!=ba)return aa<ba;
    uint64_t ab=(uint64_t)a.stride*a.height,bb=(uint64_t)b.stride*b.height;
    if(ab!=bb)return ab<bb;
    return a.mode<b.mode;
}
static inline int nx_gop_mapping_valid(NxGopChoice c,uint64_t base,uint64_t size){
    const uint64_t map_limit=UINT64_C(0x100000000);
    return nx_gop_detail(c)!=0&&base&&base<map_limit&&size<=map_limit-base&&
           (uint64_t)c.stride*c.height*4u<=size;
}
#endif
