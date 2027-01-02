/* Native bounded explorer. Data originates in guest filesystem services.
 * Filter, paging, hit tests and drawing use one exact list projection. */
typedef struct {SciRect bounds,up,refresh,search,clear,new_file,copy_file,rename_file,volume,list,preview,row[NX_FILE_ROWS],prev,next,open,edit,run,submit,chunk_prev,chunk_next,chunk_home;int compact;} FilesLayout;
static void files_copy(char*out,unsigned cap,const char*in){unsigned n=0;if(!cap)return;for(;n+1<cap&&in[n];n++)out[n]=in[n];out[n]=0;}
static int files_ready(const DesktopState*d){return d->file_volume==2?d->fs3_ready:d->file_volume==1?d->fs2_ready:d->file_volume==0?d->fs_ready:0;}
static unsigned files_count(const DesktopState*d){return files_ready(d)?(d->file_count>NX_EXPLORER_MAX?NX_EXPLORER_MAX:d->file_count):0;}
static unsigned files_char(unsigned c){return c>='A'&&c<='Z'?c+32:c;}
static const char* files_basename(const char*s){unsigned b=0;for(unsigned i=0;i<NX_FILE_PATH-1&&s[i];i++)if(s[i]=='/')b=i+1;return s+b;}
static int files_match(const char*name,const char*query){unsigned q=0,n=0;while(q<NX_FILE_PATH-1&&query[q])q++;while(n<NX_FILE_PATH-1&&name[n])n++;if(!q)return 1;if(q>n)return 0;for(unsigned i=0;i<=n-q;i++){unsigned j=0;while(j<q&&files_char((unsigned char)name[i+j])==files_char((unsigned char)query[j]))j++;if(j==q)return 1;}return 0;}
static unsigned files_visible_indices(const DesktopState*d,unsigned ids[NX_EXPLORER_MAX]){unsigned n=0;for(unsigned i=0;i<files_count(d);i++){char path[NX_FILE_PATH];files_copy(path,sizeof path,d->file_names[i]);if(files_match(files_basename(path),d->file_query))ids[n++]=i;}return n;}
static unsigned files_page_size(void){return NX_FILE_ROWS;}
static unsigned files_page(const DesktopState*d,unsigned count){unsigned last=count?(count-1)/files_page_size():0;return d->file_page>last?last:d->file_page;}
static int files_selected_visible(const DesktopState*d,const unsigned*ids,unsigned n){for(unsigned i=0;i<n;i++)if(ids[i]==d->file_selected)return 1;return 0;}
static int files_root(const DesktopState*d){return !d->file_path[0]||(d->file_path[0]=='/'&&!d->file_path[1]);}
static int files_preview_valid(const DesktopState*d){return d->file_volume!=2||(d->file_preview_ready&&d->file_preview_index==d->file_selected&&d->file_preview_offset<=d->file_len&&d->file_preview_len<=NX_FILE_CHUNK&&d->file_preview_len<=d->file_len-d->file_preview_offset&&d->file_preview_generation);}
static int files_chunk_has_next(const DesktopState*d){return d->file_volume==2&&files_preview_valid(d)&&d->file_preview_len&&d->file_preview_len<d->file_len-d->file_preview_offset;}
static int files_small_action(const DesktopState*d){return d->file_volume!=2||(files_preview_valid(d)&&d->file_len<=960);}
static int files_can_submit(const DesktopState*d){return d->task_ready&&files_small_action(d);}
static unsigned files_append(char*out,unsigned cap,unsigned at,const char*s){while(at+1<cap&&*s)out[at++]=*s++;out[at]=0;return at;}
static FilesLayout files_layout(SciRect b){
    FilesLayout l={0};l.bounds=b;l.compact=b.w<1150||b.h<680;
    int pad=l.compact?14:22, x=b.x+pad,w=b.w-2*pad, ty=b.y+57;
    l.volume=(SciRect){x+w-175,b.y+5,175,38};
    l.up=(SciRect){x,ty,76,44};l.refresh=(SciRect){x+86,ty,96,44};
    int r=x+w;int aw=l.compact?70:98,ag=8;
    l.clear=(SciRect){r-68,ty,68,44};
    l.rename_file=(SciRect){r-68-ag-aw,ty,aw,44};
    l.copy_file=(SciRect){l.rename_file.x-ag-aw,ty,aw,44};
    l.new_file=(SciRect){l.copy_file.x-ag-aw,ty,aw,44};
    l.search=(SciRect){x+192,ty,l.new_file.x-ag-(x+192),44};
    int top=b.y+121,bottom=b.y+b.h-63,lh=bottom-top,left=(w*55)/100;
    l.list=(SciRect){x,top,left,lh};l.preview=(SciRect){x+left+12,top,w-left-12,lh};
    int px=l.preview.x+16,py=l.preview.y+25,pw=l.preview.w-32;
    l.chunk_home=(SciRect){px,py+160,70,30};l.chunk_prev=(SciRect){px+78,py+160,72,30};l.chunk_next=(SciRect){px+158,py+160,pw>240?82:pw-158,30};
    int row_y=top+48,row_h=(lh-61)/NX_FILE_ROWS;if(row_h>74)row_h=74;
    for(unsigned i=0;i<NX_FILE_ROWS;i++)l.row[i]=(SciRect){x+8,row_y+(int)i*row_h,left-16,row_h-4};
    int by=b.y+b.h-54;
    l.prev=(SciRect){x,by,72,44};l.next=(SciRect){x+82,by,72,44};
    int right=x+w;l.run=(SciRect){right-104,by,104,44};l.edit=(SciRect){right-212,by,98,44};l.open=(SciRect){right-320,by,98,44};l.submit=(SciRect){right-428,by,98,44};return l;
}
static unsigned files_action_rect(const DesktopState*d,SciRect bounds,unsigned x,unsigned y){
    FilesLayout l=files_layout(bounds);unsigned ids[NX_EXPLORER_MAX],n=files_visible_indices(d,ids),p=files_page(d,n),start=p*files_page_size();
    if(!sci_inside(bounds,(int)x,(int)y))return 0;
    if(sci_inside(l.volume,(int)x,(int)y))return NX_FILE_VOLUME;
    if(sci_inside(l.refresh,(int)x,(int)y))return NX_FILE_REFRESH;
    if(!files_ready(d))return 0;
    if(sci_inside(l.up,(int)x,(int)y)&&!files_root(d))return NX_FILE_UP;
    if(sci_inside(l.search,(int)x,(int)y))return NX_FILE_SEARCH;
    if(!d->file_volume&&sci_inside(l.new_file,(int)x,(int)y))return NX_FILE_NEW;
    if(sci_inside(l.clear,(int)x,(int)y)&&d->file_query[0])return NX_FILE_CLEAR;
    if(sci_inside(l.prev,(int)x,(int)y)&&p)return NX_FILE_PREV;
    if(sci_inside(l.next,(int)x,(int)y)&&start+files_page_size()<n)return NX_FILE_NEXT;
    for(unsigned i=0;i<NX_FILE_ROWS&&start+i<n;i++)if(sci_inside(l.row[i],(int)x,(int)y))return NX_FILE_ROW+ids[start+i];
    if(files_selected_visible(d,ids,n)){
        unsigned sel=d->file_selected;
        if(!d->file_volume&&!d->file_kind[sel]&&sci_inside(l.copy_file,(int)x,(int)y))return NX_FILE_COPY;
        if(!d->file_volume&&!d->file_kind[sel]&&sci_inside(l.rename_file,(int)x,(int)y))return NX_FILE_RENAME;
        if(d->file_kind[sel]==1&&sci_inside(l.open,(int)x,(int)y))return NX_FILE_OPEN;
        if(d->file_kind[sel]==0&&files_small_action(d)&&sci_inside(l.edit,(int)x,(int)y))return NX_FILE_EDIT;
        if(d->file_kind[sel]==0&&files_small_action(d)&&sci_inside(l.run,(int)x,(int)y))return NX_FILE_RUN;
        if(d->file_kind[sel]==0&&files_can_submit(d)&&sci_inside(l.submit,(int)x,(int)y))return NX_FILE_SUBMIT;
        if(d->file_kind[sel]==0&&d->file_volume==2&&files_preview_valid(d)){
            if(d->file_preview_offset&&sci_inside(l.chunk_home,(int)x,(int)y))return NX_FILE_CHUNK_HOME;
            if(d->file_preview_offset&&sci_inside(l.chunk_prev,(int)x,(int)y))return NX_FILE_CHUNK_PREV;
            if(files_chunk_has_next(d)&&sci_inside(l.chunk_next,(int)x,(int)y))return NX_FILE_CHUNK_NEXT;}
    }return 0;
}
static unsigned files_client_action(const DesktopState*d,const NxWindow*w,unsigned x,unsigned y){return files_action_rect(d,sci_client(w),x,y);}
static unsigned files_workspace_action(const DesktopState*d,unsigned x,unsigned y){return files_action_rect(d,sci_workspace(),x,y);}
static void files_button(SciRect r,const char*s,int enabled,int primary){rounded(r.x,r.y,r.w,r.h,9,enabled?(primary?MINT:0x31465c):0x1b2a3c);centered(r.x,r.y+r.h/2+5,r.w,6,s,enabled?(primary?0x092921:INK):DIM);}
static void files_item_icon(int x,int y,int folder,uint32_t c){if(folder){rounded(x,y+5,28,21,4,c);rounded(x+2,y,13,9,3,c);rounded(x+3,y+10,22,13,2,0x243b51);}else{rounded(x+4,y,20,27,3,c);fill(x+8,y+7,12,2,0x243b51);fill(x+8,y+12,12,2,0x243b51);fill(x+8,y+17,8,2,0x243b51);}}
static void files_draw(const DesktopState*d,SciRect bounds){
    FilesLayout l=files_layout(bounds);unsigned ids[NX_EXPLORER_MAX],n=files_visible_indices(d,ids),p=files_page(d,n),start=p*files_page_size();int valid=files_selected_visible(d,ids,n),dir=valid&&d->file_kind[d->file_selected]==1,regular=valid&&d->file_kind[d->file_selected]==0;
    int prev_x=clip_x,prev_y=clip_y,prev_r=clip_r,prev_b=clip_b;clip_x=bounds.x;clip_y=bounds.y;clip_r=bounds.x+bounds.w;clip_b=bounds.y+bounds.h;
    fill(bounds.x,bounds.y,bounds.w,bounds.h,0x101c2c);fill(bounds.x,bounds.y,bounds.w,109,0x152536);fill(bounds.x,bounds.y+108,bounds.w,1,LINE);
    int pad=l.compact?14:22,x=bounds.x+pad,w=bounds.w-2*pad;char path[NX_FILE_PATH],num[32];
    for(unsigned i=0;i<NX_FILE_PATH;i++){path[i]=d->file_path[i];if(!path[i])break;}path[NX_FILE_PATH-1]=0;
    sci_fit(x,bounds.y+28,w-190,l.compact?7:2,"Files",INK);
    sci_fit(x+94,bounds.y+28,w-284,0,path[0]?path:"/",MUTED);
    files_button(l.volume,d->file_volume==2?"Volume: Stream":d->file_volume==1?"Volume: Hierarchical":"Volume: Legacy",1,0);
    if(d->file_usage_valid&&files_ready(d)){char u[112];unsigned t=0;t=files_append(u,sizeof u,t,number(d->file_used_entries,num));t=files_append(u,sizeof u,t," / ");t=files_append(u,sizeof u,t,number(d->file_max_entries,num));t=files_append(u,sizeof u,t," entries  |  ");t=files_append(u,sizeof u,t,number(d->file_used_bytes,num));t=files_append(u,sizeof u,t," bytes  |  file cap ");t=files_append(u,sizeof u,t,number(d->file_max_file_bytes,num));if(d->file_staging_active)files_append(u,sizeof u,t,"  |  staging");sci_fit(x+94,bounds.y+47,w-284,6,u,DIM);}
    files_button(l.up,"Up",files_ready(d)&&!files_root(d),0);files_button(l.refresh,"Refresh",1,0);files_button(l.clear,"Clear",files_ready(d)&&d->file_query[0],0);
    files_button(l.new_file,"New",files_ready(d)&&!d->file_volume,0);files_button(l.copy_file,"Copy",regular&&!d->file_volume,0);files_button(l.rename_file,"Rename",regular&&!d->file_volume,0);
    rounded(l.search.x,l.search.y,l.search.w,l.search.h,9,d->file_search_mode?MINT:LINE);rounded(l.search.x+1,l.search.y+1,l.search.w-2,l.search.h-2,8,INSET);
    dot(l.search.x+18,l.search.y+18,7,DIM);dot(l.search.x+18,l.search.y+18,5,INSET);thick(l.search.x+23,l.search.y+23,l.search.x+29,l.search.y+29,DIM);
    char query[NX_FILE_PATH];for(unsigned i=0;i<NX_FILE_PATH;i++){query[i]=d->file_query[i];if(!query[i])break;}query[NX_FILE_PATH-1]=0;
    sci_fit(l.search.x+40,l.search.y+28,l.search.w-54,0,query[0]?query:"Find in this folder  (F3)",query[0]?INK:DIM);
    panel(l.list.x,l.list.y,l.list.w,l.list.h);panel(l.preview.x,l.preview.y,l.preview.w,l.preview.h);
    text(l.list.x+14,l.list.y+28,6,"NAME",DIM);right(l.list.x+l.list.w-14,l.list.y+28,6,"TYPE / BYTES",DIM);fill(l.list.x+9,l.list.y+38,l.list.w-18,1,LINE);
    for(unsigned i=0;i<NX_FILE_ROWS&&start+i<n;i++){unsigned k=ids[start+i];SciRect r=l.row[i];int active=k==d->file_selected;rounded(r.x,r.y,r.w,r.h,8,active?0x28455a:0x1b2b40);if(active)fill(r.x+1,r.y+4,3,r.h-8,MINT);
        files_item_icon(r.x+12,r.y+(r.h-27)/2,d->file_kind[k]==1,d->file_kind[k]==1?GOLD:CYAN);
        int base=r.y+r.h/2+5;char name[NX_FILE_PATH];files_copy(name,sizeof name,d->file_names[k]);
        sci_fit(r.x+52,base,r.w-135,l.compact?6:0,files_basename(name),active?INK:MUTED);right(r.x+r.w-12,base,6,d->file_kind[k]==1?"Folder":number(d->file_sizes[k],num),d->file_kind[k]==1?GOLD:DIM);}
    if(!n)sci_wrap(l.list.x+16,l.list.y+82,l.list.w-32,0,!files_ready(d)?"Filesystem unavailable. Retry mount in Terminal.":query[0]?"No matching names in this folder. Clear the search to see all entries.":"No items here. Use Terminal to create files or folders.",4,25,MUTED);
    int px=l.preview.x+16,py=l.preview.y+25,pw=l.preview.w-32;
    sci_fit(px,py,pw,6,"DETAILS",DIM);
    if(valid){char selected[NX_FILE_PATH];unsigned k=d->file_selected,j=0;for(;j<NX_FILE_PATH-1&&d->file_names[k][j];j++)selected[j]=d->file_names[k][j];selected[j]=0;
        files_item_icon(px,py+20,dir,dir?GOLD:CYAN);sci_fit(px+39,py+40,pw-39,7,files_basename(selected),INK);
        sci_wrap(px,py+72,pw,6,selected,2,20,DIM);
        fill(px,py+94,pw,1,LINE);
        sci_fit(px,py+121,pw,6,dir?"Directory":regular?"File bytes":"Unsupported entry",dir?GOLD:CYAN);
        if(regular){sci_fit(px,py+147,pw,2,number(d->file_len,num),INK);
            if(d->file_volume==2){int ok=files_preview_valid(d);files_button(l.chunk_home,"First",ok&&d->file_preview_offset,0);files_button(l.chunk_prev,"Back",ok&&d->file_preview_offset,0);files_button(l.chunk_next,"Next bytes",files_chunk_has_next(d),0);
                if(ok){char range[80];unsigned t=0;t=files_append(range,sizeof range,t,"BYTES ");t=files_append(range,sizeof range,t,number(d->file_preview_offset,num));t=files_append(range,sizeof range,t,"..");t=files_append(range,sizeof range,t,number(d->file_preview_offset+d->file_preview_len,num));t=files_append(range,sizeof range,t," (END EXCLUSIVE)");sci_fit(px,py+208,pw,6,range,DIM);}else sci_fit(px,py+208,pw,6,"PREVIEW UNAVAILABLE OR STALE",ERROR);
            }else sci_fit(px,py+183,pw,6,"CONTENT PREVIEW  /  FIRST 127 BYTES",DIM);
            int by=py+(d->file_volume==2?218:193),bh=l.preview.y+l.preview.h-by-12;if(bh>27){rounded(px,by,pw,bh,10,INSET);char content[128];for(unsigned j2=0;j2<128;j2++){content[j2]=d->file_preview[j2];if(!content[j2])break;}content[127]=0;if(d->file_volume==2){if(!files_preview_valid(d))content[0]=0;else content[d->file_preview_len]=0;}sci_wrap(px+11,by+22,pw-22,6,content[0]?content:files_preview_valid(d)?"Empty preview":"Re-select or refresh the entry",(unsigned)(bh-12)/20u,20,MUTED);}}
        else if(dir)sci_wrap(px,py+157,pw,0,"Open this directory to browse its contents. Parent navigation stays inside the guest filesystem.",4,25,MUTED);
    }else sci_wrap(px,py+52,pw,0,"Select a visible entry to inspect its path and bounded preview.",3,25,MUTED);
    files_button(l.prev,"Prev",p>0,0);files_button(l.next,"Next",start+files_page_size()<n,0);
    files_button(l.submit,"Queue",regular&&files_can_submit(d),0);files_button(l.open,"Open",dir,1);files_button(l.edit,"Edit",regular&&files_small_action(d),0);files_button(l.run,"Run",regular&&files_small_action(d),0);
    char status[96];files_copy(status,sizeof status,d->file_status);
    char page_label[64];unsigned a=0;a=files_append(page_label,sizeof page_label,a,number(p+1,num));a=files_append(page_label,sizeof page_label,a,"/");a=files_append(page_label,sizeof page_label,a,number(n?(n-1)/NX_FILE_ROWS+1:1,num));a=files_append(page_label,sizeof page_label,a," page  |  ");a=files_append(page_label,sizeof page_label,a,number(n,num));files_append(page_label,sizeof page_label,a," items");
    sci_fit(x+165,l.prev.y+19,w-165-438,6,page_label,INK);
    sci_fit(x+165,l.prev.y+37,w-165-438,6,d->file_search_mode?"Enter / Esc finish":status[0]?status:regular&&!files_small_action(d)?"Large file: browse bytes only":"F3 search  |  arrows select",DIM);
    clip_x=prev_x;clip_y=prev_y;clip_r=prev_r;clip_b=prev_b;
}
