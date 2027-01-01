/* Dedicated legacy primary IDE slave, PIO LBA28. Never write boot disk. */
static inline void outw(uint16_t port,uint16_t v){__asm__ volatile("outw %0,%1"::"a"(v),"Nd"(port));}
static inline uint16_t inw(uint16_t port){uint16_t v;__asm__ volatile("inw %1,%0":"=a"(v):"Nd"(port));return v;}
static int ata_wait(int data){for(unsigned i=0;i<500000;i++){uint8_t s=inb(0x1f7);if(s==0xff||s==0)return 0;if(s&0x80)continue;if(s&0x21)return 0;if(!data||(s&8))return 1;}return 0;}
static int ata_sector(uint32_t lba,void *buf,int write){
    if(lba>2)return 0;
    /* Slave selection, then wait. The writable partition is separately provisioned. */
    outb(0x1f6,(uint8_t)(0xf0|((lba>>24)&15)));for(unsigned i=0;i<4;i++)(void)inb(0x3f6);
    if(!ata_wait(0))return 0;
    outb(0x1f2,1);outb(0x1f3,(uint8_t)lba);outb(0x1f4,(uint8_t)(lba>>8));outb(0x1f5,(uint8_t)(lba>>16));outb(0x1f7,write?0x30:0x20);if(!ata_wait(1))return 0;
    uint8_t *p=buf;for(unsigned i=0;i<256;i++){if(write)outw(0x1f0,(uint16_t)(p[i*2]|((uint16_t)p[i*2+1]<<8)));else{uint16_t v=inw(0x1f0);p[i*2]=(uint8_t)v;p[i*2+1]=(uint8_t)(v>>8);}}
    if(!ata_wait(0))return 0;
    if(write){outb(0x1f7,0xe7);if(!ata_wait(0))return 0;}
    return 1;
}
static unsigned journal_ready(void){uint64_t sector[64];return ata_sector(0,sector,0)&&sector[0]==NX_DISK_MAGIC&&sector[1]==NX_JOURNAL_ID&&sector[2]==2;}
static uint64_t recover_job(NxJob *j){
    NxRecord a,b;int va=ata_sector(1,&a,0)&&nx_record_valid(&a)&&(a.seq&1),vb=ata_sector(2,&b,0)&&nx_record_valid(&b)&&!(b.seq&1);const NxRecord *r=va&&(!vb||a.seq>=b.seq)?&a:vb?&b:0;
    if(!r)return 0;j->done=r->done;j->rng=r->rng;j->hash=r->hash;j->counts[0]=r->counts[0];j->counts[1]=r->counts[1];j->status=0;return r->seq;
}
static int save_job(const NxJob *j,uint64_t *sequence){
    if(!journal_ready()||*sequence==UINT64_MAX)return 0;
    NxRecord a={.magic=NX_REC_MAGIC,.identity=NX_JOURNAL_ID,.seq=*sequence+1,.target=j->target,.done=j->done,.rng=j->rng,.hash=j->hash,.counts={j->counts[0],j->counts[1]},.seed=j->seed,.version=2};a.crc=nx_crc(&a,sizeof(a));
    unsigned slot=(a.seq&1)?1:2;NxRecord check;if(!nx_record_valid(&a)||!ata_sector(slot,&a,1)||!ata_sector(slot,&check,0)||!nx_record_valid(&check)||check.seq!=a.seq||check.hash!=a.hash||check.done!=a.done)return 0;
    *sequence=a.seq;return 1;
}
