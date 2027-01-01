#include "ata_phase.h"
#include <assert.h>
#include <stdio.h>
int main(void){unsigned n=0;for(unsigned x=0;x<256;x++){for(unsigned p=0;p<3;p++){enum NxAtaStatus got=nx_ata_status((uint8_t)x,(enum NxAtaPhase)p);enum NxAtaStatus want;if(x==0||x==255||x>=128)want=NX_ATA_PENDING;else if((x&32)||(p!=0&&(x&1)))want=NX_ATA_ERROR;else if(!(x&64))want=NX_ATA_PENDING;else if(p==1)want=(x&8)?NX_ATA_READY:NX_ATA_PENDING;else want=(x&8)?NX_ATA_PENDING:NX_ATA_READY;assert(got==want);n++;}}
assert(nx_ata_status(0x51,NX_ATA_IDLE)==NX_ATA_READY&&nx_ata_status(0x51,NX_ATA_COMPLETE)==NX_ATA_ERROR);assert(nx_ata_status(0x58,NX_ATA_IDLE)==NX_ATA_PENDING);assert(nx_ata_status(0x58,NX_ATA_DATA)==NX_ATA_READY);assert(nx_ata_status(0x50,NX_ATA_COMPLETE)==NX_ATA_READY);assert(nx_ata_status(0x70,NX_ATA_IDLE)==NX_ATA_ERROR);printf("ATA phase classifier exhaustive %u states; stale ERR idle only, DF/BSY/DRQ strict. PASS\n",n);return 0;}
