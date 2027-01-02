/* Native test adapter using a regular file, never a physical block device. */
#define _POSIX_C_SOURCE 200809L
#include "filesystem2.h"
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
int nx_fs2_read_sector(uint32_t lba,uint8_t*sector){
 ++calls;++reads;if(lba<37||lba>166){++range_fail;return 0;}if(calls==fail_at)return 0;
 return crash_if(pread(fd,sector,512,(off_t)lba*512)==512);}
int nx_fs2_write_sector(uint32_t lba,const uint8_t*sector){
 ++calls;++writes;if(lba<37||lba>166){++range_fail;return 0;}if(calls==fail_at)return 0;
 if(calls==torn_at){if(pwrite(fd,sector,211,(off_t)lba*512)!=211)return 0;fsync(fd);return 0;}
 return crash_if(pwrite(fd,sector,512,(off_t)lba*512)==512);}
int nx_fs2_flush(void){++calls;++flushes;return crash_if(calls!=fail_at&&fsync(fd)==0);}
static int nybble(char c){return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:-1;}
static int decode(const char*hex,uint8_t*buf,size_t cap){
 size_t n=strlen(hex);if(n%2||n/2>cap)return -1;
 for(size_t i=0;i<n/2;i++){int a=nybble(hex[2*i]),b=nybble(hex[2*i+1]);if(a<0||b<0)return -1;buf[i]=(uint8_t)(a*16+b);}
 return (int)(n/2);
}

int main(int argc,char**argv){
 if(argc<3)return 2;fd=open(argv[1],O_RDWR);if(fd<0)return 2;
 struct stat st;if(fstat(fd,&st)||!S_ISREG(st.st_mode)||st.st_size<167*512)return 2;
 fail_at=configured("NXFS_FAIL_AT");torn_at=configured("NXFS_TORN_AT");crash_after=configured("NXFS_CRASH_AFTER");
 int mount=nxfs2_mount(),rc=mount,datalen=0;uint8_t out[976],data[961];memset(out,0xa5,sizeof out);
 const char*cmd=argv[2];
 if(!strcmp(cmd,"mount"))goto done;
 if(!strcmp(cmd,"format")){rc=nxfs2_format();goto done;}
 if(mount!=1)goto done;
 if(argc<4){rc=-99;goto done;}
 const uint8_t*p=(const uint8_t*)argv[3];uint32_t len=(uint32_t)strlen(argv[3]);
 if(!strcmp(cmd,"mkdir"))rc=nxfs2_mkdir(p,len);
 else if(!strcmp(cmd,"delete"))rc=nxfs2_delete(p,len);
 else if(!strcmp(cmd,"rename")&&argc==5)rc=nxfs2_rename(p,len,(const uint8_t*)argv[4],(uint32_t)strlen(argv[4]));
 else if(!strcmp(cmd,"read")){rc=nxfs2_read(p,len,out,960);datalen=rc>0?rc:0;}
 else if(!strcmp(cmd,"stat")){rc=nxfs2_stat(p,len,out,56);datalen=rc>0?rc:0;}
 else if(!strcmp(cmd,"list")&&argc==5){rc=nxfs2_list(p,len,(uint32_t)strtoul(argv[4],NULL,10),out,59);datalen=rc>0?rc:0;}
 else if(!strcmp(cmd,"read-small"))rc=nxfs2_read(p,len,out,0);
 else if(!strcmp(cmd,"stat-small"))rc=nxfs2_stat(p,len,out,55);
 else if(!strcmp(cmd,"list-small"))rc=nxfs2_list(p,len,0,out,0);
 else if((!strcmp(cmd,"write")||!strcmp(cmd,"create"))&&argc==5){
  int n=decode(argv[4],data,sizeof data);if(n<0){rc=-99;goto done;}
  rc=!strcmp(cmd,"write")?nxfs2_write(p,len,data,(uint32_t)n):nxfs2_create_data(p,len,data,(uint32_t)n);
 }else if(!strcmp(cmd,"write-if")&&argc==7){
  uint8_t sha[32];int n=decode(argv[4],data,sizeof data),h=decode(argv[6],sha,sizeof sha);if(n<0||h<0){rc=-99;goto done;}
  rc=nxfs2_write_if(p,len,data,(uint32_t)n,strtoull(argv[5],NULL,10),sha,(uint32_t)h);
 }else rc=-99;
done:
 unsigned canary=1;for(size_t i=(size_t)datalen;i<sizeof out;i++)if(out[i]!=0xa5)canary=0;
 printf("{\"rc\":%d,\"mount\":%d,\"calls\":%u,\"reads\":%u,\"writes\":%u,\"flushes\":%u,\"range_fail\":%u,\"output_canary\":%u,\"hex\":\"",rc,mount,calls,reads,writes,flushes,range_fail,canary);
 for(int i=0;i<datalen;i++)printf("%02x",out[i]);puts("\"}");
 return close(fd)!=0?2:0;
}
