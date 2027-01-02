/* Included in the freestanding v0.2 kernel translation unit. */
#define PTE_P UINT64_C(1)
#define PTE_W UINT64_C(2)
#define PTE_U UINT64_C(4)
#define PTE_PS UINT64_C(128)
#define PTE_NX (UINT64_C(1)<<63)
static uint64_t nx_pool,nx_pool_next,nx_pool_end;
static uint64_t nx_kernel_root,nx_identity_pd[4];
static unsigned nx_nx;
static uint64_t nx_boot_map_size,nx_boot_map_stride,nx_original_fb_base,nx_original_fb_size;
#include "net_mmio_policy.h"
volatile uint64_t nx_ticks;
uint64_t nx_return_rsp;
static _Alignas(16) uint8_t nx_interrupt_stack[32768];
static _Alignas(16) uint64_t nx_gdt[7];
typedef struct __attribute__((packed)) {uint16_t limit;uint64_t base;} NxTable;
typedef struct __attribute__((packed)) {uint32_t r0;uint64_t rsp0,rsp1,rsp2,r1,ist[7],r2;uint16_t r3,iomap;} NxTss;
typedef struct __attribute__((packed)) {uint16_t low,sel;uint8_t ist,type;uint16_t mid;uint32_t high,zero;} NxIdt;
static NxTss nx_tss;
static NxIdt nx_idt[256];
static void zero_bytes(void *d,size_t n){uint8_t *p=d;for(size_t i=0;i<n;i++)p[i]=0;}
static void copy_bytes(void *d,const void *s,size_t n){uint8_t *p=d;const uint8_t *q=s;for(size_t i=0;i<n;i++)p[i]=q[i];}
static void nx_panic(const char *s){serial("NX02:PANIC:");serial(s);serial("\r\n");stop();}
static uint64_t new_page(void){if(nx_pool_next==nx_pool_end)nx_panic("page_pool_exhausted");uint64_t p=nx_pool_next;nx_pool_next+=PAGE;zero_bytes((void*)(uintptr_t)p,PAGE);return p;}
static void set_cr3(uint64_t a){__asm__ volatile("mov %0,%%cr3"::"r"(a):"memory");}
static uint64_t cr4(void){uint64_t a;__asm__ volatile("mov %%cr4,%0":"=r"(a));return a;}
static unsigned read_cpl(void){uint16_t cs;__asm__ volatile("mov %%cs,%0":"=r"(cs));return cs&3;}
static uint64_t msr_read(uint32_t reg){uint32_t a,d;__asm__ volatile("rdmsr":"=a"(a),"=d"(d):"c"(reg));return ((uint64_t)d<<32)|a;}
static void msr_write(uint32_t reg,uint64_t v){__asm__ volatile("wrmsr"::"c"(reg),"a"((uint32_t)v),"d"((uint32_t)(v>>32)):"memory");}
static uint64_t mk_root(void){uint64_t root=new_page(),pdpt=new_page();uint64_t *a=(void*)(uintptr_t)root,*b=(void*)(uintptr_t)pdpt;a[0]=pdpt|PTE_P|PTE_W|PTE_U;for(unsigned i=0;i<4;i++)b[i]=nx_identity_pd[i]|PTE_P|PTE_W;return root;}
static uint64_t *pdpt_for(uint64_t root){return (void*)(uintptr_t)(((uint64_t*)(uintptr_t)root)[0]&~UINT64_C(4095));}
static void paging_init(void){
    if(cr4()&(UINT64_C(1)<<12))nx_panic("LA57 unsupported");
    uint32_t a,b,c,d;__asm__ volatile("cpuid":"=a"(a),"=b"(b),"=c"(c),"=d"(d):"a"(0x80000000u),"c"(0));
    if(a>=0x80000001u){__asm__ volatile("cpuid":"=a"(a),"=b"(b),"=c"(c),"=d"(d):"a"(0x80000001u),"c"(0));nx_nx=!!(d&(1u<<20));}
    if(nx_nx)msr_write(0xc0000080u,msr_read(0xc0000080u)|(UINT64_C(1)<<11));
    for(unsigned i=0;i<4;i++){nx_identity_pd[i]=new_page();uint64_t *pd=(void*)(uintptr_t)nx_identity_pd[i];for(unsigned j=0;j<512;j++)pd[j]=((uint64_t)i<<30)|((uint64_t)j<<21)|PTE_P|PTE_W|PTE_PS;}
    nx_kernel_root=mk_root();
    /* Retain firmware framebuffer range for MMIO overlap checks even if
     * its mapping cannot be used by this low-4GiB guest. */
    nx_original_fb_base=screen.base;nx_original_fb_size=screen.size;
    /* This prototype only maps low 4 GiB. Never touch an unmapped framebuffer. */
    if(!screen.base||screen.base>=UINT64_C(0x100000000)||screen.size>UINT64_C(0x100000000)-screen.base)screen.base=0;
    uint64_t sp;__asm__ volatile("mov %%rsp,%0":"=r"(sp));
    if(sp>=UINT64_C(0x100000000)||(uint64_t)(uintptr_t)&nx_ticks>=UINT64_C(0x100000000)||nx_pool_end>UINT64_C(0x100000000))nx_panic("low identity map constraint");
    set_cr3(nx_kernel_root);serial("NX02:OWN_CR3\r\n");
}
/* Shared low-4GiB supervisor identity mapping. A known virtual device BAR
 * can be split from a 2MiB identity PDE into exact 4KiB pages. No user bit,
 * and only the validated device pages receive UC+NX. */
static int nx_map_uc_supervisor(uint64_t base,uint64_t span){
    if(!nx_kernel_root||read_cpl()!=0||!span||base%PAGE||span%PAGE||
       base>=UINT64_C(0x100000000)||span>UINT64_C(0x100000000)-base)return 0;
    uint32_t a,b,c,d;__asm__ volatile("cpuid":"=a"(a),"=b"(b),"=c"(c),"=d"(d):"a"(1u),"c"(0));
    if(!(d&(1u<<16)))return 0;
    uint64_t patbits;if(!nx_mmio_pat_bits(msr_read(0x277u),&patbits))return 0;
    unsigned outer=(unsigned)(base>>30),inner=(unsigned)((base>>21)&511u);
    uint64_t huge=(uint64_t)outer<<30|(uint64_t)inner<<21;
    uint64_t*pd=(void*)(uintptr_t)nx_identity_pd[outer],pde=pd[inner];
    if(!(pde&PTE_P)||(pde&PTE_U)||base+span>huge+UINT64_C(2097152))return 0;
    const uint64_t addr_mask=UINT64_C(0x000ffffffffff000);
    uint64_t*pt;
    if(pde&PTE_PS){
        if((pde&UINT64_C(0x000fffffffe00000))!=huge||nx_pool_end-nx_pool_next<PAGE)return 0;
        uint64_t page=new_page();pt=(void*)(uintptr_t)page;
        for(unsigned j=0;j<512;j++)pt[j]=(huge+((uint64_t)j<<12))|PTE_P|PTE_W;
        pd[inner]=page|PTE_P|PTE_W;
    }else{
        uint64_t page=pde&addr_mask;
        if(page<nx_pool||page>=nx_pool_next||page%PAGE)return 0;
        pt=(void*)(uintptr_t)page;
    }
    unsigned first=(unsigned)((base-huge)>>12),n=(unsigned)(span>>12);
    for(unsigned j=first;j<first+n;j++){
        uint64_t leaf=pt[j];
        if(!(leaf&PTE_P)||(leaf&PTE_U)||(leaf&addr_mask)!=(huge+((uint64_t)j<<12)))return 0;
    }
    for(unsigned j=first;j<first+n;j++)pt[j]=(huge+((uint64_t)j<<12))|PTE_P|PTE_W|patbits|(nx_nx?PTE_NX:0);
    set_cr3(nx_kernel_root);
    /* Also invalidate any global firmware translation that a CR3 reload
     * alone would not discard. */
    for(unsigned j=0;j<n;j++){uintptr_t addr=(uintptr_t)(base+((uint64_t)j<<12));__asm__ volatile("invlpg (%0)"::"r"(addr):"memory");}
    return 1;
}
int nx_net_mmio_allow(uint32_t base32,uint32_t length){
    if(nx_boot_map_size>sizeof(memory_map)||
       !nx_mmio_policy(base32,length,memory_map,nx_boot_map_size,nx_boot_map_stride,nx_original_fb_base,nx_original_fb_size))return 0;
    return nx_map_uc_supervisor(base32,length);
}
/* Caller independently validates SVGA FIFO PCI identity and entire EFI map. */
static int nx_live_map_fifo_uc(uint64_t base,uint64_t span){return nx_map_uc_supervisor(base,span);}
static NxProcess make_process(void){
    NxProcess p={0};p.root=mk_root();uint64_t *pdpt=pdpt_for(p.root);uint64_t pd=new_page(),pt=new_page();pdpt[(NX_USER_BASE>>30)&511]=pd|PTE_P|PTE_W|PTE_U;
    ((uint64_t*)(uintptr_t)pd)[(NX_USER_BASE>>21)&511]=pt|PTE_P|PTE_W|PTE_U;uint64_t *leaves=(void*)(uintptr_t)pt;
    size_t size=(size_t)(nx_user_blob_end-nx_user_blob_start);if(!size||size>8*PAGE)nx_panic("user image bound");
    for(size_t off=0;off<size;off+=PAGE){uint64_t page=new_page();size_t n=size-off;if(n>PAGE)n=PAGE;copy_bytes((void*)(uintptr_t)page,nx_user_blob_start+off,n);leaves[off/PAGE]=page|PTE_P|PTE_U;}
    uint64_t nx=nx_nx?PTE_NX:0;p.data=new_page();leaves[(NX_USER_DATA-NX_USER_BASE)/PAGE]=p.data|PTE_P|PTE_W|PTE_U|nx;
    for(unsigned i=1;i<=4;i++)leaves[(NX_USER_STACK-NX_USER_BASE)/PAGE-i]=new_page()|PTE_P|PTE_W|PTE_U|nx;
    p.canary=p.data^p.root;return p;
}
static void set_idt(unsigned n,void(*fn)(void),unsigned dpl){uint64_t a=(uint64_t)(uintptr_t)fn;nx_idt[n]=(NxIdt){(uint16_t)a,8,0,(uint8_t)(0x8e|(dpl<<5)),(uint16_t)(a>>16),(uint32_t)(a>>32),0};}
static void arch_init(void){
    nx_gdt[0]=0;nx_gdt[1]=UINT64_C(0x00af9a000000ffff);nx_gdt[2]=UINT64_C(0x00cf92000000ffff);nx_gdt[3]=UINT64_C(0x00cff2000000ffff);nx_gdt[4]=UINT64_C(0x00affa000000ffff);
    zero_bytes(&nx_tss,sizeof(nx_tss));nx_tss.rsp0=(uint64_t)(uintptr_t)(nx_interrupt_stack+sizeof(nx_interrupt_stack));nx_tss.iomap=sizeof(nx_tss);
    uint64_t b=(uint64_t)(uintptr_t)&nx_tss;nx_gdt[5]=(sizeof(nx_tss)-1)|((b&0xffffff)<<16)|(UINT64_C(0x89)<<40)|((b&UINT64_C(0xff000000))<<32);nx_gdt[6]=b>>32;
    NxTable table={sizeof(nx_gdt)-1,(uint64_t)(uintptr_t)nx_gdt};nx_load_gdt(&table);
    for(unsigned i=0;i<256;i++)set_idt(i,nx_dead,0);
    set_idt(6,nx_ud,0);set_idt(13,nx_gp,0);set_idt(14,nx_pagefault,0);set_idt(32,nx_timer,0);set_idt(128,nx_syscall,3);
    NxTable idt={sizeof(nx_idt)-1,(uint64_t)(uintptr_t)nx_idt};__asm__ volatile("lidt %0"::"m"(idt):"memory");
    /* ISA PIC, IRQ0 PIT: other IRQs masked; PS/2 polled separately. */
    outb(0x20,0x11);outb(0xa0,0x11);outb(0x21,0x20);outb(0xa1,0x28);outb(0x21,4);outb(0xa1,2);outb(0x21,1);outb(0xa1,1);outb(0x21,0xfe);outb(0xa1,0xff);
    outb(0x43,0x36);outb(0x40,(uint8_t)(11932&255));outb(0x40,(uint8_t)(11932>>8));
    serial("NX02:IDT_PIT_READY\r\n");
}
static int invoke(NxProcess *p){
    __asm__ volatile("cli":::"memory");set_cr3(p->root);int result=nx_enter(NX_USER_BASE,NX_USER_STACK-8);set_cr3(nx_kernel_root);__asm__ volatile("sti":::"memory");return result;
}
