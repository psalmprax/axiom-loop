/* Included by kernel.c after the v0.1 firmware ABI and serial helpers.
 * Query first, rank the complete bounded candidate list, then try in order.
 * Never call boot services after ExitBootServices, and retain the original
 * validated framebuffer if no requested mode can be installed. */
#include "display_mode.h"

static NxGopChoice gop_choice(uint32_t n,const ModeInfo*i){
    return (NxGopChoice){n,i->width,i->height,i->stride,i->format};
}
static int capture_active_gop(Gop*g){
    if(!g||!g->mode||!g->mode->info||g->mode->info_size<sizeof(ModeInfo))return 0;
    GopMode*m=g->mode;NxGopChoice c=gop_choice(m->mode,m->info);
    if(!nx_gop_mapping_valid(c,m->base,m->size))return 0;
    screen=(Display){m->base,m->size,c.width,c.height,c.stride,c.format};
    return 1;
}
static void report_gop_choice(const char*tag,NxGopChoice c,uint64_t detail){
    serial(tag);serial_num(c.mode);serial(":");serial_num(c.width);serial(":");
    serial_num(c.height);serial(":");serial_num(c.stride);serial(":");serial_num(c.format);
    serial(":");serial_num(detail);serial("\r\n");
}
static void report_active_gop(Gop*g){
    if(!screen.base||!g||!g->mode){serial("NX15:GOP_UNAVAILABLE\r\n");return;}
    serial("NX15:GOP_SELECTED:");serial_num(g->mode->mode);serial(":");serial_num(screen.width);
    serial(":");serial_num(screen.height);serial(":");serial_num(screen.stride);serial(":");
    serial_num(screen.format);serial(":");serial_num(screen.base);serial(":");
    serial_num(screen.size);serial("\r\n");
}
static void select_display_v02(BootServices*b){
    Gop*g=0;screen=(Display){0};
    if(EFI_ERROR(b->locate_protocol(&gop_guid,0,(void**)&g))||!g||!g->mode){
        report_active_gop(g);return;
    }
    uint32_t original=g->mode->mode;
    (void)capture_active_gop(g);
    if(!g->query||!g->set||!b->before_exit[1]){
        serial("NX15:GOP_ENUM_UNAVAILABLE\r\n");report_active_gop(g);return;
    }
    status_t (EFI *query)(Gop*,uint32_t,uint64_t*,ModeInfo**)=(void*)g->query;
    status_t (EFI *set)(Gop*,uint32_t)=(void*)g->set;
    status_t (EFI *release)(void*)=(void*)b->before_exit[1];
    NxGopChoice picks[NX_GOP_MAX_MODES];unsigned count=0;
    uint32_t available=g->mode->max_mode;
    serial("NX15:GOP_COUNT:");serial_num(available);serial("\r\n");
    if(available>NX_GOP_MAX_MODES)serial("NX15:GOP_ENUM_TRUNCATED\r\n");
    for(uint32_t m=0;m<available&&m<NX_GOP_MAX_MODES;m++){
        uint64_t bytes=0;ModeInfo*i=0;status_t rc=query(g,m,&bytes,&i);
        if(EFI_ERROR(rc)||!i){
            serial("NX15:GOP_QUERY_FAILED:");serial_num(m);serial(":");serial_num(rc);serial("\r\n");continue;
        }
        if(bytes>=sizeof(ModeInfo)){
            NxGopChoice c=gop_choice(m,i);uint64_t detail=nx_gop_detail(c);
            report_gop_choice("NX15:GOP_MODE:",c,detail);
            if(detail){
                unsigned p=count;while(p&&nx_gop_better(c,picks[p-1])){picks[p]=picks[p-1];p--;}
                picks[p]=c;count++;
            }
        }else{
            serial("NX15:GOP_QUERY_SHORT:");serial_num(m);serial(":");serial_num(bytes);serial("\r\n");
        }
        (void)release(i);
    }
    for(unsigned p=0;p<count;p++){
        NxGopChoice c=picks[p];screen=(Display){0};
        status_t rc=0;
        if(!g->mode||g->mode->mode!=c.mode)rc=set(g,c.mode);
        int accepted=!EFI_ERROR(rc)&&g->mode&&g->mode->mode==c.mode&&capture_active_gop(g)&&
                     screen.width==c.width&&screen.height==c.height&&screen.format==c.format;
        serial("NX15:GOP_TRY:");serial_num(c.mode);serial(":");serial_num(rc);serial(":");
        serial_num((unsigned)accepted);serial("\r\n");
        if(accepted){report_active_gop(g);return;}
        screen=(Display){0};
    }
    /* Restore the firmware's original mode, rather than keep stale pointers
     * from an unsuccessful SetMode. Re-read its actual framebuffer mapping. */
    serial("NX15:GOP_FALLBACK:");serial_num(original);serial("\r\n");
    if((!g->mode||g->mode->mode!=original)&&original<available)(void)set(g,original);
    screen=(Display){0};(void)capture_active_gop(g);
    report_active_gop(g);
}
