/* Native test adapter using a regular file, never a physical block device. */
#define _POSIX_C_SOURCE 200809L
#include "filesystem3.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
static int fd;
static unsigned calls,reads,writes,flushes,fail_at,torn_at,crash_after,range_fail;
static int crash_if(int rc){if(rc&&calls==crash_after)_exit(91);return rc;}
static unsigned configured(const char*n){const char*v=getenv(n);return v?(unsigned)strtoul(v,NULL,10):0;}
int nx_fs3_read_sector(uint32_t lba,uint8_t*sector){
 ++calls;++reads;if(lba<1024||lba>33857){++range_fail;return 0;}if(calls==fail_at)return 0;
 return crash_if(pread(fd,sector,512,(off_t)lba*512)==512);}
int nx_fs3_write_sector(uint32_t lba,const uint8_t*sector){
 ++calls;++writes;if(lba<1024||lba>33857){++range_fail;return 0;}if(calls==fail_at)return 0;
 if(calls==torn_at){if(pwrite(fd,sector,211,(off_t)lba*512)!=211)return 0;fsync(fd);return 0;}
 return crash_if(pwrite(fd,sector,512,(off_t)lba*512)==512);}
int nx_fs3_flush(void){++calls;++flushes;return crash_if(calls!=fail_at&&fsync(fd)==0);}
static int nybble(char c){return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:-1;}
static int decode(const char*hex,uint8_t*buf,size_t cap){
 size_t n=strlen(hex);if(n%2||n/2>cap)return -1;
 for(size_t i=0;i<n/2;i++){int a=nybble(hex[2*i]),b=nybble(hex[2*i+1]);if(a<0||b<0)return -1;buf[i]=(uint8_t)(a*16+b);}
 return (int)(n/2);
}


static uint64_t gen(void){uint8_t b[56];if(nxfs3_stat((const uint8_t*)"/",1,b,56)!=56)return 0;uint64_t g=0;for(int i=0;i<8;i++)g|=(uint64_t)b[8+i]<<(8*i);return g;}
static uint8_t data[65536],out[4112];
static int upload(const uint8_t*p,uint32_t len,const char*filename,unsigned replace,int negative){
 FILE*f=fopen(filename,"rb");if(!f)return -99;size_t n=fread(data,1,sizeof data,f);if(fgetc(f)!=EOF){fclose(f);return -99;}fclose(f);
 uint64_t g=gen(),t=0;int r=nxfs3_stage_begin(p,len,n,replace,g,&t);if(r!=1)return r;
 if(negative==1){if(nxfs3_stage_commit(t)!=-17)return -98;if(nxfs3_stage_abort(t)!=1||nxfs3_stage_commit(t)!=-12)return -98;return 1;}
 if(negative==2){if(nxfs3_stage_write(t,0,data,1)!=1||nxfs3_stage_write(t,0,data,1)!=-18||nxfs3_stage_abort(t)!=1)return -98;return 1;}
 if(negative==3){if(nxfs3_stage_write(t,n,data,1)!=-1||nxfs3_stage_abort(t)!=1)return -98;return 1;}
 if(negative==4){if(nxfs3_stage_begin(p,len,n,replace,g,&t)!=-10)return -98;if(nxfs3_mkdir((const uint8_t*)"/other",6)!=1)return -98;if(nxfs3_stage_write(t,0,data,1)!=-12||nxfs3_stage_commit(t)!=-12||nxfs3_stage_abort(t)!=1)return -98;return 1;}
 // Reverse-order chunk writes exercise offset coverage (including short final chunk).
 for(size_t end=n;end;){size_t start=end>4096?end-4096:0;r=nxfs3_stage_write(t,start,data+start,end-start);if(r!=1)return r;end=start;}
 // No uncommitted file visible. For overwrite, stat still refers to old size/gen.
 uint8_t st[56];r=nxfs3_stat(p,len,st,56);if((replace&&r!=56)||(!replace&&r!=-5))return -98;
 return nxfs3_stage_commit(t);
}
int main(int argc,char**argv){
 if(argc<3)return 2;fd=open(argv[1],O_RDWR);if(fd<0)return 2;
 struct stat st;if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size<(off_t)33858*512)return 2;
 fail_at=configured("NXFS_FAIL_AT");torn_at=configured("NXFS_TORN_AT");crash_after=configured("NXFS_CRASH_AFTER");
 int mount=nxfs3_mount(),rc=mount,datalen=0;unsigned mount_calls=calls;memset(out,0xa5,sizeof out);
 const char*cmd=argv[2];if(!strcmp(cmd,"mount"))goto done;
 if(!strcmp(cmd,"format")){rc=nxfs3_format();goto done;}
 if(mount!=1)goto done;
 if(!strcmp(cmd,"usage")){rc=nxfs3_usage(out,24);datalen=rc>0?rc:0;goto done;}
 if(argc<4){rc=-99;goto done;}
 const uint8_t*p=(const uint8_t*)argv[3];uint32_t len=(uint32_t)strlen(argv[3]);
 if(!strcmp(cmd,"mkdir"))rc=nxfs3_mkdir(p,len);
 else if(!strcmp(cmd,"delete"))rc=nxfs3_delete(p,len);
 else if(!strcmp(cmd,"rename")&&argc==5)rc=nxfs3_rename(p,len,(const uint8_t*)argv[4],(uint32_t)strlen(argv[4]));
 else if(!strcmp(cmd,"stat")){rc=nxfs3_stat(p,len,out,56);datalen=rc>0?rc:0;}
 else if(!strcmp(cmd,"list")&&argc==5){rc=nxfs3_list(p,len,(uint32_t)strtoul(argv[4],NULL,10),out,80);datalen=rc>0?rc:0;}
 else if(!strcmp(cmd,"read")&&argc==7){rc=nxfs3_read_chunk(p,len,(uint32_t)strtoul(argv[4],NULL,10),out,(uint32_t)strtoul(argv[5],NULL,10),strtoull(argv[6],NULL,10));datalen=rc>0?rc:0;}
 else if(!strcmp(cmd,"upload")&&argc==6)rc=upload(p,len,argv[4],(unsigned)atoi(argv[5]),0);
 else if(!strcmp(cmd,"negative")&&argc==6)rc=upload(p,len,argv[4],0,atoi(argv[5]));
 else if((!strcmp(cmd,"create")||!strcmp(cmd,"write"))&&argc==5){int n=decode(argv[4],data,4096);if(n<0){rc=-99;goto done;}rc=!strcmp(cmd,"create")?nxfs3_create_data(p,len,data,n):nxfs3_write_data(p,len,data,n,gen());}
 else rc=-99;
done:
 unsigned canary=1;for(size_t i=(size_t)datalen;i<sizeof out;i++)if(out[i]!=0xa5)canary=0;
 printf("{\"rc\":%d,\"mount\":%d,\"mount_calls\":%u,\"calls\":%u,\"reads\":%u,\"writes\":%u,\"flushes\":%u,\"range_fail\":%u,\"output_canary\":%u,\"hex\":\"",rc,mount,mount_calls,calls,reads,writes,flushes,range_fail,canary);
 for(int i=0;i<datalen;i++)printf("%02x",out[i]);puts("\"}");return close(fd)!=0?2:0;
}
