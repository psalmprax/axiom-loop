/* Independent actual file-backed block adapter for native Rust ABI test. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <errno.h>
extern int nxfs_mount(void), nxfs_format(void);
extern int nxfs_create(const uint8_t*,uint32_t);
extern int nxfs_write(const uint8_t*,uint32_t,const uint8_t*,uint32_t);
extern int nxfs_read(const uint8_t*,uint32_t,uint8_t*,uint32_t);
extern int nxfs_list(uint32_t,uint8_t*,uint32_t);
extern int nxfs_rename(const uint8_t*,uint32_t,const uint8_t*,uint32_t);
extern int nxfs_delete(const uint8_t*,uint32_t);
static int fd;
static unsigned calls, reads, writes, flushes;
static unsigned fail_at, torn_at, crash_after;
static unsigned range_fail;
static int crash_if(int rc){if(rc&&calls==crash_after)_exit(91);return rc;}
static unsigned configured(const char *n){const char *v=getenv(n);return v?(unsigned)strtoul(v,NULL,10):0;}
int nx_fs_read_sector(uint32_t lba,uint8_t *sector) {
    ++calls;++reads;
    if(lba<3 || lba>36){++range_fail;return 0;}
    if(calls==fail_at)return 0;
    return crash_if(pread(fd,sector,512,(off_t)lba*512)==512);
}
int nx_fs_write_sector(uint32_t lba,const uint8_t *sector) {
    ++calls;++writes;
    if(lba<3 || lba>36){++range_fail;return 0;}
    if(calls==fail_at)return 0;
    if(calls==torn_at){if(pwrite(fd,sector,211,(off_t)lba*512)!=211)return 0;fsync(fd);return 0;}
    return crash_if(pwrite(fd,sector,512,(off_t)lba*512)==512);
}
int nx_fs_flush(void){++calls;++flushes;return crash_if(calls!=fail_at && fsync(fd)==0);}
static int nybble(char c){return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:-1;}
int main(int argc,char **argv){
    if(argc<3)return 2;
    fd=open(argv[1],O_RDWR);if(fd<0){perror("open");return 2;}
    struct stat s;if(fstat(fd,&s)!=0||s.st_size<37*512){fprintf(stderr,"short disk\n");return 2;}
    fail_at=configured("NXFS_FAIL_AT");torn_at=configured("NXFS_TORN_AT");crash_after=configured("NXFS_CRASH_AFTER");
    int mount=nxfs_mount(),rc=mount,datalen=0;
    uint8_t out[1024];memset(out,0xa5,sizeof out);
    if(!strcmp(argv[2],"mount"))goto done;
    if(!strcmp(argv[2],"format")){rc=nxfs_format();goto done;}
    if(mount!=1)goto done;
    if(!strcmp(argv[2],"list") && argc==4){
        rc=nxfs_list((uint32_t)strtoul(argv[3],NULL,10),out,sizeof out);datalen=rc>0?rc:0;goto done;
    }
    if(argc<4){rc=-99;goto done;}
    const uint8_t *path=(const uint8_t*)argv[3];uint32_t len=(uint32_t)strlen(argv[3]);
    if(!strcmp(argv[2],"create"))rc=nxfs_create(path,len);
    else if(!strcmp(argv[2],"delete"))rc=nxfs_delete(path,len);
    else if(!strcmp(argv[2],"rename")&&argc==5)rc=nxfs_rename(path,len,(const uint8_t*)argv[4],(uint32_t)strlen(argv[4]));
    else if(!strcmp(argv[2],"read")){rc=nxfs_read(path,len,out,argc==5?(uint32_t)strtoul(argv[4],NULL,10):sizeof out);datalen=rc>0?rc:0;}
    else if(!strcmp(argv[2],"write")&&argc==5){
        size_t n=strlen(argv[4]);uint8_t *bytes=malloc(n/2+1);if(!bytes||n%2){rc=-99;free(bytes);goto done;}
        for(size_t i=0;i<n/2;i++){int a=nybble(argv[4][2*i]),b=nybble(argv[4][2*i+1]);if(a<0||b<0){free(bytes);return 2;}bytes[i]=(uint8_t)(a*16+b);}
        rc=nxfs_write(path,len,bytes,(uint32_t)(n/2));free(bytes);
    }else rc=-99;
done:
    printf("{\"rc\":%d,\"mount\":%d,\"calls\":%u,\"reads\":%u,\"writes\":%u,\"flushes\":%u,\"range_fail\":%u,\"hex\":\"",rc,mount,calls,reads,writes,flushes,range_fail);
    for(int i=0;i<datalen;i++)printf("%02x",out[i]);puts("\"}");
    if(close(fd)!=0)return 2;
    return 0;
}
