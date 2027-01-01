/* Dedicated legacy primary IDE slave, PIO LBA28. Never write boot disk. */
static inline void outw(uint16_t port,uint16_t v){__asm__ volatile("outw %0,%1"::"a"(v),"Nd"(port));}
static inline uint16_t inw(uint16_t port){uint16_t v;__asm__ volatile("inw %1,%0":"=a"(v):"Nd"(port));return v;}
static void ata_delay(void){for(unsigned i=0;i<4;i++)(void)inb(0x3f6);}
/* ATA PIO readiness is phase-specific. Completion requires BSY and DRQ
 * clear; accepting DRQ-set as idle can issue a subsequent command into an
 * unfinished transfer. Delay after drive selection/command/last data word. */
static int ata_wait(int data){for(unsigned i=0;i<2000000;i++){uint8_t s=inb(0x1f7);if(s==0xff||s==0)return 0;if(s&0x80)continue;if(s&0x21)return 0;if(!!(s&8)==!!data)return 1;}return 0;}
static int ata_failed(const char*phase){serial("NX02:ATA_PHASE_FAILURE:");serial(phase);serial("\r\n");return 0;}
static int ata_sector(uint32_t lba,void *buf,int write){
    if(lba>33857)return 0;
    /* Slave selection, then wait. The writable partition is separately provisioned. */
    outb(0x1f6,(uint8_t)(0xf0|((lba>>24)&15)));ata_delay();
    if(!ata_wait(0))return ata_failed("select-idle");
    outb(0x1f2,1);outb(0x1f3,(uint8_t)lba);outb(0x1f4,(uint8_t)(lba>>8));outb(0x1f5,(uint8_t)(lba>>16));outb(0x1f7,write?0x30:0x20);ata_delay();if(!ata_wait(1))return ata_failed(write?"write-data":"read-data");
    uint8_t *p=buf;for(unsigned i=0;i<256;i++){if(write)outw(0x1f0,(uint16_t)(p[i*2]|((uint16_t)p[i*2+1]<<8)));else{uint16_t v=inw(0x1f0);p[i*2]=(uint8_t)v;p[i*2+1]=(uint8_t)(v>>8);}}
    ata_delay();if(!ata_wait(0))return ata_failed(write?"write-complete":"read-complete");
    if(write){outb(0x1f7,0xe7);ata_delay();if(!ata_wait(0))return ata_failed("flush-complete");}
    return 1;
}
static unsigned journal_ready(void){uint64_t sector[64];return ata_sector(0,sector,0)&&sector[0]==NX_DISK_MAGIC&&sector[1]==NX_JOURNAL_ID&&sector[2]==2;}
static uint64_t recover_job(NxJob *j){
    NxRecord a,b;int va=ata_sector(1,&a,0)&&nx_record_valid(&a)&&(a.seq&1),vb=ata_sector(2,&b,0)&&nx_record_valid(&b)&&!(b.seq&1);const NxRecord *r=va&&(!vb||a.seq>=b.seq)?&a:vb?&b:0;
    if(!r)return 0;j->done=r->done;j->rng=r->rng;j->hash=r->hash;j->counts[0]=r->counts[0];j->counts[1]=r->counts[1];j->status=0;return r->seq;
}
static int save_job(const NxJob *j,uint64_t *sequence){
    if(*sequence==UINT64_MAX)return ata_failed("sequence-overflow");
    NxRecord a={.magic=NX_REC_MAGIC,.identity=NX_JOURNAL_ID,.seq=*sequence+1,.target=j->target,.done=j->done,.rng=j->rng,.hash=j->hash,.counts={j->counts[0],j->counts[1]},.seed=j->seed,.version=2};a.crc=nx_crc(&a,sizeof(a));
    if(!nx_record_valid(&a))return ata_failed("outgoing-record-semantic");
    unsigned slot=(a.seq&1)?1:2;NxRecord check;
    /* Retry only the same exact record and same dedicated slot; revalidate
     * disk identity before every write and never advance sequence until a
     * complete readback independently passes CRC and semantic replay. */
    for(unsigned attempt=0;attempt<3;attempt++){
        if(!journal_ready()){ata_failed("journal-identity");continue;}
        if(!ata_sector(slot,&a,1)||!ata_sector(slot,&check,0)){ata_failed("slot-io");continue;}
        if(!nx_record_valid(&check)||check.seq!=a.seq||check.hash!=a.hash||check.done!=a.done){ata_failed("slot-readback-semantic");continue;}
        *sequence=a.seq;return 1;
    }
    return 0;
}

/* Rust flat FS media capability: only dedicated slave sectors 3..36.
 * Revalidate disk identity before every access; journal 0..2 unreachable. */
int nx_fs_read_sector(uint32_t lba,uint8_t*buf){return buf&&lba>=3&&lba<=36&&journal_ready()&&ata_sector(lba,buf,0);}
int nx_fs_write_sector(uint32_t lba,const uint8_t*buf){return buf&&lba>=3&&lba<=36&&journal_ready()&&ata_sector(lba,(void*)buf,1);}
int nx_fs_flush(void){if(!journal_ready())return 0;outb(0x1f6,0xf0);ata_delay();if(!ata_wait(0))return 0;outb(0x1f7,0xe7);ata_delay();return ata_wait(0);}

/* Separate bounded hierarchical volume; never write old journal/flat filesystem. */
int nx_fs2_read_sector(uint32_t lba,uint8_t*buf){return buf&&lba>=37&&lba<=166&&journal_ready()&&ata_sector(lba,buf,0);}
int nx_fs2_write_sector(uint32_t lba,const uint8_t*buf){return buf&&lba>=37&&lba<=166&&journal_ready()&&ata_sector(lba,(void*)buf,1);}
int nx_fs2_flush(void){return nx_fs_flush();}

/* Disjoint persistent queue (167..200) and R11 volume (1024..33857).
 * All callbacks verify the separately provisioned primary slave identity. */
static int nx_jobs_read_sector(uint32_t lba,uint8_t*buf){return buf&&lba>=167&&lba<=200&&journal_ready()&&ata_sector(lba,buf,0);}
static int nx_jobs_write_sector(uint32_t lba,const uint8_t*buf){return buf&&lba>=167&&lba<=200&&journal_ready()&&ata_sector(lba,(void*)buf,1);}
static int nx_jobs_flush(void){return nx_fs_flush();}
int nx_fs3_read_sector(uint32_t lba,uint8_t*buf){return buf&&lba>=1024&&lba<=33857&&journal_ready()&&ata_sector(lba,buf,0);}
int nx_fs3_write_sector(uint32_t lba,const uint8_t*buf){return buf&&lba>=1024&&lba<=33857&&journal_ready()&&ata_sector(lba,(void*)buf,1);}
int nx_fs3_flush(void){return nx_fs_flush();}
