/* Native bounded explorer. Data originates in guest filesystem services.
 * Filter, paging, hit tests and drawing use one exact list projection. */
typedef struct {SciRect bounds,up,refresh,search,clear,volume,list,preview,row[NX_FILE_ROWS],prev,next,open,edit,run;int compact;} FilesLayout;
static void files_copy(char*out,unsigned cap,const char*in){unsigned n=0;if(!cap)return;for(;n+1<cap&&in[n];n++)out[n]=in[n];out[n]=0;}
static int files_ready(const DesktopState*d){return d->file_volume?d->fs2_ready:d->fs_ready;}
static unsigned files_count(const DesktopState*d){return files_ready(d)?(d->file_count>NX_EXPLORER_MAX?NX_EXPLORER_MAX:d->file_count):0;}
static unsigned files_char(unsigned c){return c>='A'&&c<='Z'?c+32:c;}
static const char* files_basename(const char*s){unsigned b=0;for(unsigned i=0;i<59&&s[i];i++)if(s[i]=='/')b=i+1;return s+b;}
static int files_match(const char*name,const char*query){unsigned q=0,n=0;while(q<59&&query[q])q++;while(n<59&&name[n])n++;if(!q)return 1;if(q>n)return 0;for(unsigned i=0;i<=n-q;i++){unsigned j=0;while(j<q&&files_char((unsigned char)name[i+j])==files_char((unsigned char)query[j]))j++;if(j==q)return 1;}return 0;}
static unsigned files_visible_indices(const DesktopState*d,unsigned ids[NX_EXPLORER_MAX]){unsigned n=0;for(unsigned i=0;i<files_count(d);i++){char path[60];files_copy(path,sizeof path,d->file_names[i]);if(files_match(files_basename(path),d->file_query))ids[n++]=i;}return n;}
static unsigned files_page_size(void){return NX_FILE_ROWS;}
static unsigned files_page(const DesktopState*d,unsigned count){unsigned last=count?(count-1)/files_page_size():0;return d->file_page>last?last:d->file_page;}
static int files_selected_visible(const DesktopState*d,const unsigned*ids,unsigned n){for(unsigned i=0;i<n;i++)if(ids[i]==d->file_selected)return 1;return 0;}
static int files_root(const DesktopState*d){return !d->file_path[0]||(d->file_path[0]=='/'&&!d->file_path[1]);}
static FilesLayout files_layout(SciRect b){
    FilesLayout l={0};l.bounds=b;l.compact=b.w<1150||b.h<680;
    int pad=l.compact?14:22, x=b.x+pad,w=b.w-2*pad, ty=b.y+57;
    l.volume=(SciRect){x+w-175,b.y+5,175,38};
    l.up=(SciRect){x,ty,76,44};l.refresh=(SciRect){x+86,ty,96,44};
    l.search=(SciRect){x+192,ty,w-192-68-8,44};l.clear=(SciRect){x+w-68,ty,68,44};
    int top=b.y+121,bottom=b.y+b.h-63,lh=bottom-top,left=(w*55)/100;
    l.list=(SciRect){x,top,left,lh};l.preview=(SciRect){x+left+12,top,w-left-12,lh};
    int row_y=top+48,row_h=(lh-61)/NX_FILE_ROWS;if(row_h>74)row_h=74;
    for(unsigned i=0;i<NX_FILE_ROWS;i++)l.row[i]=(SciRect){x+8,row_y+(int)i*row_h,left-16,row_h-4};
    int by=b.y+b.h-54;
    l.prev=(SciRect){x,by,72,44};l.next=(SciRect){x+82,by,72,44};
    int right=x+w;l.run=(SciRect){right-104,by,104,44};l.edit=(SciRect){right-212,by,98,44};l.open=(SciRect){right-320,by,98,44};return l;
}
static unsigned files_action_rect(const DesktopState*d,SciRect bounds,unsigned x,unsigned y){
    FilesLayout l=files_layout(bounds);unsigned ids[NX_EXPLORER_MAX],n=files_visible_indices(d,ids),p=files_page(d,n),start=p*files_page_size();
    if(!sci_inside(bounds,(int)x,(int)y))return 0;
    if(sci_inside(l.volume,(int)x,(int)y))return NX_FILE_VOLUME;
    if(sci_inside(l.refresh,(int)x,(int)y))return NX_FILE_REFRESH;
    if(!files_ready(d))return 0;
    if(sci_inside(l.up,(int)x,(int)y)&&!files_root(d))return NX_FILE_UP;
    if(sci_inside(l.search,(int)x,(int)y))return NX_FILE_SEARCH;
    if(sci_inside(l.clear,(int)x,(int)y)&&d->file_query[0])return NX_FILE_CLEAR;
    if(sci_inside(l.prev,(int)x,(int)y)&&p)return NX_FILE_PREV;
    if(sci_inside(l.next,(int)x,(int)y)&&start+files_page_size()<n)return NX_FILE_NEXT;
    for(unsigned i=0;i<NX_FILE_ROWS&&start+i<n;i++)if(sci_inside(l.row[i],(int)x,(int)y))return NX_FILE_ROW+ids[start+i];
    if(files_selected_visible(d,ids,n)){
        unsigned sel=d->file_selected;
        if(d->file_kind[sel]==1&&sci_inside(l.open,(int)x,(int)y))return NX_FILE_OPEN;
        if(d->file_kind[sel]==0&&sci_inside(l.edit,(int)x,(int)y))return NX_FILE_EDIT;
        if(d->file_kind[sel]==0&&sci_inside(l.run,(int)x,(int)y))return NX_FILE_RUN;
    }return 0;
}
static unsigned files_client_action(const DesktopState*d,const NxWindow*w,unsigned x,unsigned y){return files_action_rect(d,sci_client(w),x,y);}
static unsigned files_workspace_action(const DesktopState*d,unsigned x,unsigned y){return files_action_rect(d,sci_workspace(),x,y);}
static void files_button(SciRect r,const char*s,int enabled,int primary){rounded(r.x,r.y,r.w,r.h,9,enabled?(primary?MINT:0x31465c):0x1b2a3c);centered(r.x,r.y+28,r.w,6,s,enabled?(primary?0x092921:INK):DIM);}
static void files_item_icon(int x,int y,int folder,uint32_t c){if(folder){rounded(x,y+5,28,21,4,c);rounded(x+2,y,13,9,3,c);rounded(x+3,y+10,22,13,2,0x243b51);}else{rounded(x+4,y,20,27,3,c);fill(x+8,y+7,12,2,0x243b51);fill(x+8,y+12,12,2,0x243b51);fill(x+8,y+17,8,2,0x243b51);}}
static void files_draw(const DesktopState*d,SciRect bounds){
    FilesLayout l=files_layout(bounds);unsigned ids[NX_EXPLORER_MAX],n=files_visible_indices(d,ids),p=files_page(d,n),start=p*files_page_size();int valid=files_selected_visible(d,ids,n),dir=valid&&d->file_kind[d->file_selected]==1,regular=valid&&d->file_kind[d->file_selected]==0;
    int prev_x=clip_x,prev_y=clip_y,prev_r=clip_r,prev_b=clip_b;clip_x=bounds.x;clip_y=bounds.y;clip_r=bounds.x+bounds.w;clip_b=bounds.y+bounds.h;
    fill(bounds.x,bounds.y,bounds.w,bounds.h,0x101c2c);fill(bounds.x,bounds.y,bounds.w,109,0x152536);fill(bounds.x,bounds.y+108,bounds.w,1,LINE);
    int pad=l.compact?14:22,x=bounds.x+pad,w=bounds.w-2*pad;char path[60],num[32];
    for(unsigned i=0;i<60;i++){path[i]=d->file_path[i];if(!path[i])break;}path[59]=0;
    sci_fit(x,bounds.y+28,w-190,l.compact?7:2,"Files",INK);
    sci_fit(x+94,bounds.y+28,w-284,0,path[0]?path:"/",MUTED);
    files_button(l.volume,d->file_volume?"Volume: Hierarchical":"Volume: Legacy",1,0);
    files_button(l.up,"Up",files_ready(d)&&!files_root(d),0);files_button(l.refresh,"Refresh",1,0);files_button(l.clear,"Clear",files_ready(d)&&d->file_query[0],0);
    rounded(l.search.x,l.search.y,l.search.w,l.search.h,9,d->file_search_mode?MINT:LINE);rounded(l.search.x+1,l.search.y+1,l.search.w-2,l.search.h-2,8,INSET);
    dot(l.search.x+18,l.search.y+18,7,DIM);dot(l.search.x+18,l.search.y+18,5,INSET);thick(l.search.x+23,l.search.y+23,l.search.x+29,l.search.y+29,DIM);
    char query[60];for(unsigned i=0;i<60;i++){query[i]=d->file_query[i];if(!query[i])break;}query[59]=0;
    sci_fit(l.search.x+40,l.search.y+28,l.search.w-54,0,query[0]?query:"Find in this folder  (F3)",query[0]?INK:DIM);
    panel(l.list.x,l.list.y,l.list.w,l.list.h);panel(l.preview.x,l.preview.y,l.preview.w,l.preview.h);
    text(l.list.x+14,l.list.y+28,6,"NAME",DIM);right(l.list.x+l.list.w-14,l.list.y+28,6,"TYPE / BYTES",DIM);fill(l.list.x+9,l.list.y+38,l.list.w-18,1,LINE);
    for(unsigned i=0;i<NX_FILE_ROWS&&start+i<n;i++){unsigned k=ids[start+i];SciRect r=l.row[i];int active=k==d->file_selected;rounded(r.x,r.y,r.w,r.h,8,active?0x28455a:0x1b2b40);if(active)fill(r.x+1,r.y+4,3,r.h-8,MINT);
        files_item_icon(r.x+12,r.y+(r.h-27)/2,d->file_kind[k]==1,d->file_kind[k]==1?GOLD:CYAN);
        int base=r.y+r.h/2+5;char name[60];files_copy(name,sizeof name,d->file_names[k]);
        sci_fit(r.x+52,base,r.w-135,l.compact?6:0,files_basename(name),active?INK:MUTED);right(r.x+r.w-12,base,6,d->file_kind[k]==1?"Folder":number(d->file_sizes[k],num),d->file_kind[k]==1?GOLD:DIM);}
    if(!n)sci_wrap(l.list.x+16,l.list.y+82,l.list.w-32,0,!files_ready(d)?"Filesystem unavailable. Retry mount in Terminal.":query[0]?"No matching names in this folder. Clear the search to see all entries.":"No items here. Use Terminal to create files or folders.",4,25,MUTED);
    int px=l.preview.x+16,py=l.preview.y+25,pw=l.preview.w-32;
    sci_fit(px,py,pw,6,"DETAILS",DIM);
    if(valid){char selected[60];unsigned k=d->file_selected,j=0;for(;j<59&&d->file_names[k][j];j++)selected[j]=d->file_names[k][j];selected[j]=0;
        files_item_icon(px,py+20,dir,dir?GOLD:CYAN);sci_fit(px+39,py+40,pw-39,7,files_basename(selected),INK);
        sci_wrap(px,py+72,pw,6,selected,2,20,DIM);
        fill(px,py+94,pw,1,LINE);
        sci_fit(px,py+121,pw,6,dir?"Directory":regular?"File bytes":"Unsupported entry",dir?GOLD:CYAN);
        if(regular){sci_fit(px,py+147,pw,2,number(d->file_len,num),INK);sci_fit(px,py+183,pw,6,"CONTENT PREVIEW  /  FIRST 127 BYTES",DIM);
            int bh=l.preview.y+l.preview.h-(py+193)-12;if(bh>27){rounded(px,py+193,pw,bh,10,INSET);char content[128];for(unsigned j2=0;j2<128;j2++){content[j2]=d->file_preview[j2];if(!content[j2])break;}content[127]=0;sci_wrap(px+11,py+215,pw-22,6,content[0]?content:"Empty file",(unsigned)(bh-12)/20u,20,MUTED);}}
        else if(dir)sci_wrap(px,py+157,pw,0,"Open this directory to browse its contents. Parent navigation stays inside the guest filesystem.",4,25,MUTED);
    }else sci_wrap(px,py+52,pw,0,"Select a visible entry to inspect its path and bounded preview.",3,25,MUTED);
    files_button(l.prev,"Prev",p>0,0);files_button(l.next,"Next",start+files_page_size()<n,0);
    files_button(l.open,"Open",dir,1);files_button(l.edit,"Edit",regular,0);files_button(l.run,"Run",regular,0);
    char status[96];files_copy(status,sizeof status,d->file_status);
    char page_label[32];unsigned a=0,nn=n;page_label[a++]=(char)('1'+p);page_label[a++]='/';page_label[a++]=(char)('1'+(n?(n-1)/NX_FILE_ROWS:0));page_label[a++]=' ';page_label[a++]='p';page_label[a++]='a';page_label[a++]='g';page_label[a++]='e';page_label[a++]=' ';if(nn>=10)page_label[a++]=(char)('0'+nn/10);page_label[a++]=(char)('0'+nn%10);page_label[a++]=' ';page_label[a++]='i';page_label[a++]='t';page_label[a++]='e';page_label[a++]='m';page_label[a++]='s';page_label[a]=0;
    sci_fit(x+165,l.prev.y+19,w-165-330,6,page_label,INK);
    sci_fit(x+165,l.prev.y+37,w-165-330,6,d->file_search_mode?"Enter / Esc finish":status[0]?status:"F3 search  |  arrows select",DIM);
    clip_x=prev_x;clip_y=prev_y;clip_r=prev_r;clip_b=prev_b;
}
