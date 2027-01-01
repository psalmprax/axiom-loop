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
    d.shell_enabled=1;d.overlay=0;d.shell_focus=0;nx_draw(&d);assert(frame[0]==0x111d2f);save(argv[1],"shell-desktop");d.shell_launcher=1;nx_draw(&d);save(argv[1],"shell-launcher");d.shell_launcher=0;d.file_count=3;d.fs_ready=1;d.file_selected=1;snprintf(d.file_names[0],33,"/invalid.nq");snprintf(d.file_names[1],33,"/note.txt");snprintf(d.file_names[2],33,"/sample.nq");snprintf(d.file_preview,128,"hello-world");d.file_len=11;d.app_state=2;d.app_original_gates=7;d.app_gates=3;d.app_shots=4096;
    d.windows[5]=(NxWindow){.x=250,.y=78,.w=1230,.h=846,.opened=1,.z=1};d.windows[4]=(NxWindow){.x=592,.y=145,.w=1260,.h=800,.opened=1,.z=2};d.shell_focus=5;d.view=4;nx_draw(&d);save(argv[1],"shell-overlap");unsigned px,py,ww,hh;int cx,cy,cw,ch;shell_client(&d.windows[4],&cx,&cy,&cw,&ch);assert(shell_to_workspace(&d.windows[4],cx+cw/2,cy+ch/2,&px,&py)&&px>=1098&&px<=1101&&py>=538&&py<=541);ww=(unsigned)cw;hh=(unsigned)ch;assert(ww&&hh);d.shell_enabled=0;
    unsigned x,y,vx,vy,vw,vh;nx_viewport(1280,800,&vx,&vy,&vw,&vh);assert(vx==0&&vy==40&&vw==1280&&vh==720);screen.width=1280;screen.height=800;screen.stride=1280;assert(!nx_pointer(10,10,&x,&y));assert(nx_pointer(640,400,&x,&y)&&x==960&&y==540);d.view=0;d.overlay=0;d.mouse_x=640;d.mouse_y=400;nx_draw(&d);assert(frame[0]==BG&&frame[40*1280]==SIDEBAR);save(argv[1],"fallback-1280x800");d.shell_enabled=1;d.shell_focus=0;d.windows[4].opened=0;d.windows[5].opened=0;nx_draw(&d);assert(frame[0]==BG&&frame[40*1280]==0x111d2f);save(argv[1],"shell-fallback-1280x800");free(frame);puts("Actual native compositor host preflight: 6 pages, 3 job circuit states, overlay, desktop shell, launcher, overlapping windows, precise pointer transform and FHD/letterboxed fallback passed");return 0;
}
