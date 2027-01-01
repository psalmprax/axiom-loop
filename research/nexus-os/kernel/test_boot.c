/* Exercise the exact allocator and framebuffer routines with host memory.
 * This intentionally does not execute EFI entry, port I/O or privileged code. */
#include "boot.c"
#include <assert.h>
#include <stdio.h>
static _Alignas(4096) uint8_t test_arena[ARENA_PAGES*PAGE];
static uint32_t pixels[16*16];
int main(void){
    arena_base=(uint64_t)(uintptr_t)test_arena;used=0;assert(allocator_test());assert(!used);
    MemoryDescriptor *d=(MemoryDescriptor*)(void*)memory_map;
    *d=(MemoryDescriptor){2,0,arena_base,0,ARENA_PAGES,0};
    assert(map_owns_arena(sizeof(*d),sizeof(*d),1));
    d->type=7;assert(!map_owns_arena(sizeof(*d),sizeof(*d),1));
    d->type=2;d->pages=63;assert(!map_owns_arena(sizeof(*d),sizeof(*d),1));
    assert(!map_owns_arena(sizeof(*d),0,1));assert(!map_owns_arena(sizeof(*d),sizeof(*d),2));
    screen=(Display){(uint64_t)(uintptr_t)pixels,sizeof(pixels),16,16,16,1};
    rect(14,14,100,100,0x123456);assert(pixels[14*16+14]==0x123456);assert(pixels[15*16+15]==0x123456);assert(pixels[13*16+14]==0);
    screen.format=0;rect(0,0,1,1,0x123456);assert(pixels[0]==0x563412);
    label(1,1,1,"A",0xffffff);assert(pixels[16+2]==0xffffff);assert(pixels[16+1]==0);
    puts("native allocator and framebuffer host tests passed");return 0;
}
