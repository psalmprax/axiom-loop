/* Host-side framebuffer preflight executes actual guest compositor and preset
 * native user step, not a VM boot. QEMU test remains authoritative. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include "desktop.h"
#include "generated_programs.h"
typedef struct { uint64_t base,size; uint32_t width,height,stride,format; } Display;
static Display screen;
static uint32_t color(uint32_t rgb){if(screen.format==1)return rgb;return ((rgb&0xff)<<16)|(rgb&0xff00)|((rgb>>16)&0xff);}
#include "desktop_fhd.c"
static void save(const char*out,const char*name){char path[512];assert(snprintf(path,sizeof(path),"%s/%s.ppm",out,name)>0);FILE*f=fopen(path,"wb");assert(f);fprintf(f,"P6\n%u %u\n255\n",screen.width,screen.height);uint32_t*p=(uint32_t*)(uintptr_t)screen.base;for(unsigned y=0;y<screen.height;y++)for(unsigned x=0;x<screen.width;x++){uint32_t v=p[y*screen.stride+x];unsigned char rgb[3]={(unsigned char)(v>>16),(unsigned char)(v>>8),(unsigned char)v};assert(fwrite(rgb,1,3,f)==3);}fclose(f);}
int main(int argc,char**argv){assert(argc==2);uint32_t*frame=calloc(CW*CH,sizeof(*frame));assert(frame);screen=(Display){(uint64_t)(uintptr_t)frame,CW*CH*4,CW,CH,CW,1};NxJob jobs[]={preset_stream_10m,preset_entangle,preset_phase};unsigned switches=0;for(unsigned i=0;i<3;i++){while(jobs[i].done<jobs[i].target){assert(nx_step(&jobs[i]));switches++;}}
    assert(jobs[0].counts[0]==213657&&jobs[0].counts[1]==36343&&jobs[1].counts[3]==4072&&jobs[2].counts[6]==3510);
    DesktopState d={.jobs={&jobs[0],&jobs[1],&jobs[2]},.completed=3,.faults=2,.nx_enabled=1,.storage_ok=1,.mouse_present=1,.sparse_verified=1,.ticks=1400,.switches=switches,.checkpoint_seq=1,.mouse_x=960,.mouse_y=540};
    const char* shots[]={"overview","circuit","queue","system","terminal","files"};for(unsigned i=0;i<6;i++){d.view=i;nx_draw(&d);assert(frame[10*CW]==SIDEBAR);save(argv[1],shots[i]);}
    d.view=1;d.selected_job=1;nx_draw(&d);save(argv[1],"bell");d.selected_job=2;nx_draw(&d);save(argv[1],"phase");d.overlay=1;nx_draw(&d);save(argv[1],"console");
    unsigned x,y,vx,vy,vw,vh;nx_viewport(1280,800,&vx,&vy,&vw,&vh);assert(vx==0&&vy==40&&vw==1280&&vh==720);screen.width=1280;screen.height=800;screen.stride=1280;assert(!nx_pointer(10,10,&x,&y));assert(nx_pointer(640,400,&x,&y)&&x==960&&y==540);d.view=0;d.overlay=0;d.mouse_x=640;d.mouse_y=400;nx_draw(&d);assert(frame[0]==BG&&frame[40*1280]==SIDEBAR);save(argv[1],"fallback-1280x800");free(frame);puts("Actual native compositor host preflight: 6 pages, 3 job circuit states, overlay, FHD and letterboxed fallback passed");return 0;
}
