/* Native PS/2 parser host oracle: 9-bit signed deltas and overflow button release. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
static struct{unsigned width,height;}screen={1000,1000};
static uint8_t bytes[3];static unsigned pos;
static uint8_t inb(uint16_t port){if(port==0x64)return pos<3?0x21:0;if(port==0x60&&pos<3)return bytes[pos++];return 0;}
static void outb(uint16_t port,uint8_t v){(void)port;(void)v;}
static void serial(const char*s){(void)s;}
#include "../kernel/input.c"
static unsigned gotx,goty,gotdown,gotold,calls;
static void key(unsigned sc){(void)sc;assert(0);}
static void pointer(unsigned x,unsigned y,unsigned down,unsigned old){gotx=x;goty=y;gotdown=down;gotold=old;calls++;}
static void packet(uint8_t flags,uint8_t x,uint8_t y){bytes[0]=flags;bytes[1]=x;bytes[2]=y;pos=0;input_events(key,pointer);assert(pos==3);}
int main(void){
    mouse_enabled=1;mouse_x=mouse_y=500;
    packet(0x08,200,0);assert(gotx==700&&goty==500);
    packet(0x18,56,0);assert(gotx==500&&goty==500);
    packet(0x08,0,200);assert(gotx==500&&goty==300);
    packet(0x28,0,56);assert(gotx==500&&goty==500);
    packet(0x09,0,0);assert(gotdown==1&&gotold==0&&mouse_button==1);
    packet(0x48,255,255);assert(gotdown==0&&gotold==1&&mouse_button==0&&gotx==500&&goty==500);
    mouse_x=990;mouse_y=2;packet(0x08,200,200);assert(gotx==999&&goty==0&&calls==7);
    puts("PS/2 9-bit positive/negative deltas, overflow release and saturation passed");return 0;
}
