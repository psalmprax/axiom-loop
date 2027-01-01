/* Independent bounded SVGA-II kernel implementation; protocol references:
 * QEMU hw/display/vmware_vga.c (SVGA registers and FIFO),
 * VMware open-vm-tools guest_msg_def.h, message.c, rpcin.c, toolsRpc.c,
 * and resolutionKMS.c (TCLO / resolution negotiation).
 * No firmware boot-service calls, arbitrary commands, guest file sharing,
 * screen copying to host memory, or host guest-operation execution. */
#include "display_live_policy.h"
static unsigned nx_live_io,nx_live_maxw,nx_live_maxh,nx_live_active,nx_live_vmware;
static uint64_t nx_live_vram,nx_live_room,nx_live_fifo_bytes;
static volatile uint32_t *nx_live_fifo;
static uint32_t nx_live_fifo_min;
static unsigned nx_live_mode, nx_live_rpc_ready;
static unsigned nx_live_cpuid(void){
    uint32_t a,b,c,d;__asm__ volatile("cpuid":"=a"(a),"=b"(b),"=c"(c),"=d"(d):"a"(1u),"c"(0));
    if(!(c&(1u<<31)))return 0;
    __asm__ volatile("cpuid":"=a"(a),"=b"(b),"=c"(c),"=d"(d):"a"(0x40000000u),"c"(0));
    if(a<0x40000000u||a>0x4000ffffu)return 0;
    if(b==0x61774d56u&&c==0x4d566572u&&d==0x65726177u)return 1; /* VMwareVMware */
    if(b==0x54474354u&&c==0x43544743u&&d==0x47435447u)return 2; /* TCGTCGTCGTCG */
    return 0;
}
static void nx_live_out(unsigned p,uint32_t v){__asm__ volatile("outl %0,%1"::"a"(v),"Nd"((uint16_t)p):"memory");}
static uint32_t nx_live_in(unsigned p){uint32_t v;__asm__ volatile("inl %1,%0":"=a"(v):"Nd"((uint16_t)p):"memory");return v;}
static uint32_t nx_live_pci(unsigned d,unsigned reg){nx_live_out(0xcf8,0x80000000u|(d<<11)|reg);return nx_live_in(0xcfc);}
static uint32_t nx_live_rd(unsigned r){nx_live_out(nx_live_io,r);return nx_live_in(nx_live_io+1);}
static void nx_live_wr(unsigned r,uint32_t v){nx_live_out(nx_live_io,r);nx_live_out(nx_live_io+1,v);}
static int nx_live_maprange(uint64_t base,uint64_t bytes){
    if(!nx_live_span(base,bytes)||!nx_boot_map_size||nx_boot_map_size>sizeof(memory_map)||
       nx_boot_map_stride<sizeof(NxMmioDescriptor)||nx_boot_map_stride%8||nx_boot_map_size%nx_boot_map_stride)return 0;
    for(uint64_t off=0;off<nx_boot_map_size;off+=nx_boot_map_stride){
        const NxMmioDescriptor*d=(const void*)(memory_map+off);
        if(d->pages>(UINT64_MAX-d->physical)/4096)return 0;
        if(nx_live_intersect(base,bytes,d->physical,d->pages*4096)&&d->type!=0&&d->type!=11)return 0;
    }
    return 1;
}
static int nx_live_sync(void){
    nx_live_wr(21,1);
    for(unsigned i=0;i<4096;i++)if(!nx_live_rd(22))return 1;
    return 0;
}
static int nx_live_apply(unsigned w,unsigned h){
    if(!nx_live_dims(w,h,nx_live_maxw,nx_live_maxh,nx_live_room))return 0;
    nx_live_wr(1,0);nx_live_wr(2,w);nx_live_wr(3,h);nx_live_wr(7,32);nx_live_wr(1,1);
    unsigned rw=nx_live_rd(2),rh=nx_live_rd(3),pitch=nx_live_rd(12),bpp=nx_live_rd(7);
    unsigned rm=nx_live_rd(9),gm=nx_live_rd(10),bm=nx_live_rd(11),offset=nx_live_rd(14),fmt=0;
    if(nx_live_rd(1)!=1||nx_live_rd(13)!=nx_live_vram||
       !nx_live_readback(w,h,rw,rh,pitch,bpp,rm,gm,bm,offset,nx_live_room,&fmt))return 0;
    screen=(Display){nx_live_vram+offset,nx_live_room-offset,w,h,pitch/4,fmt};
    return 1;
}
static void nx_live_report(const char*s,unsigned w,unsigned h){serial(s);serial_num(w);serial(":");serial_num(h);serial("\r\n");}
static int nx_live_resize(unsigned w,unsigned h){
    if(!nx_live_active||!nx_live_dims(w,h,nx_live_maxw,nx_live_maxh,nx_live_room))return 0;
    if(w==screen.width&&h==screen.height)return 1;
    unsigned ow=screen.width,oh=screen.height;
    if(!nx_live_sync())return 0;
    if(!nx_live_apply(w,h)){
        if(!nx_live_apply(ow,oh)){screen.base=0;nx_live_active=0;nx_live_mode=0;serial("NX16:SVGA_RESTORE_FAILED\r\n");}
        return 0;
    }
    /* Preserve input position in normalized screen coordinates; cancel drag
     * only (unsaved buffers and all running jobs remain intact). */
    mouse_x=ow?(unsigned)((uint64_t)mouse_x*w/ow):w/2;
    mouse_y=oh?(unsigned)((uint64_t)mouse_y*h/oh):h/2;
    if(mouse_x>=w)mouse_x=w-1;if(mouse_y>=h)mouse_y=h-1;
    mouse_byte=0;
    dirty=1;state.display_live=nx_live_mode;
    nx_live_report("NX16:RESIZED:",w,h);return 1;
}
static void nx_live_flush(void){
    if(!nx_live_active||!screen.base)return;
    volatile uint32_t*f=nx_live_fifo;
    uint32_t lo=f[0],hi=f[1],next=f[2],stopidx=f[3];
    if(lo!=nx_live_fifo_min||hi!=nx_live_fifo_bytes||lo>=hi||hi-lo<10240||(lo|hi|next|stopidx)&3||
       next<lo||next>=hi||stopidx<lo||stopidx>=hi)return;
    uint32_t freebytes=stopidx>next?stopidx-next:hi-next+stopidx-lo;
    if(freebytes<24&&!nx_live_sync())return;
    stopidx=f[3];if(stopidx<lo||stopidx>=hi||stopidx%4)return;
    freebytes=stopidx>next?stopidx-next:hi-next+stopidx-lo;if(freebytes<24)return;
    const uint32_t cmd[]={1,0,0,screen.width,screen.height};
    for(unsigned i=0;i<5;i++){f[next/4]=cmd[i];next+=4;if(next==hi)next=lo;}
    __asm__ volatile("sfence":::"memory");f[2]=next;__asm__ volatile("sfence":::"memory");
    (void)nx_live_sync();
}
/* PCI BARs are not sized by destructive probing. Match the device's own
 * framebuffer/FIFO registers to enabled 32-bit memory BARs, reject RAM and
 * overlapping ranges, and limit all register and frame accesses. */
static void nx_live_init(void){
    unsigned hv=nx_live_cpuid();if(!hv)return;
    nx_live_vmware=hv==1;
    unsigned dev=32;
    for(unsigned d=0;d<32;d++)if(nx_live_pci(d,0)==0x040515adu&&(nx_live_pci(d,8)>>16)==0x0300u&&((nx_live_pci(d,12)>>16)&127u)==0){
        if(dev!=32)return;dev=d;
    }
    if(dev==32)return;
    serial("NX16:SVGA_PCI:");serial_num(dev);serial("\r\n");
    uint32_t cmd=nx_live_pci(dev,4),io=nx_live_pci(dev,0x10),fb=nx_live_pci(dev,0x14),fifo=nx_live_pci(dev,0x18);
    if((cmd&3)!=3||!(io&1)||io==UINT32_MAX||(io&~3u)<0x1000||(io&~3u)>0xfffcu||
       (fb&7)||(fifo&7)||!fb||!fifo)return;
    nx_live_io=io&~3u;serial("NX16:SVGA_BAR:");serial_num(nx_live_io);serial(":");serial_num(fb);serial(":");serial_num(fifo);serial("\r\n");
    uint32_t original_id=nx_live_rd(0);
    if(original_id!=0x90000002u&&original_id!=0x90000001u&&original_id!=0x90000000u)return;
    nx_live_wr(0,0x90000002u);if(nx_live_rd(0)!=0x90000002u){nx_live_wr(0,original_id);return;}
    uint32_t base=nx_live_rd(13),fbase=nx_live_rd(18),room=nx_live_rd(15),fbytes=nx_live_rd(19);
    serial("NX16:SVGA_APERTURE:");serial_num(base);serial(":");serial_num(room);serial(":");serial_num(fbase);serial(":");serial_num(fbytes);serial("\r\n");
    if(base!=(fb&~15u)||fbase!=(fifo&~15u)||room>128u*1024u*1024u||
       fbytes<16384||fbytes>2u*1024u*1024u||
       !nx_live_maprange(base,room)||!nx_live_maprange(fbase,fbytes)||
       nx_live_intersect(base,room,fbase,fbytes)||
       nx_live_intersect(fbase,fbytes,nx_original_fb_base,nx_original_fb_size)||
       (screen.base&&(screen.base<base||screen.size>room||screen.base-base>room-screen.size))){
        nx_live_wr(0,original_id);return;
    }
    nx_live_vram=base;nx_live_room=room;nx_live_fifo_bytes=fbytes;
    nx_live_maxw=nx_live_rd(4);nx_live_maxh=nx_live_rd(5);
    unsigned w=screen.width,h=screen.height;
    if(!nx_live_dims(w,h,nx_live_maxw,nx_live_maxh,room)){
        w=1024;h=768;if(!nx_live_dims(w,h,nx_live_maxw,nx_live_maxh,room)){nx_live_wr(0,original_id);return;}
    }
    unsigned regs=nx_live_rd(30);if(regs<4)regs=4;
    if(regs>(fbytes-10240)/4||!nx_live_map_fifo_uc(fbase,fbytes)){nx_live_wr(0,original_id);return;}
    nx_live_fifo=(void*)(uintptr_t)fbase;
    unsigned oldenable=nx_live_rd(1),oldconfig=nx_live_rd(20),oldw=nx_live_rd(2),oldh=nx_live_rd(3),oldbpp=nx_live_rd(7);
    if(oldconfig&&!nx_live_sync()){nx_live_wr(0,original_id);return;}
    nx_live_wr(20,0);
    uint32_t saved[4];for(unsigned i=0;i<4;i++)saved[i]=nx_live_fifo[i];
    Display orig=screen;
    nx_live_fifo_min=regs*4;nx_live_fifo[0]=nx_live_fifo_min;nx_live_fifo[1]=fbytes;nx_live_fifo[2]=regs*4;nx_live_fifo[3]=regs*4;
    __asm__ volatile("sfence":::"memory");nx_live_wr(20,1);
    if(!nx_live_apply(w,h)||nx_live_rd(20)!=1){
        nx_live_wr(20,0);nx_live_wr(1,0);nx_live_wr(2,oldw);nx_live_wr(3,oldh);nx_live_wr(7,oldbpp);
        for(unsigned i=0;i<4;i++)nx_live_fifo[i]=saved[i];__asm__ volatile("sfence":::"memory");
        nx_live_wr(20,oldconfig);nx_live_wr(1,oldenable);nx_live_wr(0,original_id);screen=orig;
        serial("NX16:SVGA_INIT_REFUSED\r\n");return;
    }
    nx_live_active=1;nx_live_mode=1;state.display_live=1;
    nx_live_report("NX16:SVGA_READY:",screen.width,screen.height);
}
#include "display_rpc.c"
