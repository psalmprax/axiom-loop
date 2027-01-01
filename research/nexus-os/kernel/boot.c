/* NEXUS-KERNEL 0.1: original freestanding x86-64 bootstrap.
 * UEFI transfers control; the kernel owns a reserved page arena after
 * ExitBootServices. No runtime quantum execution, processes, or OS drivers.
 */
#include <stdint.h>
#include <stddef.h>

#define EFI __attribute__((ms_abi))
#define EFI_ERROR(x) ((x) >> 63)
#define EFI_INVALID_PARAMETER (UINT64_C(0x8000000000000002))
#define PAGE 4096u
#define ARENA_PAGES 64u
#define MAP_BYTES (256u * 1024u)
typedef uint64_t status_t;
typedef struct { uint64_t signature; uint32_t revision, size, crc, reserved; } Header;
typedef struct { uint32_t a; uint16_t b,c; uint8_t d[8]; } Guid;
typedef struct {
    Header hdr;
    void *raise_tpl, *restore_tpl;
    status_t (EFI *allocate_pages)(uint32_t,uint32_t,uint64_t,uint64_t*);
    status_t (EFI *free_pages)(uint64_t,uint64_t);
    status_t (EFI *get_memory_map)(uint64_t*,void*,uint64_t*,uint64_t*,uint32_t*);
    void *before_exit[21];
    status_t (EFI *exit_boot_services)(void*,uint64_t);
    void *monotonic, *stall;
    status_t (EFI *set_watchdog)(uint64_t,uint64_t,uint64_t,const uint16_t*);
    void *before_locate[7];
    status_t (EFI *locate_protocol)(const Guid*,void*,void**);
} BootServices;
typedef struct {
    void *reset;
    status_t (EFI *output_string)(void*,const uint16_t*);
} TextOutput;
typedef struct {
    Header hdr; void *firmware_vendor; uint32_t firmware_revision;
    void *console_in_handle,*console_in,*console_out_handle;
    TextOutput *console_out;
    void *stderr_handle,*stderr_output,*runtime_services;
    BootServices *boot;
} SystemTable;
typedef struct { uint32_t version,width,height,format,mask[4],stride; } ModeInfo;
typedef struct { uint32_t max_mode, mode; ModeInfo *info; uint64_t info_size,base,size; } GopMode;
typedef struct { void *query,*set,*blt; GopMode *mode; } Gop;
typedef struct { uint64_t base,size; uint32_t width,height,stride,format; } Display;
typedef struct { uint32_t type,pad; uint64_t physical,virtual_addr,pages,attributes; } MemoryDescriptor;
_Static_assert(sizeof(MemoryDescriptor)==40,"UEFI memory descriptor ABI");
_Static_assert(offsetof(BootServices,exit_boot_services)==232,"UEFI boot ABI exit offset");
_Static_assert(offsetof(BootServices,locate_protocol)==320,"UEFI boot ABI locate offset");
_Static_assert(offsetof(SystemTable,boot)==96,"UEFI system table offset");
_Static_assert(sizeof(ModeInfo)==36,"GOP mode info ABI");
static _Alignas(16) uint8_t memory_map[MAP_BYTES];
static Display screen;
static uint64_t arena_base, used;
static const Guid gop_guid={0x9042a9de,0x23dc,0x4a38,{0x96,0xfb,0x7a,0xde,0xd0,0x80,0x51,0x6a}};
static const uint16_t banner[] = u"NEXUS-KERNEL 0.1: native bootstrap\r\n";
/* An absolute pointer deliberately ensures a PE base relocation exists. */
static const uint16_t *volatile relocated_banner=banner;

static inline void outb(uint16_t port,uint8_t v){__asm__ volatile("outb %0,%1"::"a"(v),"Nd"(port));}
static inline uint8_t inb(uint16_t port){uint8_t v;__asm__ volatile("inb %1,%0":"=a"(v):"Nd"(port));return v;}
static void serial_init(void){outb(0x3f9,0);outb(0x3fb,0x80);outb(0x3f8,1);outb(0x3f9,0);outb(0x3fb,3);outb(0x3fa,0xc7);outb(0x3fc,0x0b);}
static void serial(const char *s){for(;*s;s++){for(unsigned i=0;i<100000u;i++)if(inb(0x3fd)&0x20){outb(0x3f8,(uint8_t)*s);break;}}}
static void stop(void){__asm__ volatile("cli");for(;;)__asm__ volatile("hlt");}
static uint64_t alloc_page(void){for(unsigned n=0;n<ARENA_PAGES;n++){uint64_t bit=UINT64_C(1)<<n;if(!(used&bit)){used|=bit;return arena_base+n*PAGE;}}return 0;}
static int free_page(uint64_t a){if(a<arena_base || a-arena_base>=ARENA_PAGES*PAGE || (a-arena_base)%PAGE)return 0;uint64_t bit=UINT64_C(1)<<((a-arena_base)/PAGE);if(!(used&bit))return 0;used&=~bit;return 1;}
static int map_owns_arena(uint64_t size,uint64_t stride,uint32_t version){
    if(stride<sizeof(MemoryDescriptor)||stride%8||version!=1||!size||size>sizeof(memory_map)||size%stride)return 0;
    for(uint64_t offset=0;offset<size;offset+=stride){
        const MemoryDescriptor *d=(const MemoryDescriptor*)(const void*)(memory_map+offset);
        if(d->type!=2||d->physical%PAGE||d->pages>UINT64_MAX/PAGE||d->physical>arena_base)continue;
        uint64_t length=d->pages*PAGE,delta=arena_base-d->physical;
        if(delta<=length && length-delta>=ARENA_PAGES*PAGE)return 1;
    }
    return 0;
}
static int allocator_test(void){
    uint64_t pages[ARENA_PAGES];
    for(unsigned i=0;i<ARENA_PAGES;i++){
        pages[i]=alloc_page();if(!pages[i] || pages[i]!=arena_base+i*PAGE)return 0;
        volatile uint64_t *p=(volatile uint64_t*)(uintptr_t)pages[i];p[0]=UINT64_C(0x4e45585553000000)+i;p[PAGE/8-1]=~p[0];
    }
    if(alloc_page()!=0 || free_page(arena_base+1) || free_page(arena_base+ARENA_PAGES*PAGE))return 0;
    for(unsigned i=0;i<ARENA_PAGES;i++){volatile uint64_t *p=(volatile uint64_t*)(uintptr_t)pages[i];if(p[0]!=UINT64_C(0x4e45585553000000)+i || p[PAGE/8-1]!=~p[0])return 0;}
    for(unsigned i=0;i<ARENA_PAGES;i++)if(!free_page(pages[i]) || free_page(pages[i]))return 0;
    uint64_t a=alloc_page();return a==arena_base && free_page(a) && used==0;
}
static void capture_display(BootServices *b){
    Gop *g=0;if(EFI_ERROR(b->locate_protocol(&gop_guid,0,(void**)&g))||!g||!g->mode||!g->mode->info||g->mode->info_size<sizeof(ModeInfo))return;
    ModeInfo *i=g->mode->info;GopMode *m=g->mode;
    if(i->format>1||i->width<320||i->height<200||i->stride<i->width||i->stride>32768||i->height>16384||!m->base||m->size>UINT64_MAX-m->base)return;
    if((uint64_t)i->stride*i->height*4>m->size)return;
    screen=(Display){m->base,m->size,i->width,i->height,i->stride,i->format};
}
static uint32_t color(uint32_t rgb){if(screen.format==1)return rgb;return ((rgb&0xff)<<16)|(rgb&0xff00)|((rgb>>16)&0xff);}
static void rect(unsigned x,unsigned y,unsigned w,unsigned h,uint32_t rgb){
    if(!screen.base||x>=screen.width||y>=screen.height)return;
    if(w>screen.width-x)w=screen.width-x;
    if(h>screen.height-y)h=screen.height-y;
    volatile uint32_t *buffer=(volatile uint32_t*)(uintptr_t)screen.base;uint32_t c=color(rgb);
    for(unsigned j=0;j<h;j++)for(unsigned i=0;i<w;i++)buffer[(uint64_t)(y+j)*screen.stride+x+i]=c;
}
/* Compact original 5x7 uppercase bitmap font, increasing bit index left to right. */
static const uint8_t font[36][7]={
 {14,17,17,31,17,17,17},{15,17,17,15,17,17,15},{14,17,1,1,1,17,14},
 {15,17,17,17,17,17,15},{31,1,1,15,1,1,31},{31,1,1,15,1,1,1},
 {14,17,1,29,17,17,14},{17,17,17,31,17,17,17},{31,4,4,4,4,4,31},
 {28,8,8,8,8,9,6},{17,9,5,3,5,9,17},{1,1,1,1,1,1,31},
 {17,27,21,21,17,17,17},{17,19,21,25,17,17,17},{14,17,17,17,17,17,14},
 {15,17,17,15,1,1,1},{14,17,17,17,21,9,22},{15,17,17,15,5,9,17},
 {30,1,1,14,16,16,15},{31,4,4,4,4,4,4},{17,17,17,17,17,17,14},
 {17,17,17,17,17,10,4},{17,17,17,21,21,27,17},{17,17,10,4,10,17,17},
 {17,17,10,4,4,4,4},{31,16,8,4,2,1,31},
 {14,17,25,21,19,17,14},{4,6,4,4,4,4,14},{14,17,16,8,4,2,31},
 {15,16,16,14,16,16,15},{8,12,10,9,31,8,8},{31,1,1,15,16,16,15},
 {14,1,1,15,17,17,14},{31,16,8,4,2,2,2},{14,17,17,14,17,17,14},
 {14,17,17,30,16,16,14}};
static void label(unsigned x,unsigned y,unsigned size,const char *s,uint32_t rgb){
    for(;*s && x<screen.width;s++,x+=size*6){unsigned k;if(*s>='A'&&*s<='Z')k=(unsigned)(*s-'A');else if(*s>='0'&&*s<='9')k=(unsigned)(*s-'0'+26);else continue;
        for(unsigned row=0;row<7;row++)for(unsigned col=0;col<5;col++)if(font[k][row]&(1u<<col))rect(x+col*size,y+row*size,size,size,rgb);}
}
static void desktop(int passed){
    if(!screen.base){serial("NEXUS:FRAMEBUFFER_UNAVAILABLE\r\n");return;}
    rect(0,0,screen.width,screen.height,0x101b2c);rect(0,0,screen.width,50,0x17334b);
    label(16,16,2,"NEXUS KERNEL 01",0xbbefff);
    rect(12,65,screen.width-24,72,0x203b50);label(24,78,2,"NATIVE BOOT",0xe7f5ff);
    label(24,105,1,"UEFI BOOT SERVICES EXITED",0x9bdfbe);
    rect(12,150,screen.width-24,66,passed?0x174535:0x60262c);
    label(24,162,2,passed?"MEMORY TEST PASS":"MEMORY TEST FAIL",0xffffff);
    label(24,190,1,"64 RESERVED PAGES",0xffffff);
    label(16,screen.height>260?242:screen.height-12,1,"VQC USERSPACE NOT LOADED",0xc5cbd6);
    serial("NEXUS:FRAMEBUFFER_DRAWN\r\n");
}
status_t EFI efi_main(void *image,SystemTable *st){
    serial_init();serial("NEXUS:EFI_ENTRY\r\n");
    if(!st||st->hdr.signature!=UINT64_C(0x5453595320494249)||st->hdr.size<sizeof(SystemTable)||!st->boot)return EFI_INVALID_PARAMETER;
    BootServices *b=st->boot;
    if(b->hdr.signature!=UINT64_C(0x56524553544f4f42)||b->hdr.size<offsetof(BootServices,locate_protocol)+sizeof(void*))return EFI_INVALID_PARAMETER;
    if(st->console_out&&st->console_out->output_string)st->console_out->output_string(st->console_out,relocated_banner);
    if(EFI_ERROR(b->set_watchdog(0,0,0,0))){serial("NEXUS:WATCHDOG_FAILED\r\n");return EFI_INVALID_PARAMETER;}
    capture_display(b);
    if(EFI_ERROR(b->allocate_pages(0,2,ARENA_PAGES,&arena_base))||!arena_base||arena_base%PAGE||arena_base>UINT64_MAX-ARENA_PAGES*PAGE){serial("NEXUS:ALLOC_FAILED\r\n");return EFI_INVALID_PARAMETER;}
    for(unsigned tries=0;tries<4;tries++){
        uint64_t size=sizeof(memory_map),key=0,descriptor=0;uint32_t version=0;
        status_t rc=b->get_memory_map(&size,memory_map,&key,&descriptor,&version);
        if(EFI_ERROR(rc)||!map_owns_arena(size,descriptor,version)){serial("NEXUS:MAP_FAILED\r\n");if(!tries)b->free_pages(arena_base,ARENA_PAGES);else stop();return EFI_INVALID_PARAMETER;}
        rc=b->exit_boot_services(image,key);
        if(!EFI_ERROR(rc)){
            __asm__ volatile("cli":::"memory");serial("NEXUS:EXIT_BOOT_SERVICES_OK\r\n");
            int pass=allocator_test();serial(pass?"NEXUS:ALLOCATOR_PASS\r\n":"NEXUS:ALLOCATOR_FAIL\r\n");
            desktop(pass);serial(pass?"NEXUS:KERNEL_READY\r\n":"NEXUS:KERNEL_FAILED\r\n");stop();
        }
        if(rc!=EFI_INVALID_PARAMETER)break;
    }
    serial("NEXUS:EXIT_FAILED\r\n");stop();return EFI_INVALID_PARAMETER;
}
