/* Native test adapter using a regular file, never a physical block device. */
#define _POSIX_C_SOURCE 200809L
#include "filesystem.h"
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
int nx_fs_read_sector(uint32_t lba,uint8_t*sector){
 ++calls;++reads;if(lba<3||lba>36){++range_fail;return 0;}if(calls==fail_at)return 0;
 return crash_if(pread(fd,sector,512,(off_t)lba*512)==512);}
int nx_fs_write_sector(uint32_t lba,const uint8_t*sector){
 ++calls;++writes;if(lba<3||lba>36){++range_fail;return 0;}if(calls==fail_at)return 0;
 if(calls==torn_at){if(pwrite(fd,sector,211,(off_t)lba*512)!=211)return 0;fsync(fd);return 0;}
 return crash_if(pwrite(fd,sector,512,(off_t)lba*512)==512);}
int nx_fs_flush(void){++calls;++flushes;return crash_if(calls!=fail_at&&fsync(fd)==0);}
static int nybble(char c){return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:-1;}
static int decode(const char*hex,uint8_t*buf,size_t cap){
 size_t n=strlen(hex);if(n%2||n/2>cap)return -1;
 for(size_t i=0;i<n/2;i++){int a=nybble(hex[2*i]),b=nybble(hex[2*i+1]);if(a<0||b<0)return -1;buf[i]=(uint8_t)(a*16+b);}
 return (int)(n/2);
}
int main(int argc,char**argv){
 if(argc<3)return 2;fd=open(argv[1],O_RDWR);if(fd<0)return 2;
 struct stat st;if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size<37*512)return 2;
 fail_at=configured("NXFS_FAIL_AT");torn_at=configured("NXFS_TORN_AT");crash_after=configured("NXFS_CRASH_AFTER");
 int mount=nxfs_mount(),rc=mount,datalen=0;uint8_t out[NXFS_EXPORT_MAX+16],data[961];memset(out,0xa5,sizeof out);
 const char*cmd=argv[2];
 if(!strcmp(cmd,"mount"))goto done;
 if(!strcmp(cmd,"format")){rc=nxfs_format();goto done;}
 if(mount!=1)goto done;
 if(!strcmp(cmd,"export")||!strcmp(cmd,"export-null")){
  uint32_t cap=argc==4?(uint32_t)strtoul(argv[3],NULL,10):NXFS_EXPORT_MAX;
  if(cap>NXFS_EXPORT_MAX){rc=-99;goto done;}
  rc=nxfs_user_export(!strcmp(cmd,"export-null")?NULL:out,cap);datalen=rc>0?rc:0;goto done;
 }
 if(argc<4){rc=-99;goto done;}
 const uint8_t*p=(const uint8_t*)argv[3];uint32_t len=(uint32_t)strlen(argv[3]);
 if(!strcmp(cmd,"raw-create"))rc=nxfs_create(p,len);
 else if(!strcmp(cmd,"delete"))rc=nxfs_delete(p,len);
 else if(!strcmp(cmd,"rename")&&argc==5)rc=nxfs_rename(p,len,(const uint8_t*)argv[4],(uint32_t)strlen(argv[4]));
 else if(!strcmp(cmd,"read")){rc=nxfs_read(p,len,out,960);datalen=rc>0?rc:0;}
 else if(!strcmp(cmd,"stat")||!strcmp(cmd,"stat-null")){
  uint32_t cap=argc==5?(uint32_t)strtoul(argv[4],NULL,10):NXFS_STAT_LEN;
  if(cap>NXFS_EXPORT_MAX){rc=-99;goto done;}
  rc=nxfs_user_stat(p,len,!strcmp(cmd,"stat-null")?NULL:out,cap);datalen=rc>0?rc:0;
 }
 else if(!strcmp(cmd,"copy")&&argc==5)rc=nxfs_user_copy(p,len,(const uint8_t*)argv[4],(uint32_t)strlen(argv[4]));
 else if(!strcmp(cmd,"copy-if")&&argc==7){
  uint8_t sha[32];int n=decode(argv[6],sha,sizeof sha);if(n<0){rc=-99;goto done;}
  rc=nxfs_user_copy_if(p,len,(const uint8_t*)argv[4],(uint32_t)strlen(argv[4]),strtoull(argv[5],NULL,10),sha,(uint32_t)n);
 }
 else if(!strcmp(cmd,"create-null"))rc=nxfs_user_create_data(p,len,NULL,0);
 else if(!strcmp(cmd,"null-data-bad"))rc=nxfs_user_create_data(p,len,NULL,1);
 else if(!strcmp(cmd,"nul-path")){uint8_t bad[]={'/','a',0,'b'};rc=nxfs_user_create_data(bad,sizeof bad,NULL,0);}
 else if((!strcmp(cmd,"write")||!strcmp(cmd,"create-data"))&&argc==5){
  int n=decode(argv[4],data,sizeof data);if(n<0){rc=-99;goto done;}
  rc=!strcmp(cmd,"write")?nxfs_write(p,len,data,(uint32_t)n):nxfs_user_create_data(p,len,data,(uint32_t)n);
 }else rc=-99;
done:
 /* A failed read-only request is required not to write output at all, and
  * a successful output may touch only its advertised byte range. */
 unsigned canary=1;for(size_t i=(size_t)datalen;i<sizeof out;i++)if(out[i]!=0xa5)canary=0;
 printf("{\"rc\":%d,\"mount\":%d,\"calls\":%u,\"reads\":%u,\"writes\":%u,\"flushes\":%u,\"range_fail\":%u,\"output_canary\":%u,\"hex\":\"",rc,mount,calls,reads,writes,flushes,range_fail,canary);
 for(int i=0;i<datalen;i++)printf("%02x",out[i]);puts("\"}");
 return close(fd)!=0?2:0;
}
