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
static void studio_hit_tests(const NxWindow*w){
    SciLayout l=sci_layout(sci_client(w));unsigned checks=0;
    for(unsigned i=0;i<6;i++){
      SciRect r=l.nav[i];assert(scientific_client_action(w,(unsigned)(r.x+r.w/2),(unsigned)(r.y+r.h/2))==NX_SCI_SELECT_0+i);
      assert(scientific_client_action(w,(unsigned)(r.x-1),(unsigned)r.y)==0);
      assert(scientific_client_action(w,(unsigned)r.x,(unsigned)(r.y+r.h))==0);
      checks+=3;
    }
    const SciRect r[]={l.run,l.guide,l.back};const unsigned action[]={NX_SCI_RUN,NX_SCI_HELP,NX_SCI_BACK};
    for(unsigned i=0;i<3;i++){assert(scientific_client_action(w,(unsigned)(r[i].x+r[i].w/2),(unsigned)(r[i].y+r[i].h/2))==action[i]);assert(scientific_client_action(w,(unsigned)(r[i].x+r[i].w),(unsigned)(r[i].y+r[i].h-1))==0);checks+=2;}
    assert(!scientific_client_action(w,(unsigned)w->x,(unsigned)w->y));assert(checks==24);
}
static uint64_t studio_hash(SciRect r){uint64_t v=14695981039346656037ull;for(int y=r.y;y<r.y+r.h;y++)for(int x=r.x;x<r.x+r.w;x++){v^=canvas[(unsigned)y*CW+(unsigned)x];v*=1099511628211ull;}return v;}
static void studio_clipping(DesktopState*d,NxWindow w){
    SciRect b=sci_client(&w);canvas=desktop_pixels;
    for(unsigned i=0;i<CW*CH;i++)canvas[i]=0x123456;
    scientific_draw(d,b);
    unsigned changed=0;for(unsigned y=0;y<CH;y++)for(unsigned x=0;x<CW;x++){
        if(sci_inside(b,(int)x,(int)y)){if(canvas[y*CW+x]!=0x123456)changed++;}
        else assert(canvas[y*CW+x]==0x123456);
    }assert(changed>(unsigned)(b.w*b.h)/2);assert(clip_x==0&&clip_y==0&&clip_r==(int)CW&&clip_b==(int)CH);
}
static unsigned test_hit(const DesktopState*d,const NxWindow*w,SciRect r){return files_client_action(d,w,(unsigned)(r.x+r.w/2),(unsigned)(r.y+r.h/2));}
static void explorer_fixture(DesktopState*d){
    d->fs_ready=d->fs2_ready=1;d->file_volume=1;d->file_count=32;d->file_selected=7;d->file_page=1;d->file_search_mode=0;
    snprintf(d->file_path,sizeof d->file_path,"/experiments");
    d->file_query[0]=0;d->file_status[0]=0;
    for(unsigned i=0;i<32;i++){snprintf(d->file_names[i],sizeof d->file_names[i],"/experiments/%s%02u%s",i<4?"samples/":"",i,i<4?"":".nq");
        d->file_kind[i]=(i<4);d->file_sizes[i]=i<4?0:i*13;}
    d->file_len=91;snprintf(d->file_preview,sizeof d->file_preview,"HOST QA fixture: this is a bounded first-127-byte preview of a file. Real guest filesystem contents require QEMU verification.");
}
static void explorer_tests(DesktopState*d,NxWindow w){
    SciRect b=sci_client(&w);FilesLayout l=files_layout(b);unsigned ids[NX_EXPLORER_MAX];
    assert(files_visible_indices(d,ids)==32);assert(files_page(d,32)==1);assert(files_page_size()==6);
    for(unsigned i=0;i<6;i++){SciRect r=l.row[i];assert(test_hit(d,&w,r)==NX_FILE_ROW+6+i);
       assert(!files_client_action(d,&w,(unsigned)(r.x-1),(unsigned)r.y));assert(!files_client_action(d,&w,(unsigned)r.x,(unsigned)(r.y+r.h)));}
    assert(test_hit(d,&w,l.volume)==NX_FILE_VOLUME&&test_hit(d,&w,l.up)==NX_FILE_UP&&test_hit(d,&w,l.refresh)==NX_FILE_REFRESH);
    assert(test_hit(d,&w,l.search)==NX_FILE_SEARCH&&test_hit(d,&w,l.clear)==0);
    assert(test_hit(d,&w,l.prev)==NX_FILE_PREV&&test_hit(d,&w,l.next)==NX_FILE_NEXT);
    assert(test_hit(d,&w,l.open)==0&&test_hit(d,&w,l.edit)==NX_FILE_EDIT&&test_hit(d,&w,l.run)==NX_FILE_RUN);
    d->file_page=99;assert(files_page(d,32)==5&&test_hit(d,&w,l.next)==0);
    assert(test_hit(d,&w,l.row[0])==NX_FILE_ROW+30&&test_hit(d,&w,l.row[1])==NX_FILE_ROW+31&&test_hit(d,&w,l.row[2])==0);
    snprintf(d->file_query,sizeof d->file_query,"07.NQ");assert(files_visible_indices(d,ids)==1&&ids[0]==7);
    assert(test_hit(d,&w,l.row[0])==NX_FILE_ROW+7&&test_hit(d,&w,l.row[1])==0&&test_hit(d,&w,l.clear)==NX_FILE_CLEAR);
    snprintf(d->file_query,sizeof d->file_query,"NO MATCH");assert(!files_visible_indices(d,ids)&&test_hit(d,&w,l.edit)==0&&test_hit(d,&w,l.run)==0);
    d->file_query[0]=0;d->file_selected=2;d->file_page=0;
    assert(test_hit(d,&w,l.open)==NX_FILE_OPEN&&test_hit(d,&w,l.edit)==0&&test_hit(d,&w,l.run)==0);
    d->fs2_ready=0;assert(!files_visible_indices(d,ids)&&test_hit(d,&w,l.open)==0&&test_hit(d,&w,l.search)==0&&test_hit(d,&w,l.refresh)==NX_FILE_REFRESH&&test_hit(d,&w,l.volume)==NX_FILE_VOLUME);
    d->fs2_ready=1;d->file_selected=NX_EXPLORER_MAX;assert(test_hit(d,&w,l.open)==0);
    snprintf(d->file_path,sizeof d->file_path,"/");assert(test_hit(d,&w,l.up)==0);
    explorer_fixture(d);canvas=desktop_pixels;for(unsigned i=0;i<CW*CH;i++)canvas[i]=0x123456;files_draw(d,b);
    unsigned changed=0;for(unsigned y=0;y<CH;y++)for(unsigned x=0;x<CW;x++){
        if(sci_inside(b,(int)x,(int)y)){if(canvas[y*CW+x]!=0x123456)changed++;}
        else assert(canvas[y*CW+x]==0x123456);
    }assert(changed>(unsigned)(b.w*b.h)/2&&clip_x==0&&clip_y==0&&clip_r==(int)CW&&clip_b==(int)CH);
}
int main(int argc,char**argv){assert(argc==2);uint32_t*frame=calloc(CW*CH,sizeof(*frame));assert(frame);screen=(Display){(uint64_t)(uintptr_t)frame,CW*CH*4,CW,CH,CW,1};NxJob jobs[]={preset_stream_10m,preset_entangle,preset_phase};unsigned switches=0;for(unsigned i=0;i<3;i++){while(jobs[i].done<jobs[i].target){assert(nx_step(&jobs[i]));switches++;}}
    assert(jobs[0].counts[0]==213657&&jobs[0].counts[1]==36343&&jobs[1].counts[3]==4072&&jobs[2].counts[6]==3510);
    DesktopState d={.jobs={&jobs[0],&jobs[1],&jobs[2]},.completed=3,.faults=2,.nx_enabled=1,.storage_ok=1,.mouse_present=1,.sparse_verified=1,.ticks=1400,.switches=switches,.checkpoint_seq=1,.mouse_x=960,.mouse_y=540};
    const char* shots[]={"overview","circuit","queue","system","terminal","files"};for(unsigned i=0;i<6;i++){d.view=i;nx_draw(&d);assert(frame[10*CW]==SIDEBAR);save(argv[1],shots[i]);}
    d.view=1;d.selected_job=1;nx_draw(&d);save(argv[1],"bell");d.selected_job=2;nx_draw(&d);save(argv[1],"phase");d.overlay=1;nx_draw(&d);save(argv[1],"console");
    d.shell_enabled=1;d.overlay=0;d.shell_focus=0;nx_draw(&d);assert(frame[0]==0x111d2f);save(argv[1],"shell-desktop");d.shell_launcher=1;nx_draw(&d);save(argv[1],"shell-launcher");d.shell_launcher=0;d.file_count=3;d.fs_ready=1;d.file_selected=1;snprintf(d.file_names[0],33,"/invalid.nq");snprintf(d.file_names[1],33,"/note.txt");snprintf(d.file_names[2],33,"/sample.nq");snprintf(d.file_preview,128,"hello-world");d.file_len=11;d.app_state=2;d.app_original_gates=7;d.app_gates=3;d.app_shots=4096;
    d.windows[5]=(NxWindow){.x=250,.y=78,.w=1230,.h=846,.opened=1,.z=1};d.windows[4]=(NxWindow){.x=592,.y=145,.w=1260,.h=800,.opened=1,.z=2};d.shell_focus=5;d.view=4;nx_draw(&d);save(argv[1],"shell-overlap");unsigned px,py,ww,hh;int cx,cy,cw,ch;shell_client(&d.windows[4],&cx,&cy,&cw,&ch);assert(shell_to_workspace(&d.windows[4],cx+cw/2,cy+ch/2,&px,&py)&&px>=1098&&px<=1101&&py>=538&&py<=541);ww=(unsigned)cw;hh=(unsigned)ch;assert(ww&&hh);d.shell_enabled=0;
    /* The actual Studio painter and hit map share geometry. This is native
       compositor host QA, not a claim that a guest service executed. */
    NxWindow layouts[]={ {.x=530,.y=82,.w=1290,.h=850,.opened=1,.z=3},
      {.x=90,.y=80,.w=860,.h=620,.opened=1,.z=3},
      {.x=8,.y=54,.w=1904,.h=928,.opened=1,.z=3} };
    d.scientific_selection=0;d.scientific_view_mode=0;d.scientific_status=0;d.scientific_result_selection=0;
    for(unsigned i=0;i<3;i++){studio_hit_tests(&layouts[i]);studio_clipping(&d,layouts[i]);}
    for(unsigned i=0;i<6;i++){unsigned x=654+(i%3)*207+75,y=521+(i/3)*174+60;assert(shell_launcher_app_at(x,y)==i);}
    assert(shell_launcher_app_at(1345,590)==6);assert(shell_launcher_app_at(1262,590)==NX_DESKTOP_APPS);
    assert(shell_shortcut_app_at(83,690)==6);assert(shell_shortcut_app_at(180,690)==NX_DESKTOP_APPS);
    SciLayout fsci=sci_layout(sci_workspace());assert(scientific_workspace_action((unsigned)(fsci.run.x+20),(unsigned)(fsci.run.y+20))==NX_SCI_RUN);
    d.shell_enabled=1;d.shell_focus=7;d.view=6;d.windows[6]=layouts[0];nx_draw(&d);save(argv[1],"science-studio-idle");
    d.scientific_status=1;d.scientific_result_selection=0;d.scientific_run_count=1;d.scientific_view_mode=1;
    snprintf(d.scientific_title,sizeof d.scientific_title,"HOST QA fixture - native service state");
    snprintf(d.scientific_detail,sizeof d.scientific_detail,"Fixture only: example exact matrix result. Guest execution must be verified by QEMU.");
    nx_draw(&d);save(argv[1],"science-studio-receipt-fixture");
    d.scientific_selection=4;SciRect br=sci_client(&d.windows[6]);
    scientific_draw(&d,br);uint64_t stale=studio_hash(br);d.scientific_status=0;scientific_draw(&d,br);assert(studio_hash(br)==stale);
    d.scientific_status=3;d.scientific_result_selection=4;d.scientific_run_count=2;
    snprintf(d.scientific_title,sizeof d.scientific_title,"HOST QA fixture - host route refused");
    snprintf(d.scientific_detail,sizeof d.scientific_detail,"No guest host transport. No scientific discovery result is claimed.");
    d.windows[6]=layouts[1];nx_draw(&d);save(argv[1],"science-studio-compact-host-boundary");
    d.windows[6]=layouts[2];d.scientific_view_mode=2;nx_draw(&d);save(argv[1],"science-studio-maximized-guide");
    d.shell_enabled=0;d.view=6;d.scientific_view_mode=0;nx_draw(&d);save(argv[1],"science-studio-fullscreen");
    d.windows[6].opened=0;d.shell_focus=0;d.scientific_status=0;
    explorer_fixture(&d);for(unsigned i=0;i<3;i++)explorer_tests(&d,layouts[i]);
    FilesLayout fl=files_layout(sci_workspace());assert(files_workspace_action(&d,(unsigned)(fl.row[1].x+20),(unsigned)(fl.row[1].y+10))==NX_FILE_ROW+7);
    d.shell_enabled=1;d.shell_focus=6;d.view=5;d.windows[4].opened=0;d.windows[5]=layouts[0];nx_draw(&d);save(argv[1],"explorer-normal-host-fixture");
    d.windows[5]=layouts[1];nx_draw(&d);save(argv[1],"explorer-compact-host-fixture");
    d.windows[5]=layouts[2];snprintf(d.file_query,sizeof d.file_query,"07.NQ");d.file_search_mode=1;nx_draw(&d);save(argv[1],"explorer-filter-host-fixture");
    d.file_query[0]=0;d.file_search_mode=0;d.file_page=0;d.file_selected=2;nx_draw(&d);save(argv[1],"explorer-directory-host-fixture");
    d.fs2_ready=0;nx_draw(&d);save(argv[1],"explorer-unavailable-host-fixture");
    d.fs2_ready=1;d.shell_enabled=0;d.file_selected=7;d.file_page=1;nx_draw(&d);save(argv[1],"explorer-fullscreen-host-fixture");
    puts("Native explorer host QA: 32 rows, six/page, filtered raw index and empty/refusal controls, folder/edit/run separation, 3 sizes, exact clip and full-screen hit mapping passed.");
    unsigned x,y,vx,vy,vw,vh;nx_viewport(1280,800,&vx,&vy,&vw,&vh);assert(vx==0&&vy==40&&vw==1280&&vh==720);screen.width=1280;screen.height=800;screen.stride=1280;assert(!nx_pointer(10,10,&x,&y));assert(nx_pointer(640,400,&x,&y)&&x==960&&y==540);d.view=0;d.overlay=0;d.mouse_x=640;d.mouse_y=400;nx_draw(&d);assert(frame[0]==BG&&frame[40*1280]==SIDEBAR);save(argv[1],"fallback-1280x800");d.shell_enabled=1;d.shell_focus=0;d.windows[4].opened=0;d.windows[5].opened=0;nx_draw(&d);assert(frame[0]==BG&&frame[40*1280]==0x111d2f);save(argv[1],"shell-fallback-1280x800");free(frame);puts("Actual native compositor host preflight: 6 pages, 3 job circuit states, overlay, desktop shell, launcher, overlapping windows, precise pointer transform, actual responsive Scientific Studio geometry/clipping/hit-tests, and FHD/letterboxed fallback passed");return 0;
}
