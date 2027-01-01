#ifndef NX_ATA_PHASE_H
#define NX_ATA_PHASE_H
#include <stdint.h>
/* TCG ATA status may transiently be zero/all-ones during a phase handoff.
 * Neither means ready. BSY masks other status bits while asserted. A stale ERR
 * from a previous completed command can be cleared by a new command, but only
 * when selected device is otherwise idle. DF never permits a new command. */
enum NxAtaPhase { NX_ATA_IDLE, NX_ATA_DATA, NX_ATA_COMPLETE };
enum NxAtaStatus { NX_ATA_PENDING, NX_ATA_READY, NX_ATA_ERROR };
static inline enum NxAtaStatus nx_ata_status(uint8_t s,enum NxAtaPhase phase){
    if(!s||s==0xff||(s&0x80))return NX_ATA_PENDING;
    if(s&0x20)return NX_ATA_ERROR;
    if(phase!=NX_ATA_IDLE&&(s&1))return NX_ATA_ERROR;
    if(!(s&0x40))return NX_ATA_PENDING;
    if(phase==NX_ATA_DATA)return (s&8)?NX_ATA_READY:NX_ATA_PENDING;
    return (s&8)?NX_ATA_PENDING:NX_ATA_READY;
}
#endif
